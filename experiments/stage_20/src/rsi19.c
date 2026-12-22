/* CAIN-42 Stage 19 engine.  C11 + libm + pthreads only.
 *
 * Level 1: a "solver" is a pair of DSL expressions (S = which arm/bin/job next, F = final choice).
 * Level 2: an "improver" is a Genome: proposal distribution, compute allocation, evidence gate,
 *          promotion rule (itself a DSL expression, edited by the SAME mutation code) and motif library.
 * A lineage = one improver improving one solver on one task family under a hard run budget.
 *
 * Every random number is a pure function of integer keys (splitmix64), so candidates are compared on
 * common random numbers and an independent implementation can recompute any score (see SPEC.md).
 */
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <float.h>

#define MAXN 128
#define MAXNODE 40
#define MAXDEPTH 8
#define NFEAT 10
#define MAXLIB 8
#define MAXK 96
#define MAXE 32
#define MAXRUNS 4096
#define MAXB 256

/* ---------------------------------------------------------------- random numbers */
static inline uint64_t mix(uint64_t z) {
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}
#define GOLD 0x9E3779B97F4A7C15ULL
static inline uint64_t H2(uint64_t a, uint64_t b) { return mix((a ^ b) * 1ULL + GOLD); }
static inline uint64_t K3(uint64_t a, uint64_t b, uint64_t c) { return H2(H2(a, b), c); }
static inline uint64_t K4(uint64_t a, uint64_t b, uint64_t c, uint64_t d) { return H2(K3(a, b, c), d); }
#ifdef NO_SHORTCUT
#define SHORTCUT 0
#else
#define SHORTCUT 1
#endif
static inline double U(uint64_t h) { return (double)(h >> 11) * 0x1.0p-53; }
typedef struct { uint64_t s; } Rng;
static inline uint64_t rnext(Rng *r) { r->s += GOLD; return mix(r->s); }
static inline double ru(Rng *r) { return U(rnext(r)); }
static inline int ri(Rng *r, int n) { return (int)(ru(r) * n); }
static double rgauss(Rng *r) { double a = 1.0 - ru(r), b = ru(r); return sqrt(-2.0 * log(a)) * cos(6.283185307179586 * b); }

/* ---------------------------------------------------------------- DSL */
enum { O_C, O_F, O_SQRT, O_LOG, O_NEG, O_INV, O_ADD, O_SUB, O_MUL, O_DIV, O_MIN, O_MAX, O_IFPOS, O_N };
static const int AR[O_N] = {0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3};
enum { F_m, F_p, F_w, F_t, F_r, F_B, F_n, F_u, F_ts, F_sd };
typedef struct { int32_t len; int32_t op[MAXNODE]; int32_t pad; double val[MAXNODE]; } Expr;   /* prefix order */
typedef struct { Expr S, F; } Prog;

static int sub_end(const Expr *e, int i) { int need = 1; while (need) { need += AR[e->op[i]] - 1; i++; } return i; }
static int depth_at(const Expr *e, int *i) { int o = e->op[(*i)++], d = 0; for (int k = 0; k < AR[o]; k++) { int x = depth_at(e, i); if (x > d) d = x; } return d + 1; }
static int depth(const Expr *e) { int i = 0; return depth_at(e, &i); }
static int uses(const Expr *e) { int m = 0; for (int i = 0; i < e->len; i++) if (e->op[i] == O_F) m |= 1 << (int)e->val[i]; return m; }
static int expr_eq(const Expr *a, const Expr *b) {
    if (a->len != b->len) return 0;
    for (int i = 0; i < a->len; i++) if (a->op[i] != b->op[i] || a->val[i] != b->val[i]) return 0;
    return 1;
}
/* log(1+x), x >= 0, from + - * / and bit moves only: identical on every IEEE-754 machine (max error ~1e-13) */
static inline double lg1p(double x) {
    union { double d; uint64_t u; } y = {1.0 + x}, k, m;
    uint64_t e = (y.u - 0x3FE6A09E667F3BCDULL) >> 52;
    m.u = y.u - (e << 52); k.u = e | 0x4330000000000000ULL;
    double K = k.d - 4503599627370496.0, s = (m.d - 1.0) / (m.d + 1.0), z = s * s;
    double p = 1.0 + z * (1.0 / 3 + z * (1.0 / 5 + z * (1.0 / 7 + z * (1.0 / 9 + z * (1.0 / 11 + z * (1.0 / 13 + z * (1.0 / 15)))))));
    return K * 0.6931471805599453 + 2.0 * s * p;
}
static int prog_eq(const Prog *a, const Prog *b) { return expr_eq(&a->S, &b->S) && expr_eq(&a->F, &b->F); }
static inline double fin(double x) { return fabs(x) <= DBL_MAX ? x : 0.0; }

/* env: feat[k] = pointer to n values. unif bit k = feature identical for all entries. */
static void evalx(const Expr *e, double *const feat[NFEAT], int unif, int n, double *restrict out) {
    double st[MAXNODE + 1][MAXN] __attribute__((aligned(64)));
    const double *p[MAXNODE + 1];                                     /* slot value: a feature or the slot's own buffer */
    int un[MAXNODE + 1], sp = 0;
    for (int i = e->len - 1; i >= 0; i--) {
        int o = e->op[i];
        if (o == O_C) { p[sp] = &e->val[i]; un[sp++] = 1; continue; }
        if (o == O_F) { int f = (int)e->val[i]; p[sp] = feat[f]; un[sp++] = unif >> f & 1; continue; }
        int a = AR[o], allu = 1;
        for (int k = 1; k <= a; k++) allu &= un[sp - k];
        int m = allu ? 1 : n;
        if (!allu) for (int k = 1; k <= a; k++) if (un[sp - k]) { double v = p[sp - k][0], *d = st[sp - k]; for (int j = 0; j < n; j++) d[j] = v; p[sp - k] = d; }
        const double *x = p[sp - 1]; double *z = st[sp - a];
#define EACH(X) _Pragma("GCC ivdep") for (int j = 0; j < m; j++) z[j] = (X)
        if (a == 1) {
            switch (o) {
            case O_SQRT: EACH(fin(sqrt(fabs(x[j])))); break;
            case O_LOG: EACH(lg1p(fabs(x[j]))); break;
            case O_NEG: EACH(-x[j]); break;
            default: EACH(fabs(x[j]) > 1e-9 ? fin(1.0 / x[j]) : 0.0);
            }
        } else if (a == 2) {
            const double *y = p[sp - 2];
            switch (o) {
            case O_ADD: EACH(fin(x[j] + y[j])); break;
            case O_SUB: EACH(fin(x[j] - y[j])); break;
            case O_MUL: EACH(fin(x[j] * y[j])); break;
            case O_DIV: EACH(fabs(y[j]) > 1e-9 ? fin(x[j] / y[j]) : x[j]); break;
            case O_MIN: EACH(x[j] < y[j] ? x[j] : y[j]); break;
            default: EACH(x[j] > y[j] ? x[j] : y[j]);
            }
        } else { const double *y = p[sp - 2], *w = p[sp - 3]; EACH(x[j] > 0 ? y[j] : w[j]); }
#undef EACH
        sp -= a - 1; p[sp - 1] = z; un[sp - 1] = allu;
    }
    if (un[0]) for (int j = 0; j < n; j++) out[j] = p[0][0];
    else memcpy(out, p[0], n * sizeof(double));
}
static inline int argmax(const double *x, int n) { int b = 0; for (int j = 1; j < n; j++) if (x[j] > x[b]) b = j; return b; }

/* ---------------------------------------------------------------- task families */
typedef struct {
    int32_t cls;            /* 0 bandit, 1 online bin packing, 2 single-machine dispatch */
    int32_t n, B, nbest, nmed, rtype, obj;
    int32_t pad;
    double lo0, lo1, b0, b1, m0, m1, noise, scale;
    uint64_t id;
} Family;

/* unit-variance bell-shaped draw: sum of the four 16-bit fields of one hash. Used by the `ts` feature
 * (posterior draw). core11 drew from Beta(w+1, p-w+1); this draw has that posterior's exact mean m and
 * exact sd sqrt(m(1-m)/(p+3)), clipped to [0,1]. */
static inline double zdraw(uint64_t h) {
    double a = (double)(int32_t)(h & 0xFFFF) + (double)(int32_t)(h >> 16 & 0xFFFF) + (double)(int32_t)(h >> 32 & 0xFFFF) + (double)(int32_t)(h >> 48);
    return (a * 0x1.0p-16 - 2.0) * 1.7320508075688772;
}

static double run_bandit(const Family *f, uint64_t key, uint64_t seed, const Prog *p, uint64_t *ops) {
    int n = f->n, B = f->B;
    double q[MAXN], m[MAXN], pl[MAXN], w[MAXN], sd[MAXN], uu[MAXN], ts[MAXN], s[MAXN];
    double ct, cr, cB = B, cn = n;
    Rng g = {K3(key, 11, f->id)};
    for (int i = 0; i < n; i++) q[i] = f->lo0 + (f->lo1 - f->lo0) * ru(&g);
    int perm[MAXN];
    for (int i = 0; i < n; i++) perm[i] = i;
    for (int i = 0; i < f->nbest + f->nmed; i++) { int j = i + ri(&g, n - i); int x = perm[i]; perm[i] = perm[j]; perm[j] = x; }
    for (int i = 0; i < f->nbest; i++) q[perm[i]] = f->b0 + (f->b1 - f->b0) * ru(&g);
    for (int i = f->nbest; i < f->nbest + f->nmed; i++) { double v = f->m0 + (f->m1 - f->m0) * ru(&g); if (v > q[perm[i]]) q[perm[i]] = v; }
    double best = 0; for (int i = 0; i < n; i++) if (q[i] > best) best = q[i];
    uint64_t rk = K3(key, 22, seed);
    for (int i = 0; i < n; i++) { pl[i] = w[i] = 0; m[i] = 0.5; sd[i] = sqrt(0.25); }
    int uS = uses(&p->S), uF = uses(&p->F);
    double *feat[NFEAT] = {m, pl, w, &ct, &cr, &cB, &cn, uu, ts, sd};
    const int unif = 1 << F_t | 1 << F_r | 1 << F_B | 1 << F_n;
    double cum = 0;
    int choice = 0, last = -1;
    const int stat = !(uS & (1 << F_t | 1 << F_r | 1 << F_u | 1 << F_ts));
    for (int t = 0; t <= B; t++) {
        const Expr *e = t < B ? &p->S : &p->F; int us = t < B ? uS : uF;
        if (t == B && f->obj == 1) break;
        ct = t + 1; cr = B - t;
        if (us >> F_u & 1) { uint64_t h = K3(rk, 1, t); for (int i = 0; i < n; i++) uu[i] = U(H2(h, i)); }
        if (us >> F_ts & 1) { uint64_t h = K3(rk, 3, t); for (int i = 0; i < n; i++) { double z = m[i] + sqrt(m[i] * (1 - m[i]) / (pl[i] + 3)) * zdraw(H2(h, i)); ts[i] = z < 0 ? 0 : z > 1 ? 1 : z; } }
        if (SHORTCUT && t < B && stat && last >= 0) {                      /* exact shortcut, same values as a full pass */
            double *f1[NFEAT] = {m + last, pl + last, w + last, &ct, &cr, &cB, &cn, uu, ts, sd + last};
            evalx(e, f1, unif, 1, s + last);
        } else evalx(e, feat, unif, n, s);
        *ops += (uint64_t)e->len * n;                          /* nominal cost, independent of the shortcut */
        if (t < B) {
            int i = argmax(s, n);
            uint64_t ok = K4(rk, 2, i, (uint64_t)pl[i]);
            double pr = q[i] + (2 * U(ok) - 1) * f->noise * 0.3, o;
            pr = pr < 0 ? 0 : pr > 1 ? 1 : pr;
            double u2 = U(H2(ok, 7));
            if (f->rtype == 0) o = u2 < pr ? 1.0 : 0.0;
            else if (f->rtype == 1) { o = q[i] + (2 * u2 - 1) * f->scale; o = o < 0 ? 0 : o > 1 ? 1 : o; }  /* graded reward */
            else if (f->rtype == 2) o = u2 < pr * f->scale ? 1.0 : 0.0;                                     /* sparse reward */
            else { double z = pr; for (int k = 0; k < (int)pl[i]; k++) z *= f->scale; o = u2 < z ? 1.0 : 0.0; }                           /* wearing arms */
            last = i; pl[i] += 1; w[i] += o;
            m[i] = (w[i] + 1) / (pl[i] + 2); sd[i] = sqrt(m[i] * (1 - m[i]) / (pl[i] + 1));
            cum += q[i];
        } else {
            choice = -1;
            for (int i = 0; i < n; i++) if (pl[i] > 0 && (choice < 0 || s[i] > s[choice] || (s[i] == s[choice] && pl[i] > pl[choice]))) choice = i;
        }
    }
    return f->obj == 1 ? cum / B / best : q[choice] / best;
}

/* online bin packing: S scores each open bin that fits plus one new bin.
 * slots: m=residual after placement, p=items in bin, w=fill before, t=item no., r=items left, B=#items,
 *        n=#open bins, u=random, ts=item size, sd=1 if new bin */
static double run_binpack(const Family *f, uint64_t key, uint64_t seed, const Prog *p, uint64_t *ops) {
    int T = f->B; double fill[MAXB], cnt[MAXB]; int nb = 0; double tot = 0;
    double a[NFEAT][MAXN], s[MAXN]; int idx[MAXN]; double *feat[NFEAT]; for (int k = 0; k < NFEAT; k++) feat[k] = a[k];
    const int unif = 1 << F_t | 1 << F_r | 1 << F_B | 1 << F_n | 1 << F_ts;
    int us = uses(&p->S);
    Rng g = {K4(key, 11, f->id, seed)};
    for (int t = 0; t < T; t++) {
        double x = f->lo0 + (f->lo1 - f->lo0) * ru(&g);
        if (ru(&g) < f->scale) x = f->b0 + (f->b1 - f->b0) * ru(&g);
        x = floor(x * 100 + 0.5); if (x < 1) x = 1;           /* integer sizes, capacity 100 */
        tot += x;
        int c = 0;
        for (int b = 0; b < nb && c < MAXN - 1; b++) if (fill[b] + x <= 100) { idx[c] = b; a[F_m][c] = (100 - fill[b] - x) / 100; a[F_p][c] = cnt[b]; a[F_w][c] = fill[b] / 100; a[F_sd][c] = 0; c++; }
        if (nb < MAXB) { idx[c] = nb; a[F_m][c] = (100 - x) / 100; a[F_p][c] = 0; a[F_w][c] = 0; a[F_sd][c] = 1; c++; }
        a[F_t][0] = t + 1; a[F_r][0] = T - t; a[F_B][0] = T; a[F_n][0] = nb; a[F_ts][0] = x / 100;
        if (us >> F_u & 1) for (int i = 0; i < c; i++) a[F_u][i] = U(K4(key, 1, t, i));
        evalx(&p->S, feat, unif, c, s); *ops += (uint64_t)p->S.len * c;
        int b = idx[argmax(s, c)];
        if (b == nb) { fill[nb] = 0; cnt[nb] = 0; nb++; }
        fill[b] += x; cnt[b] += 1;
    }
    double lb = ceil(tot / 100); return lb / nb;
}
/* single-machine weighted tardiness: S scores each waiting job.
 * slots: m=weight, p=processing time, w=due date, t=now, r=slack, B=total work, n=#waiting, u, ts=weight/proc, sd=mean remaining proc */
static double run_dispatch(const Family *f, uint64_t key, uint64_t seed, const Prog *p, uint64_t *ops) {
    int n = f->n; double pr[MAXN], wt[MAXN], du[MAXN], P = 0, W = 0;
    double a[NFEAT][MAXN], s[MAXN]; double *feat[NFEAT]; for (int k = 0; k < NFEAT; k++) feat[k] = a[k];
    const int unif = 1 << F_t | 1 << F_B | 1 << F_n | 1 << F_sd;
    int us = uses(&p->S);
    Rng g = {K4(key, 11, f->id, seed)};
    for (int i = 0; i < n; i++) { pr[i] = f->lo0 + (f->lo1 - f->lo0) * ru(&g); wt[i] = f->b0 + (f->b1 - f->b0) * ru(&g); P += pr[i]; W += wt[i]; }
    for (int i = 0; i < n; i++) du[i] = P * (f->m0 + (f->m1 - f->m0) * ru(&g));
    double now = 0, tard = 0, rem = P; int alive[MAXN], c = n; for (int i = 0; i < n; i++) alive[i] = i;
    while (c) {
        for (int k = 0; k < c; k++) { int i = alive[k]; a[F_m][k] = wt[i]; a[F_p][k] = pr[i]; a[F_w][k] = du[i]; a[F_r][k] = du[i] - now - pr[i]; a[F_ts][k] = wt[i] / pr[i]; }
        a[F_t][0] = now; a[F_B][0] = P; a[F_n][0] = c; a[F_sd][0] = rem / c;
        if (us >> F_u & 1) for (int k = 0; k < c; k++) a[F_u][k] = U(K4(key, 1, c, alive[k]));
        evalx(&p->S, feat, unif, c, s); *ops += (uint64_t)p->S.len * c;
        int k = argmax(s, c), i = alive[k];
        now += pr[i]; rem -= pr[i]; if (now > du[i]) tard += wt[i] * (now - du[i]);
        for (; k < c - 1; k++) alive[k] = alive[k + 1];
        c--;
    }
    return 1.0 - tard / (W * P);
}
static double run_one(const Family *f, uint64_t key, uint64_t seed, const Prog *p, uint64_t *ops) {
    return f->cls == 0 ? run_bandit(f, key, seed, p, ops) : f->cls == 1 ? run_binpack(f, key, seed, p, ops) : run_dispatch(f, key, seed, p, ops);
}

/* ---------------------------------------------------------------- improver genome */
enum { OP_POINT, OP_SUBTREE, OP_GROW, OP_HOIST, OP_CROSS, OP_LIBLEAF, OP_COMPOSE, OP_MACRO2, OP_CONST, NOPS };
enum {
    G_OP = 0, G_FEAT = 9, G_BIN = 19, G_OTH = 25,
    G_PCONST = 30, G_PLIB, G_POTH, G_PS, G_PINC,
    G_K = 35, G_SCR, G_REF, G_FULL, G_VTOP, G_VAL, G_Z, G_E, G_HARD, G_BANK, G_SPT, G_TOUR, G_POOL,
    G_MSIG = 48, G_MRATE, G_FRESH,
    G_GRP = 51, NG = 57
};
typedef struct { double g[NG]; Expr rule; int32_t nlib; int32_t pad; double libw[MAXLIB]; Expr lib[MAXLIB]; } Genome;

static int pick(Rng *r, const double *w, int n) {
    double t = 0; for (int i = 0; i < n; i++) t += w[i];
    double x = ru(r) * t; for (int i = 0; i < n; i++) { x -= w[i]; if (x < 0) return i; }
    return n - 1;
}
static void put_leaf(Expr *e, int op, double v) { e->op[e->len] = op; e->val[e->len] = v; e->len++; }
static void app(Expr *o, const Expr *e, int a, int b) { for (int i = a; i < b && o->len < MAXNODE; i++) { o->op[o->len] = e->op[i]; o->val[o->len] = e->val[i]; o->len++; } }
static double r4(double x) { return round(x * 1e4) / 1e4; }

/* returns 0 if it overflows */
static int rand_leaf(Rng *r, const Genome *g, int uselib, Expr *o) {
    if (o->len >= MAXNODE) return 0;
    if (uselib && g->nlib && ru(r) < g->g[G_PLIB]) { const Expr *l = &g->lib[pick(r, g->libw, g->nlib)]; if (o->len + l->len > MAXNODE) return 0; app(o, l, 0, l->len); return 1; }
    if (ru(r) < g->g[G_PCONST]) {
        int k = ri(r, 3); static const double cs[5] = {0.2, 0.5, 1.0, 1.5, 2.0};
        put_leaf(o, O_C, r4(k == 0 ? 0.05 + 1.95 * ru(r) : k == 1 ? 0.05 + 0.45 * ru(r) : cs[ri(r, 5)]));
    } else put_leaf(o, O_F, pick(r, g->g + G_FEAT, NFEAT));
    return 1;
}
static const int OTH[5] = {O_SQRT, O_LOG, O_NEG, O_INV, O_IFPOS};
static int rand_tree(Rng *r, int d, const Genome *g, Expr *o) {
    if (d <= 1 || ru(r) < 0.32) return rand_leaf(r, g, 1, o);
    if (o->len >= MAXNODE) return 0;
    int op = ru(r) >= g->g[G_POTH] ? O_ADD + pick(r, g->g + G_BIN, 6) : OTH[pick(r, g->g + G_OTH, 5)];
    put_leaf(o, op, 0);
    for (int k = 0; k < AR[op]; k++) if (!rand_tree(r, d - 1, g, o)) return 0;
    return 1;
}
static int mutate(Rng *r, const Genome *g, const Expr *e, const Expr *donors, int nd, int op, Expr *out) {
    if (op == OP_MACRO2) {
        static const int A[3] = {OP_GROW, OP_SUBTREE, OP_POINT}, Bx[3] = {OP_GROW, OP_POINT, OP_HOIST}; Expr t;
        return mutate(r, g, e, donors, nd, A[ri(r, 3)], &t) && mutate(r, g, &t, donors, nd, Bx[ri(r, 3)], out);
    }
    int i = ri(r, e->len), o = 0;
    if (op == OP_CONST) { int c = 0; for (int k = 0; k < e->len; k++) c += e->op[k] == O_C; if (c) { int k = ri(r, c); for (i = 0;; i++) if (e->op[i] == O_C && k-- == 0) break; } }
    int j = sub_end(e, i); o = e->op[i];
    Expr n = {0};
    int ok = 1;
    switch (op) {
    case OP_POINT:
        if (o == O_C) put_leaf(&n, O_C, r4(e->val[i] != 0 ? e->val[i] * exp2(0.7 * rgauss(r)) : 0.05 + 0.95 * ru(r)));
        else if (o == O_F) ok = rand_leaf(r, g, 0, &n);
        else { int a = AR[o], x = a == 1 ? O_SQRT + pick(r, g->g + G_OTH, 4) : a == 2 ? O_ADD + pick(r, g->g + G_BIN, 6) : O_IFPOS; put_leaf(&n, x, 0); app(&n, e, i + 1, j); }
        break;
    case OP_CONST:
        if (o == O_C) put_leaf(&n, O_C, r4(e->val[i] * exp2(0.35 * rgauss(r))));
        else { put_leaf(&n, O_MUL, 0); put_leaf(&n, O_C, r4(exp2(0.7 * rgauss(r)))); if (n.len + j - i > MAXNODE) return 0; app(&n, e, i, j); }
        break;
    case OP_SUBTREE: ok = rand_tree(r, 1 + ri(r, 3), g, &n); break;
    case OP_GROW: case OP_COMPOSE: {
        if (op == OP_COMPOSE && !g->nlib) return 0;
        put_leaf(&n, O_ADD + pick(r, g->g + G_BIN, 6), 0);
        Expr t = {0};
        if (op == OP_COMPOSE) t = g->lib[pick(r, g->libw, g->nlib)]; else ok = rand_tree(r, 2, g, &t);
        if (!ok || 1 + t.len + j - i > MAXNODE) return 0;
        if (ru(r) < 0.5) { app(&n, e, i, j); app(&n, &t, 0, t.len); } else { app(&n, &t, 0, t.len); app(&n, e, i, j); }
        break; }
    case OP_HOIST:
        if (AR[o]) { int c = i + 1; for (int k = ri(r, AR[o]); k > 0; k--) c = sub_end(e, c); app(&n, e, c, sub_end(e, c)); } else ok = rand_leaf(r, g, 1, &n);
        break;
    case OP_CROSS: { const Expr *d = &donors[ri(r, nd)]; int c = ri(r, d->len); app(&n, d, c, sub_end(d, c)); break; }
    case OP_LIBLEAF: if (!g->nlib) return 0; n = g->lib[pick(r, g->libw, g->nlib)]; break;
    }
    if (!ok || e->len - (j - i) + n.len > MAXNODE) return 0;
    memset(out, 0, sizeof *out);
    app(out, e, 0, i); app(out, &n, 0, n.len); app(out, e, j, e->len);
    return depth(out) <= MAXDEPTH;
}

/* ---------------------------------------------------------------- behavioural signature on fixed synthetic probes */
#define NPROBE 16
#define PN 10
static double PRB[NPROBE][NFEAT][PN];
static pthread_once_t prb_once = PTHREAD_ONCE_INIT;
static void prb_init(void) {
    Rng r = {2026122219ULL}; int k = 0; static const int Bs[4] = {16, 32, 20, 36};
    for (int b = 0; b < 4; b++) for (int q = 0; q < 4; q++, k++) {
        int B = Bs[b], t = q == 0 ? 1 : q == 1 ? B / 3 : q == 2 ? 2 * B / 3 : B - 1;
        for (int i = 0; i < PN; i++) {
            double p = i ? ri(&r, (t / 2 < 1 ? 1 : t / 2) + 1) : 0, w = ri(&r, (int)p + 1), m = (w + 1) / (p + 2);
            double v[NFEAT] = {m, p, w, t, B - t, B, PN, ru(&r), 0, sqrt(m * (1 - m) / (p + 1))};
            { double z = m + sqrt(m * (1 - m) / (p + 3)) * zdraw(rnext(&r)); v[F_ts] = z < 0 ? 0 : z > 1 ? 1 : z; }
            for (int f = 0; f < NFEAT; f++) PRB[k][f][i] = v[f];
        }
    }
}
static uint64_t signature(const Prog *p) {
    pthread_once(&prb_once, prb_init);
    uint64_t h = 1; double s[PN];
    for (int k = 0; k < NPROBE; k++) {
        double *feat[NFEAT]; for (int f = 0; f < NFEAT; f++) feat[f] = PRB[k][f];
        evalx(&p->S, feat, 0, PN, s); h = H2(h, argmax(s, PN));
        evalx(&p->F, feat, 0, PN, s); int c = -1;
        for (int i = 0; i < PN; i++) if (PRB[k][F_p][i] > 0 && (c < 0 || s[i] > s[c] || (s[i] == s[c] && PRB[k][F_p][i] > PRB[k][F_p][c]))) c = i;
        h = H2(h, c + 1);
    }
    return h;
}

/* ---------------------------------------------------------------- one lineage */
typedef struct { double n, s, ss; double ndiff; } Stat;             /* clustered paired differences */
static double st_mean(const Stat *a) { return a->n > 0 ? a->s / a->n : 0; }
static double st_se(const Stat *a) { if (a->n < 2) return 1.0; double m = a->s / a->n, v = (a->ss - a->n * m * m) / (a->n - 1); return sqrt((v > 0 ? v : 0) / a->n); }

typedef struct {
    Family fam; uint64_t seed; double budget; int32_t truth_n; int32_t start; int32_t diag; int32_t gi;  /* gi: genome index */
} Job;
typedef struct {
    double start_truth, final_truth, runs, ops, truth_ops;
    int32_t gens, retains, tries, clones;
    double f[8];        /* diagnostics, truth-scored: gens before/after 1st retain with: count, real cand exists, reaches gate, retained real (diag=1) */
    double false_ret;   /* retains whose truth gain <= 0 (diag=1) */
    double sum_real_retains;
    Prog final;
} Result;

static Prog START[3];
static pthread_once_t start_once = PTHREAD_ONCE_INIT;
static void start_init(void) {
    memset(START, 0, sizeof START);
    put_leaf(&START[0].S, O_F, F_m);                                        /* greedy */
    static const int o[] = {O_ADD, O_F, O_SQRT, O_DIV, O_LOG, O_F, O_ADD, O_F, O_C}; static const double v[] = {0, F_m, 0, 0, 0, F_t, 0, F_p, 1};
    for (int i = 0; i < 9; i++) put_leaf(&START[1].S, o[i], v[i]);          /* ucb1 */
    put_leaf(&START[2].S, O_C, 0);                                          /* constant: always first */
    for (int i = 0; i < 3; i++) put_leaf(&START[i].F, O_F, F_m);
}

static int clampi(double x, int a, int b) { int v = (int)floor(x + 0.5); return v < a ? a : v > b ? b : v; }

#define SK_TASK 101
#define SK_TRUTH 102
static uint64_t task_key(uint64_t base, int stage, int gen, int i) { return K4(base, SK_TASK + 1000 * stage, gen, i); }

/* score program on runs [0,n) of a stage; spt runs share one task */
static void score_runs(const Family *f, uint64_t base, int stage, int gen, const int *idx, int n, int spt, const Prog *p, double *out, Result *R) {
    uint64_t ops = 0;
    for (int k = 0; k < n; k++) { int i = idx ? idx[k] : k; out[k] = run_one(f, task_key(base, stage, gen, i / spt), i % spt, p, &ops); }
    R->runs += n; R->ops += (double)ops;
}
static void add_stat(Stat *a, const double *x, const double *y, int n, int spt, double wgt) {
    for (int k = 0; k + spt <= n; k += spt) { double d = 0; for (int j = 0; j < spt; j++) { d += x[k + j] - y[k + j]; a->ndiff += wgt * (x[k + j] != y[k + j]) / spt; } d /= spt; a->n += wgt; a->s += wgt * d; a->ss += wgt * d * d; }
}
double truth_score(const Family *f, uint64_t tkey, int n, const Prog *p, double *ops_out) {
    uint64_t ops = 0; double s = 0;
    for (int i = 0; i < n; i++) s += run_one(f, K3(tkey, SK_TRUTH, i), 0, p, &ops);
    if (ops_out) *ops_out += (double)ops;
    return s / n;
}
/* promotion rule: genome expression over candidate statistics. slots: m mean diff, p se, w share of differing runs,
 * t generation, r budget left, B program size, n #cands, u random, ts parent fitness, sd stage */
void rank_by_rule(const Expr *rule, const double *m, const double *se, const double *df, double t, double r, const double *sz, const double *pf, double stage, uint64_t rkey, int n, double *out) {
    double a[NFEAT][MAXN]; double *feat[NFEAT]; for (int k = 0; k < NFEAT; k++) feat[k] = a[k];
    for (int i = 0; i < n; i++) { a[F_m][i] = m[i]; a[F_p][i] = se[i]; a[F_w][i] = df[i]; a[F_B][i] = sz[i]; a[F_ts][i] = pf[i]; a[F_u][i] = U(H2(rkey, i)); }
    a[F_t][0] = t; a[F_r][0] = r; a[F_n][0] = n; a[F_sd][0] = stage;
    evalx(rule, feat, 1 << F_t | 1 << F_r | 1 << F_n | 1 << F_sd, n, out);
}
static void order(const double *s, int n, int *ix) { for (int i = 0; i < n; i++) { int j = i; while (j > 0 && s[ix[j - 1]] < s[i]) { ix[j] = ix[j - 1]; j--; } ix[j] = i; } }

typedef struct { Prog p; double fit; } Elite;
typedef struct { Prog p; Stat st; } Bank;
typedef struct {
    double s0[MAXRUNS], s1[MAXRUNS], pool[MAXRUNS]; int idx[MAXRUNS];
    Prog c[MAXK]; Stat a[MAXK]; double pf[MAXK]; uint64_t sig[MAXK + 1]; Elite el[MAXE + MAXK + 1]; Bank bank[16 + MAXK];
} Work;

double gen_cost(const Genome *G) {
    int K = clampi(G->g[G_K], 2, MAXK), scr = clampi(G->g[G_SCR], 2, 1000), ref = clampi(G->g[G_REF], 1, K), full = clampi(G->g[G_FULL], 0, 1000),
        vt = clampi(G->g[G_VTOP], 1, ref), val = clampi(G->g[G_VAL], 4, 1000), bk = clampi(G->g[G_BANK], 0, 8);
    int pool = G->g[G_HARD] >= 0.05 ? 3 * scr : scr;
    return pool + (double)K * scr + (1.0 + ref) * full + (1.0 + vt + bk) * val;
}

static void run_lineage(const Genome *G, const Job *J, const Prog *start, Result *R, Work *W) {
    memset(R, 0, sizeof *R);
    const Family *f = &J->fam;
    const double *g = G->g;
    int K = clampi(g[G_K], 2, MAXK), scr = clampi(g[G_SCR], 2, 1000), ref = clampi(g[G_REF], 1, K), full = clampi(g[G_FULL], 0, 1000), vt = clampi(g[G_VTOP], 1, ref),
        val = clampi(g[G_VAL], 4, 1000), E = clampi(g[G_E], 1, MAXE), bk = clampi(g[G_BANK], 0, 8), spt = clampi(g[G_SPT], 1, 4), tour = clampi(g[G_TOUR], 1, 8);
    double hard = g[G_HARD] >= 0.05 ? g[G_HARD] : 0;
    uint64_t base = H2(J->seed, 0x5EA6C4), tkey = H2(J->seed, 0x7247); Rng r = {K3(J->seed, 0x9E0, 1)};
    Prog inc = *start; int ne = 1; W->el[0].p = inc; W->el[0].fit = 0; int nb = 0;
    double inc_truth = truth_score(f, tkey, J->truth_n, &inc, &R->truth_ops);
    R->start_truth = inc_truth;
    double cost = gen_cost(G);
    for (int gen = 0; R->runs + cost <= J->budget; gen++) {
        /* 1. proposals */
        Expr donors[2 * MAXE]; for (int i = 0; i < ne; i++) { donors[2 * i] = W->el[i].p.S; donors[2 * i + 1] = W->el[i].p.F; }
        int nc = 0; W->sig[0] = signature(&inc);
        for (int tries = 0; nc < K && tries < K * 35; tries++) {
            R->tries++;
            const Prog *par = &inc; double pf = 0;
            if (ru(&r) >= g[G_PINC]) { int b = ri(&r, ne); for (int k = 1; k < tour; k++) { int c = ri(&r, ne); if (W->el[c].fit > W->el[b].fit) b = c; } par = &W->el[b].p; pf = W->el[b].fit; }
            Prog c = *par;
            if (ru(&r) < g[G_FRESH]) { memset(&c.S, 0, sizeof(Expr)); if (!rand_tree(&r, 2 + ri(&r, 4), G, &c.S)) continue; }
            else {
                int op = pick(&r, g + G_OP, NOPS); int tS = ru(&r) < g[G_PS];
                if (!mutate(&r, G, tS ? &par->S : &par->F, donors, 2 * ne, op, tS ? &c.S : &c.F)) continue;
            }
            uint64_t sg = signature(&c); int dup = 0; for (int k = 0; k <= nc; k++) dup |= W->sig[k] == sg;
            if (dup) { R->clones++; continue; }
            W->c[nc] = c; W->pf[nc] = pf; W->sig[++nc] = sg;
        }
        if (nc < 1) { R->gens++; R->runs += cost; continue; }
        /* 2. screen (optionally focused on runs the incumbent fails) */
        int *idx = NULL, ns = scr / spt * spt; if (ns < spt) ns = spt;
        if (hard > 0) {
            int np = 3 * ns; score_runs(f, base, 1, gen, NULL, np, spt, &inc, W->pool, R);
            double key[MAXRUNS]; int nt = np / spt, ix[MAXRUNS]; for (int i = 0; i < nt; i++) { double s = 0; for (int j = 0; j < spt; j++) s -= W->pool[i * spt + j]; key[i] = s - 1e-9 * i; }
            int nh = (int)(hard * (ns / spt) + 0.5); order(key, nt, ix);
            char used[MAXRUNS] = {0}; int k = 0; for (int i = 0; i < nh; i++) { used[ix[i]] = 1; for (int j = 0; j < spt; j++) W->idx[k++] = ix[i] * spt + j; }
            for (int i = 0; k < ns; i++) if (!used[i]) for (int j = 0; j < spt; j++) W->idx[k++] = i * spt + j;
            idx = W->idx; for (int i = 0; i < ns; i++) W->s0[i] = W->pool[idx[i]];
        } else score_runs(f, base, 1, gen, NULL, ns, spt, &inc, W->s0, R);
        double m[MAXK], se[MAXK], df[MAXK], sz[MAXK], rk[MAXK]; int ix[MAXK], ix2[MAXK];
        for (int i = 0; i < nc; i++) {
            score_runs(f, base, 1, gen, idx, ns, spt, &W->c[i], W->s1, R);
            memset(&W->a[i], 0, sizeof(Stat)); add_stat(&W->a[i], W->s1, W->s0, ns, spt, 1);
            m[i] = st_mean(&W->a[i]); se[i] = st_se(&W->a[i]); df[i] = W->a[i].ndiff / W->a[i].n; sz[i] = W->c[i].S.len + W->c[i].F.len;
        }
        double left = 1 - R->runs / J->budget;
        rank_by_rule(&G->rule, m, se, df, gen + 1, left, sz, W->pf, 0, K4(J->seed, 5, gen, 0), nc, rk); order(rk, nc, ix);
        double fit[MAXK]; for (int i = 0; i < nc; i++) fit[i] = m[i] - 1.0;
        /* 3. refine */
        int nr = ref < nc ? ref : nc; Stat fs[MAXK];
        int nf = full / spt * spt;
        if (nf > 0) score_runs(f, base, 2, gen, NULL, nf, spt, &inc, W->s0, R);
        double m2[MAXK], se2[MAXK], df2[MAXK], sz2[MAXK], pf2[MAXK];
        for (int k = 0; k < nr; k++) {
            int i = ix[k]; memset(&fs[k], 0, sizeof(Stat));
            if (nf > 0) { score_runs(f, base, 2, gen, NULL, nf, spt, &W->c[i], W->s1, R); add_stat(&fs[k], W->s1, W->s0, nf, spt, 1); }
            else fs[k] = W->a[i];
            m2[k] = st_mean(&fs[k]); se2[k] = st_se(&fs[k]); df2[k] = fs[k].ndiff / fs[k].n; sz2[k] = sz[i]; pf2[k] = W->pf[i]; fit[i] = m2[k];
        }
        rank_by_rule(&G->rule, m2, se2, df2, gen + 1, left, sz2, pf2, 1, K4(J->seed, 5, gen, 1), nr, rk); order(rk, nr, ix2);
        /* 4. gate on fresh runs; banked runners-up keep accumulating evidence */
        int nv = vt < nr ? vt : nr, n0 = nb; int nvr = val / spt * spt;
        for (int k = 0; k < nv; k++) { int q = ix2[k]; W->bank[nb].p = W->c[ix[q]]; memset(&W->bank[nb].st, 0, sizeof(Stat)); if (g[G_POOL] >= 0.05 && nf > 0) { double w = g[G_POOL]; Stat z = fs[q]; z.n *= w; z.s *= w; z.ss *= w; z.ndiff *= w; W->bank[nb].st = z; } nb++; }
        score_runs(f, base, 3, gen, NULL, nvr, spt, &inc, W->s0, R);
        int win = -1; double bestl = 0;
        for (int k = 0; k < nb; k++) {
            score_runs(f, base, 3, gen, NULL, nvr, spt, &W->bank[k].p, W->s1, R); add_stat(&W->bank[k].st, W->s1, W->s0, nvr, spt, 1);
            double l = st_mean(&W->bank[k].st) - g[G_Z] * st_se(&W->bank[k].st);
            if (l > bestl) { bestl = l; win = k; }
        }
        /* diagnostics (never visible to the search; not charged to the budget, counted in truth_ops) */
        if (J->diag) {
            int ph = R->retains > 0 ? 4 : 0; double bt = -1; int ex = 0, gx = 0;
            for (int i = 0; i < nc; i++) { double d = truth_score(f, H2(tkey, 77), J->diag, &W->c[i], &R->truth_ops) - truth_score(f, H2(tkey, 77), J->diag, &inc, &R->truth_ops); if (d > 0.01) { ex = 1; for (int k = n0; k < nb; k++) if (prog_eq(&W->bank[k].p, &W->c[i])) gx = 1; } if (d > bt) bt = d; }
            R->f[ph] += 1; R->f[ph + 1] += ex; R->f[ph + 2] += gx;
        }
        /* 5. elites */
        Elite *el = W->el; int m0 = ne;
        for (int i = 0; i < nc; i++) { el[m0].p = W->c[i]; el[m0].fit = fit[i]; m0++; if (m0 >= MAXE + MAXK) break; }
        if (win >= 0) {
            Prog np = W->bank[win].p; double t2 = truth_score(f, tkey, J->truth_n, &np, &R->truth_ops);
            if (J->diag) { double d = t2 - inc_truth; if (d > 0.01) R->f[(R->retains > 0 ? 4 : 0) + 3] += 1; if (d <= 0) R->false_ret += 1; }
            inc = np; inc_truth = t2; R->retains++;
            W->bank[win] = W->bank[nb - 1]; nb--;
            for (int k = 0; k < nb; k++) { double z = st_mean(&W->bank[k].st); memset(&W->bank[k].st, 0, sizeof(Stat)); W->bank[k].st.ndiff = 0; W->pool[k] = z; }
        } else for (int k = 0; k < nb; k++) W->pool[k] = st_mean(&W->bank[k].st) + 0.5 * st_se(&W->bank[k].st);
        { int bx[32]; if (nb > 32) nb = 32; order(W->pool, nb, bx); Bank tmp[8]; int kb = nb < bk ? nb : bk; for (int k = 0; k < kb; k++) tmp[k] = W->bank[bx[k]]; for (int k = 0; k < kb; k++) W->bank[k] = tmp[k]; nb = kb; }
        /* this generation's candidates + the incumbent compete for the elite pool (as in Stage 12) */
        double fe[MAXE + MAXK + 1]; int ex_[MAXE + MAXK + 1], cnt = m0 - ne; for (int i = 0; i < cnt; i++) fe[i] = el[ne + i].fit;
        order(fe, cnt, ex_); Elite keep[MAXE]; int kn = 0; keep[kn].p = inc; keep[kn++].fit = 0;
        for (int i = 0; i < cnt && kn < E; i++) if (!prog_eq(&el[ne + ex_[i]].p, &inc)) keep[kn++] = el[ne + ex_[i]];
        memcpy(el, keep, kn * sizeof(Elite)); ne = kn;
        R->gens++;
    }
    R->final_truth = inc_truth; R->final = inc;
}

/* ---------------------------------------------------------------- batch driver */
typedef struct { const Genome *G; const Job *J; const Prog *starts; Result *R; int n; atomic_int next; } Batch;
static void *worker(void *v) {
    Batch *b = v; Work *w = aligned_alloc(64, (sizeof(Work) + 63) / 64 * 64);
    for (;;) { int i = atomic_fetch_add(&b->next, 1); if (i >= b->n) break; const Job *j = &b->J[i]; run_lineage(&b->G[j->gi], j, j->start < 3 ? &START[j->start] : &b->starts[j->start - 3], &b->R[i], w); }
    free(w); return NULL;
}
/* fail-closed input validation: nothing runs unless every genome, family, program and job is well formed */
static int ok_expr(const Expr *e) {
    if (e->len < 1 || e->len > MAXNODE) return 0;
    int need = 1;
    for (int i = 0; i < e->len; i++) {
        int o = e->op[i]; double v = e->val[i];
        if (need < 1 || o < 0 || o >= O_N || !isfinite(v)) return 0;
        if (o == O_F && !(v >= 0 && v < NFEAT && v == floor(v))) return 0;
        need += AR[o] - 1;
    }
    return need == 0;
}
int ok_prog(const Prog *p) { return ok_expr(&p->S) && ok_expr(&p->F); }
int ok_family(const Family *f) {
    const double d[8] = {f->lo0, f->lo1, f->b0, f->b1, f->m0, f->m1, f->noise, f->scale};
    for (int i = 0; i < 8; i++) if (!isfinite(d[i]) || fabs(d[i]) > 1e6) return 0;
    if (f->cls == 0) return f->n >= 1 && f->n <= MAXN && f->B >= 1 && f->B <= 100000 && f->nbest >= 1 && f->nmed >= 0 && f->nbest <= f->n && f->nmed <= f->n - f->nbest && f->rtype >= 0 && f->rtype <= 3 && (f->obj == 0 || f->obj == 1) && f->b0 > 0 && f->b1 >= f->b0;
    if (f->cls == 1) return f->B >= 1 && f->B <= MAXB && f->lo0 >= 0 && f->lo1 >= f->lo0 && f->lo1 <= 1 && f->b0 >= 0 && f->b1 >= f->b0 && f->b1 <= 1;
    if (f->cls == 2) return f->n >= 1 && f->n <= MAXN && f->lo0 > 0 && f->lo1 >= f->lo0 && f->b0 > 0 && f->b1 >= f->b0;
    return 0;
}
static double span(const Genome *G, int a, int n) { double t = 0; for (int i = a; i < a + n; i++) t += G->g[i]; return t; }
int ok_genome(const Genome *G) {
    for (int i = 0; i < NG; i++) if (!isfinite(G->g[i]) || fabs(G->g[i]) > 1e6 || (i != G_Z && G->g[i] < 0)) return 0;
    if (span(G, G_OP, NOPS) <= 0 || span(G, G_FEAT, NFEAT) <= 0 || span(G, G_BIN, 6) <= 0 || span(G, G_OTH, 5) <= 0 || !ok_expr(&G->rule) || G->nlib < 0 || G->nlib > MAXLIB) return 0;
    double w = 0; for (int i = 0; i < G->nlib; i++) { if (!ok_expr(&G->lib[i]) || !isfinite(G->libw[i]) || G->libw[i] < 0) return 0; w += G->libw[i]; }
    return G->nlib == 0 || w > 0;
}
/* returns 0, or a refusal code (1 genome, 2 start program, 3 job, 4 thread count, 5 no thread) without running anything */
int run_batch(const Genome *G, int ng, const Job *J, const Prog *starts, int nstarts, Result *R, int n, int threads) {
    if (threads < 1 || threads > 64) return 4;
    for (int i = 0; i < ng; i++) if (!ok_genome(&G[i])) return 1;
    for (int i = 0; i < nstarts; i++) if (!ok_prog(&starts[i])) return 2;
    for (int i = 0; i < n; i++) if (!ok_family(&J[i].fam) || J[i].gi < 0 || J[i].gi >= ng || J[i].start < 0 || J[i].start >= 3 + nstarts || J[i].truth_n < 1 || J[i].truth_n > 10000000 || J[i].diag < 0 || !(J[i].budget >= 0 && J[i].budget <= 1e9)) return 3;
    pthread_once(&start_once, start_init); pthread_once(&prb_once, prb_init);
    Batch b = {G, J, starts, R, n, 0}; pthread_t t[64]; int up = 0;
    for (; up < threads; up++) if (pthread_create(&t[up], NULL, worker, &b)) break;
    if (!up && n > 0) return 5;
    for (int i = 0; i < up; i++) pthread_join(t[i], NULL);
    return 0;
}
void get_start(int i, Prog *p) { pthread_once(&start_once, start_init); *p = START[i]; }
double score_single(const Family *f, uint64_t key, uint64_t seed, const Prog *p) { uint64_t o = 0; return run_one(f, key, seed, p, &o); }

/* ---------------------------------------------------------------- level 2: mutation of the improver itself */
/* gene groups = hypotheses about what limits the improver */
enum { GP_PROP, GP_VOCAB, GP_ALLOC, GP_GATE, GP_RULE, GP_LIB, NGRP };
static int gene_group(int i) { return i < G_FEAT ? GP_PROP : i < G_PCONST ? GP_VOCAB : i <= G_PINC || i == G_E || i == G_TOUR || i == G_FRESH ? GP_PROP : i == G_Z || i == G_BANK || i == G_POOL || i == G_VAL || i == G_VTOP ? GP_GATE : i <= G_SPT ? GP_ALLOC : -1; }
int gene_group_of(int i) { return gene_group(i); }
static const double GLO[NG] = {[G_K] = 2, [G_SCR] = 2, [G_REF] = 1, [G_FULL] = 0, [G_VTOP] = 1, [G_VAL] = 4, [G_Z] = -0.5, [G_E] = 1, [G_SPT] = 1, [G_TOUR] = 1};
static double ghi(int i) {
    if (i < G_PCONST) return 50; if (i <= G_PINC) return 0.95;
    switch (i) { case G_K: return MAXK; case G_SCR: return 400; case G_REF: return 48; case G_FULL: return 800; case G_VTOP: return 12; case G_VAL: return 1000; case G_Z: return 4; case G_E: return MAXE; case G_HARD: return 1; case G_BANK: return 8; case G_SPT: return 4; case G_TOUR: return 8; case G_POOL: return 1; case G_FRESH: return 0.9; }
    return 1e9;
}
/* sig/rate: step size and per-gene rate of the edit; motifs: candidate library entries harvested from solved lineages */
void mutate_genome(const Genome *in, uint64_t seed, int group, double sig, double rate, const Expr *motifs, int nm, double budget, Genome *out) {
    Rng r = {K3(seed, 0x6E0, 2)};
    for (int tries = 0; tries < 200; tries++) {
        *out = *in; int changed = 0;
        if (group == GP_RULE) {
            Genome u = *in; for (int i = G_FEAT; i < G_PCONST; i++) u.g[i] = 1; u.nlib = 0;
            Expr n; int op = (int[]){OP_POINT, OP_SUBTREE, OP_GROW, OP_HOIST, OP_CONST}[ri(&r, 5)];
            if (in->rule.len == 1 && ru(&r) < 0.7) op = OP_GROW;
            if (!mutate(&r, &u, &in->rule, &in->rule, 1, op, &n) || expr_eq(&n, &in->rule) || !uses(&n)) continue;
            out->rule = n; changed = 1;
        } else if (group == GP_LIB) {
            int k = ri(&r, 4);
            if ((k <= 1 || in->nlib == 0) && nm > 0) {
                const Expr *mo = &motifs[ri(&r, nm)]; int dup = 0; for (int i = 0; i < in->nlib; i++) dup |= expr_eq(mo, &in->lib[i]); if (dup) continue;
                int s = in->nlib < MAXLIB ? out->nlib++ : ri(&r, MAXLIB); out->lib[s] = *mo; out->libw[s] = 1; changed = 1;
                if (out->g[G_OP + OP_LIBLEAF] < 0.5) out->g[G_OP + OP_LIBLEAF] = 1; if (out->g[G_OP + OP_COMPOSE] < 0.5) out->g[G_OP + OP_COMPOSE] = 1; if (out->g[G_PLIB] < 0.05) out->g[G_PLIB] = 0.15;
            } else if (k == 2 && in->nlib) { int s = ri(&r, in->nlib); out->lib[s] = out->lib[in->nlib - 1]; out->libw[s] = out->libw[in->nlib - 1]; out->nlib--; memset(&out->lib[out->nlib], 0, sizeof(Expr)); out->libw[out->nlib] = 0; changed = 1; }
            else if (in->nlib) { int s = ri(&r, in->nlib); out->libw[s] = r4(in->libw[s] * exp2(sig * 2 * rgauss(&r))); static const int L[3] = {G_OP + OP_LIBLEAF, G_OP + OP_COMPOSE, G_PLIB}; int i = L[ri(&r, 3)]; double v = r4(in->g[i] * exp2(sig * 2 * rgauss(&r))); out->g[i] = v > ghi(i) ? ghi(i) : v; changed = 1; }
        } else {
            int cand[NG], n = 0; for (int i = 0; i < G_MSIG + 3; i++) if (gene_group(i) == group && !(in->nlib == 0 && (i == G_OP + OP_LIBLEAF || i == G_OP + OP_COMPOSE || i == G_PLIB))) cand[n++] = i;
            int force = ri(&r, n);
            for (int k = 0; k < n; k++) if (k == force || ru(&r) < rate) {
                int i = cand[k]; double v = in->g[i], w;
                if (i == G_HARD || i == G_POOL) w = v < 0.05 ? (ru(&r) < 0.5 ? 0.2 + 0.8 * ru(&r) : 0) : (ru(&r) < 0.2 ? 0 : v + 0.4 * sig * rgauss(&r));
                else if (i == G_BANK) w = ru(&r) < 0.3 ? 0 : v + 1 + ri(&r, 2) * (ru(&r) < 0.5 ? -2 : 1);
                else if (i == G_Z) w = v + sig * rgauss(&r);
                else if (i == G_FRESH) w = v < 0.01 ? 0.05 + 0.2 * ru(&r) : v * exp2(sig * rgauss(&r));
                else if (i == G_SPT || i == G_VTOP || i == G_TOUR || i == G_REF) { w = v * exp2(sig * rgauss(&r)); if (floor(w + 0.5) == floor(v + 0.5)) w = v + (ru(&r) < 0.5 ? -1 : 1); }
                else w = v * exp2(sig * rgauss(&r)) + (v < 0.02 ? 0.1 * ru(&r) : 0);
                w = r4(w < GLO[i] ? GLO[i] : w > ghi(i) ? ghi(i) : w); if (w != v) changed = 1; out->g[i] = w;
            }
        }
        if (changed && gen_cost(out) <= budget) return;
    }
    *out = *in;
}
/* harvest: all distinct arm-varying subtrees of size 3..12 of a program's S; returns count */
int harvest(const Prog *p, Expr *out, int max) {
    int c = 0;
    for (int i = 0; i < p->S.len; i++) {
        int j = sub_end(&p->S, i); if (j - i < 3 || j - i > 12) continue;
        Expr e; memset(&e, 0, sizeof e); app(&e, &p->S, i, j); if (!(uses(&e) & (1 << F_m | 1 << F_p | 1 << F_w | 1 << F_u | 1 << F_ts | 1 << F_sd))) continue;
        int dup = 0; for (int k = 0; k < c; k++) dup |= expr_eq(&e, &out[k]); if (!dup && c < max) out[c++] = e;
    }
    return c;
}
void random_expr(const Genome *G, uint64_t seed, int len, Expr *out) {
    Rng r = {K3(seed, 0xACE, 3)};
    for (int t = 0; t < 100000; t++) { memset(out, 0, sizeof *out); if (rand_tree(&r, 5, G, out) && out->len == len && (uses(out) & (1 << F_m | 1 << F_p | 1 << F_w | 1 << F_u | 1 << F_ts | 1 << F_sd))) return; }
}
void sizes(int *o) { o[0] = sizeof(Expr); o[1] = sizeof(Prog); o[2] = sizeof(Genome); o[3] = sizeof(Family); o[4] = sizeof(Job); o[5] = sizeof(Result); }
