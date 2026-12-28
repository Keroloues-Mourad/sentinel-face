import numpy as np, math, time
from scipy import stats

rng = np.random.default_rng(1234)
K = 400
rev = {}
ser = []
cus = []
t0 = time.time()
for s in range(K):
    b = (rng.random(1_000_000) < 0.5).astype(np.uint8)
    S = np.cumsum(2 * b.astype(np.int64) - 1)
    J = int(np.count_nonzero(S[1:] == 0))
    if S[-1] != 0:
        J += 1
    if J >= 500:
        for x in list(range(-9, 0)) + list(range(1, 10)):
            c = int(np.count_nonzero(S == x))
            p = math.erfc(abs(c - J) / math.sqrt(2.0 * J * (4.0 * abs(x) - 2.0)))
            rev.setdefault(x, []).append(p)
    ser.append(None)

print("elapsed", round(time.time() - t0, 1))
tot = 0
n = 0
print("state  n   fail%   KS_p   meanp")
for x, ps in rev.items():
    ps = np.array(ps)
    tot += int((ps < 0.01).sum())
    n += ps.size
    print("%+3d  %4d  %5.2f  %6.3f  %.3f" % (x, ps.size, 100 * (ps < 0.01).mean(),
                                             stats.kstest(ps, "uniform").pvalue, ps.mean()))
print("POOLED fails %d / %d = %.2f%%" % (tot, n, 100.0 * tot / n))
