import numpy as np, time
from scipy import stats
import nist_sp800_22_cell as N

rng = np.random.default_rng(99)
K = 150
rv = {}
cs = []
t0 = time.time()
for s in range(K):
    b = (rng.random(1_000_000) < 0.5).astype(np.uint8)
    r = N.t_random_excursions_variant(b)
    for name, p in r:
        rv.setdefault(name, []).append(p)
    cs.append([p for _, p in N.t_cusum(b)])

print("per-x failure rate for Random Excursions Variant:")
for name, ps in rv.items():
    ps = np.array(ps)
    print(" ", name, "fail%", round(100 * (ps < 0.01).mean(), 2),
          "KS", round(stats.kstest(ps, "uniform").pvalue, 3))
cs = np.array(cs)
for i, nm in enumerate(["cusum fwd", "cusum rev"]):
    print(nm, "fail%", round(100 * (cs[:, i] < 0.01).mean(), 2),
          "KS", round(stats.kstest(cs[:, i], "uniform").pvalue, 3))
print("elapsed", round(time.time() - t0, 1))
