/* Built with the address and undefined-behaviour sanitizers by tests/native/test_player.py. Any memory error stops the program. */
#include "../../improver/meta_improver/player.c"
int main(void) {
    Rng r; rng_seed(&r, 20331225); double sum = 0; long plays = 0;
    for (int round = 0; round < 6000; round++) {
        Recipe v = {.n = 1 + (int)(rng_random(&r) * (round % 10 ? 18 : 24)), .pack_a = round & 1, .pack_b = round >> 1 & 1, .jobs = round >> 2 & 1, .link = round >> 3 & 1};
        v.by_value = !v.jobs; v.chain = v.jobs && !v.link && !v.pack_b; if (v.jobs) v.pack_a = 0;
        v.spread = rng_random(&r); v.corr = 2 * rng_random(&r) - 1; v.rest = sqrt(1 - v.corr * v.corr);
        v.part_a = .05 + .6 * rng_random(&r); v.part_b = .05 + .6 * rng_random(&r); v.horizon = rng_random(&r); v.density = rng_random(&r);
        Task *t = malloc(sizeof *t); make_task(&v, (uint64_t)rng_word(&r) << (round % 33), t);
        const Task *both[2] = {t, t};
        for (int j = 0; j < 6; j++) {
            double w[K], out[2];
            for (int k = 0; k < K; k++) w[k] = j == 0 ? 0 : j == 1 ? 200 * rng_random(&r) - 100 : j == 2 ? 1 : rng_random(&r) < .5 ? 0 : rng_gauss(&r);
            play_all(both, 2, w, out); plays += 2;
            if (t->optimum > 0 && (out[0] != out[1] || out[0] < 0 || out[0] > 1 + 1e-6)) { printf("bad result %g\n", out[0]); return 1; }
            if (t->optimum > 0) sum += out[0];
        }
        free(t);
    }
    printf("%ld plays, sum %.3f\n", plays, sum); return 0;
}
