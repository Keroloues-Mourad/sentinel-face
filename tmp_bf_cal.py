import numpy as np, time
from scipy import stats
import nist_sp800_22_cell as N

rng = np.random.default_rng(31)
t0 = time.time()
ps = []
for s in range(400):
    b = (rng.random(1_000_000) < 0.5).astype(np.uint8)
    ps.append(N.t_block_frequency(b)[0][1])
ps = np.array(ps)
print("block freq: fails", int((ps < 0.01).sum()), "/", ps.size,
      "= %.2f%%" % (100 * (ps < 0.01).mean()),
      "KS", round(stats.kstest(ps, "uniform").pvalue, 3),
      "mean", round(ps.mean(), 3), "elapsed", round(time.time() - t0, 1))
