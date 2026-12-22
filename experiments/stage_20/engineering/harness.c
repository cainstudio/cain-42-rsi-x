/* stand-alone exerciser: random genomes (all mechanisms on), all family classes, starts, diagnostics. Prints one hash of all numeric results. */
#ifndef ENGINE
#define ENGINE "../src/rsi19.c"
#endif
#include ENGINE
#include <stdio.h>
static uint64_t hd(uint64_t h, double x) { union { double d; uint64_t u; } y = {x}; return H2(h, y.u); }
int main(int c, char **v) {
    int NG_ = c > 1 ? (atoi(v[1]) & 1023) : 24, th = c > 2 ? atoi(v[2]) : 4; pthread_once(&start_once, start_init);
    Genome *G = calloc(NG_, sizeof *G); Family F[7] = {0};
    for (int i = 0; i < 7; i++) { Family *f = &F[i]; f->n = 24; f->B = 28; f->nbest = 1; f->nmed = 4; f->lo1 = .3; f->b0 = .85; f->b1 = 1; f->m0 = .45; f->m1 = .7; f->noise = .25; f->scale = 1; f->id = 7 + i; }
    F[1].rtype = 1; F[1].scale = .3; F[2].rtype = 2; F[2].scale = .4; F[3].rtype = 3; F[3].scale = .9; F[4].obj = 1; F[4].n = 80; F[4].B = 120;
    F[5].cls = 1; F[5].B = 80; F[5].lo0 = .1; F[5].lo1 = .5; F[5].scale = .3; F[6].cls = 2; F[6].n = 30; F[6].lo0 = 2; F[6].lo1 = 12; F[6].b0 = 1; F[6].b1 = 6; F[6].m0 = .2; F[6].m1 = .7;
    Expr mo[4]; Genome g0 = {0}; for (int i = 0; i < 30; i++) g0.g[i] = 1;
    double d[] = {.36, .15, .32, .8, .2, 24, 24, 6, 64, 2, 40, 1.0, 8, .5, 2, 2, 3, .5, .5, .3, .1, 1, 1, 1, 1, 1, 1}; memcpy(g0.g + 30, d, sizeof d); put_leaf(&g0.rule, O_F, F_m);
    for (int i = 0; i < 4; i++) random_expr(&g0, i, 3 + 2 * i, &mo[i]);
    for (int i = 0; i < NG_; i++) { G[i] = g0; for (int k = 0; k < 12; k++) { Genome t; mutate_genome(&G[i], i * 100 + k, k % 6, 1.0, .5, mo, 4, 6000, &t); G[i] = t; } }
    int n = NG_ * 7; Job *J = calloc(n, sizeof *J); Result *R = calloc(n, sizeof *R);
    for (int i = 0; i < n; i++) { J[i].fam = F[i % 7]; J[i].seed = mix(i); J[i].budget = 6000; J[i].truth_n = 20; J[i].start = i % 3; J[i].diag = i % 5 ? 0 : 10; J[i].gi = i / 7; }
    
#ifdef OLDAPI
    run_batch(G, J, NULL, R, n, th);
#else
    { int rc = run_batch(G, NG_, J, NULL, 0, R, n, th); if (rc) { printf("refused %d\n", rc); return 2; } }
#endif

    uint64_t h = 0; double ops = 0, runs = 0; for (int i = 0; i < n; i++) { h = hd(hd(hd(h, R[i].start_truth), R[i].final_truth), R[i].ops); h = H2(h, R[i].retains * 1000 + R[i].gens); for (int k = 0; k < R[i].final.S.len; k++) h = hd(H2(h, R[i].final.S.op[k]), R[i].final.S.val[k]); ops += R[i].ops; runs += R[i].runs; }
    printf("hash %016llx lineages %d runs %.0f ops %.0f\n", (unsigned long long)h, n, runs, ops); free(G); free(J); free(R); return 0;
}
