/* The same player as fast.py and the same exact optimum as families.py and worlds.py. Results are equal to the last bit; tested, and
   checked again at every start. Reads one task and one list of weights; no input, output or memory allocation.
   All 16 features of an item lie side by side, so that the compiler can handle several of them in one instruction. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 32
#define K 16
typedef struct {
    int n, linked, timed, tight; long limit_a, limit_b;
    double optimum, vmax, values[N], fixed[N][K]; long a[N], b[N], due[N]; int near_n[N], near[N][N];
} Task;

/* Python's sum() of floats is compensated since 3.12. This keeps the exact rounding error of each step, as Python does. */
static double add(const double *x, int n) {
    double hi = 0.0, lo = 0.0;
    for (int i = 0; i < n; i++) { double t = hi + x[i], z = t - hi; lo += (hi - (t - z)) + (x[i] - z); hi = t; }
    return hi + lo;
}
static void add_rows(double x[][K], int m, double *out) {   /* the same, for all features at once */
    double hi[K] = {0}, lo[K] = {0};
    for (int i = 0; i < m; i++)
        for (int k = 0; k < K; k++) { double t = hi[k] + x[i][k], z = t - hi[k]; lo[k] += (hi[k] - (t - z)) + (x[i][k] - z); hi[k] = t; }
    for (int k = 0; k < K; k++) out[k] = hi[k] + lo[k];
}
/* Python's x ** 2 is the library function pow. x * x is the same unless the exact result lies almost in the middle between two
   numbers; those cases are found by their exact error and left to pow. */
static void square_rows(double x[][K], int m, double out[][K]) {
    for (int i = 0; i < m; i++) {
        double unsure[K], any = 0;
        for (int k = 0; k < K; k++) {
            double p = x[i][k] * x[i][k], e = fabs(fma(x[i][k], x[i][k], -p)), unit; uint64_t bits;
            memcpy(&bits, &p, 8); bits &= 0x7ff0000000000000ull; memcpy(&unit, &bits, 8);
            out[i][k] = p;
            unsure[k] = e > unit * (0.45 / 4503599627370496.0) ? 1.0 : p < 1e-250 && x[i][k] != 0.0 ? 1.0 : 0.0; any += unsure[k];
        }
        if (any != 0.0) for (int k = 0; k < K; k++) if (unsure[k] != 0.0) out[i][k] = pow(x[i][k], 2.0);
    }
}
static long most(long x, long y) { return x > y ? x : y; }

double play(const Task *t, const double *w) {
    int alive[N], can[N], n = t->n; long a = t->limit_a, b = t->limit_b, clock = 0; double total = 0.0;
    int graph = t->linked && (w[7] || w[8] || w[9]);
    for (int i = 0; i < n; i++) alive[i] = 1;
    for (;;) {
        int m = 0, ok[N] = {0};
        for (int i = 0; i < n; i++)
            if (alive[i] && t->a[i] <= a && t->b[i] <= b && clock + t->a[i] <= t->due[i]) { can[m++] = i; ok[i] = 1; }
        if (m < 2) { if (m) total += t->values[can[0]]; return total / t->optimum; }
        double row[N][K], sq[N][K], mean[K], spread[K], scores[N];
        for (int x = 0; x < m; x++) {
            int i = can[x], hits = 0; double worth = 0.0;
            memcpy(row[x], t->fixed[i], sizeof row[x]);
            double p = (double)t->a[i] / (double)most(a, 1), q = (double)t->b[i] / (double)most(b, 1);
            row[x][4] = q > p ? q : p;
            row[x][6] = t->fixed[i][5] - (double)(clock + t->a[i]) / 100.0;
            if (graph) {
                double v[N];
                for (int j = 0; j < t->near_n[i]; j++) if (ok[t->near[i][j]]) v[hits++] = t->values[t->near[i][j]];
                worth = add(v, hits) / t->vmax;
            }
            row[x][7] = hits / 5.0; row[x][8] = worth; row[x][9] = t->fixed[i][0] / (worth + .2);
            if (w[15]) {
                int c = 0; long u = a - t->a[i], v = b - t->b[i], late = t->timed ? clock + t->a[i] : -100000000;
                for (int y = 0; y < m; y++) { int j = can[y]; c += (t->a[j] <= u) & (t->b[j] <= v) & (late + t->a[j] <= t->due[j]); }
                row[x][15] = (double)c / (double)n;
            }
        }
        add_rows(row, m, mean);
        for (int k = 0; k < K; k++) mean[k] /= m;
        for (int x = 0; x < m; x++) for (int k = 0; k < K; k++) row[x][k] -= mean[k];
        square_rows(row, m, sq); add_rows(sq, m, spread);
        for (int k = 0; k < K; k++) { double s = sqrt(spread[k] / m); spread[k] = s > 1e-9 && w[k] != 0.0 ? s : INFINITY; }  /* x / infinity adds nothing */
        for (int x = 0; x < m; x++) {
            double part[K], s = 0.0;
            for (int k = 0; k < K; k++) part[k] = w[k] * row[x][k] / spread[k];
            for (int k = 0; k < K; k++) s += part[k];
            scores[x] = s;
        }
        int top = 0;
        for (int x = 1; x < m; x++) if (scores[x] > scores[top]) top = x;
        int pick = can[top];
        total += t->values[pick]; alive[pick] = 0;
        for (int j = 0; j < t->near_n[pick]; j++) alive[t->near[pick][j]] = 0;
        a -= t->a[pick]; b -= t->b[pick];
        if (t->due[pick] < 1000000) clock += t->a[pick];
    }
}
void play_all(const Task **tasks, int count, const double *w, double *out) {
    for (int i = 0; i < count; i++) out[i] = play(tasks[i], w);
}

typedef struct { int n; const int *order; const Task *t; double rest[N + 1], top; uint32_t blocked[N]; int timed; } Dive;
static void go(Dive *d, int k, double value, long a, long b, long clock, uint32_t closed) {
    if (value > d->top) d->top = value;
    if (k == d->n || value + d->rest[k] <= d->top) return;
    int i = d->order[k]; const Task *t = d->t; long end = d->timed && t->due[i] < 1000000 ? clock + t->a[i] : clock;
    if (a + t->a[i] <= t->limit_a && b + t->b[i] <= t->limit_b && end <= t->due[i] && !(closed >> i & 1))
        go(d, k + 1, value + t->values[i], a + t->a[i], b + t->b[i], end, closed | d->blocked[i]);
    go(d, k + 1, value, a, b, clock, closed);
}
/* Exact optimum. `order`: items by value (PACK, LINK) or by due date (all with deadlines); chain: the dynamic program for JOBS. */
double optimum(const Task *t, const int *order, int chain) {
    int n = t->n;
    if (chain) {
        double best[20 * N + 1], top = 0.0;
        for (int i = 0; i <= 20 * N; i++) best[i] = -1.0;
        best[0] = 0.0;
        for (int k = 0; k < n; k++) {
            int i = order[k]; long c = t->a[i];
            for (long time = 20 * N - c; time >= 0; time--)
                if (best[time] >= 0.0 && time + c <= t->due[i] && best[time + c] < best[time] + t->values[i]) best[time + c] = best[time] + t->values[i];
        }
        for (int i = 0; i <= 20 * N; i++) if (best[i] > top) top = best[i];
        return top;
    }
    Dive d = {.n = n, .order = order, .t = t, .top = 0.0, .timed = t->timed};
    for (int k = n - 1; k >= 0; k--) d.rest[k] = d.rest[k + 1] + t->values[order[k]];
    for (int i = 0; i < n; i++) for (int j = 0; j < t->near_n[i]; j++) d.blocked[i] |= 1u << t->near[i][j];
    go(&d, 0, 0.0, 0, 0, 0, 0);
    return d.top;
}

/* Task generation: the same random stream as Python's random.Random(seed) for a 64-bit seed (Mersenne Twister), and the same use of it
   as in families.make_item_task and worlds.make_task. */
typedef struct { uint32_t s[624]; int at; double spare; int has; } Rng;
static void rng_seed(Rng *r, uint64_t seed) {
    uint32_t key[2] = {(uint32_t)seed, (uint32_t)(seed >> 32)}, *s = r->s; int len = key[1] ? 2 : 1, i = 1, j = 0;
    s[0] = 19650218u;
    for (int k = 1; k < 624; k++) s[k] = 1812433253u * (s[k - 1] ^ (s[k - 1] >> 30)) + (uint32_t)k;
    for (int k = 0; k < 624; k++) {
        s[i] = (s[i] ^ ((s[i - 1] ^ (s[i - 1] >> 30)) * 1664525u)) + key[j] + (uint32_t)j;
        if (++i >= 624) { s[0] = s[623]; i = 1; }
        if (++j >= len) j = 0;
    }
    for (int k = 0; k < 623; k++) {
        s[i] = (s[i] ^ ((s[i - 1] ^ (s[i - 1] >> 30)) * 1566083941u)) - (uint32_t)i;
        if (++i >= 624) { s[0] = s[623]; i = 1; }
    }
    s[0] = 0x80000000u; r->at = 624; r->has = 0;
}
static uint32_t rng_word(Rng *r) {
    uint32_t *s = r->s, y;
    if (r->at >= 624) {
        for (int k = 0; k < 624; k++) {
            y = (s[k] & 0x80000000u) | (s[(k + 1) % 624] & 0x7fffffffu);
            s[k] = s[(k + 397) % 624] ^ (y >> 1) ^ ((y & 1u) ? 0x9908b0dfu : 0u);
        }
        r->at = 0;
    }
    y = s[r->at++]; y ^= y >> 11; y ^= (y << 7) & 0x9d2c5680u; y ^= (y << 15) & 0xefc60000u; return y ^ (y >> 18);
}
static double rng_random(Rng *r) { uint32_t a = rng_word(r) >> 5, b = rng_word(r) >> 6; return (a * 67108864.0 + b) * (1.0 / 9007199254740992.0); }
static long rng_cost(Rng *r) { uint32_t x; do x = rng_word(r) >> 27; while (x >= 19); return 2 + (long)x; }   /* randint(2, 20) */
static double rng_gauss(Rng *r) {
    if (r->has) { r->has = 0; return r->spare; }
    double angle = rng_random(r) * 6.283185307179586, size = sqrt(-2.0 * log(1.0 - rng_random(r)));
    r->spare = sin(angle) * size; r->has = 1; return cos(angle) * size;
}
static double rounded(double x, const char *format) { char text[64]; snprintf(text, sizeof text, format, x); return strtod(text, 0); }

typedef struct { int n, pack_a, pack_b, jobs, link, by_value, chain; double spread, corr, rest, part_a, part_b, horizon, density; } Recipe;
void make_task(const Recipe *v, uint64_t seed, Task *t) {
    Rng r; int n = v->n, order[N]; long sum_a = 0, sum_b = 0;
    memset(t, 0, sizeof *t); rng_seed(&r, seed); t->n = n;
    for (int i = 0; i < n; i++) sum_a += t->a[i] = rng_cost(&r);
    for (int i = 0; i < n; i++) sum_b += t->b[i] = rng_cost(&r);
    for (int i = 0; i < n; i++) {
        double g = rng_gauss(&r);
        t->values[i] = rounded(exp(v->spread * (v->corr * (double)(t->a[i] - 11) / 6 + v->rest * g * .8)) * 10, "%.3f");
        t->vmax = t->values[i] > t->vmax ? t->values[i] : t->vmax; t->due[i] = 1000000;
    }
    t->limit_a = v->pack_a ? (long)(v->part_a * (double)sum_a) : 1000000; t->limit_b = v->pack_b ? (long)(v->part_b * (double)sum_b) : 1000000;
    if (v->jobs) {
        double horizon = v->horizon * (double)sum_a * 1.6;
        for (int i = 0; i < n; i++) t->due[i] = most(t->a[i], (long)((.2 + (1.0 - .2) * rng_random(&r)) * horizon));
        t->timed = 1;
    }
    if (v->link)
        for (int i = 0; i < n; i++) for (int j = 0; j < i; j++)
            if (rng_random(&r) < v->density) { t->near[i][t->near_n[i]++] = j; t->near[j][t->near_n[j]++] = i; t->linked = 1; }
    t->tight = v->pack_a || v->pack_b;
    for (int i = 0; i < n; i++) {
        double *f = t->fixed[i], x = t->values[i] / t->vmax, a = t->a[i] / 20.0, b = t->b[i] / 20.0; int less = 0, at = i;
        for (int j = 0; j < n; j++) less += t->values[j] < t->values[i] || (t->values[j] == t->values[i] && j < i);
        f[0] = x; f[1] = a; f[2] = b; f[3] = x / (a + .05); f[5] = (double)(t->due[i] < 400 ? t->due[i] : 400) / 100; f[10] = x * x; f[11] = a * b;
        f[12] = (double)i / n; f[13] = (double)(i * 7 % n) / n; f[14] = (double)less / n;
        while (at && (v->by_value ? t->values[order[at - 1]] < t->values[i] : t->due[order[at - 1]] > t->due[i])) { order[at] = order[at - 1]; at--; }
        order[at] = i;
    }
    t->optimum = rounded(optimum(t, order, v->chain), "%.6f");
}
/* For tests: draws of the random stream after a number of other draws. */
void rng_draws(uint64_t seed, int skip, int count, double *out) {
    Rng r; rng_seed(&r, seed);
    for (int i = 0; i < skip; i++) { if (i % 3 == 0) rng_cost(&r); else if (i % 3 == 1) rng_gauss(&r); else rng_random(&r); }
    for (int i = 0; i < count; i++) out[i] = i % 3 == 0 ? (double)rng_cost(&r) : i % 3 == 1 ? rng_gauss(&r) : rng_random(&r);
}
