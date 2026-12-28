import numpy as np, math
from scipy import stats

rng = np.random.default_rng(5)
K = 80
z1 = []
for s in range(K):
    b = (rng.random(1_000_000) < 0.5).astype(np.int8)
    S = np.cumsum(2 * b - 1)
    J = int(np.count_nonzero(S[1:] == 0))
    if S[-1] != 0:
        J += 1
    c = int(np.count_nonzero(S == 1))
    z1.append((c - J) / math.sqrt(2.0 * J * 2.0))
z1 = np.array(z1)
print("z mean", round(z1.mean(), 3), "sd", round(z1.std(), 3),
      "KS vs N(0,1)", round(stats.kstest(z1, "norm").pvalue, 3))
print("p-values from NIST formula: mean", round(stats.norm.sf(np.abs(z1)).mean(), 3))
