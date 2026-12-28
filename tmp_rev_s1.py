import numpy as np, math, os, time
import nist_sp800_22_cell as N

def show(tag, gens, k=20):
    ps = []
    js = []
    for s in range(k):
        b = gens(s)
        S = np.cumsum(2 * b.astype(np.int64) - 1)
        J = int(np.count_nonzero(S[1:] == 0)) + (0 if S[-1] == 0 else 1)
        js.append(J)
        for x in list(range(-9, 0)) + list(range(1, 10)):
            c = int(np.count_nonzero(S == x))
            ps.append(math.erfc(abs(c - J) / math.sqrt(2.0 * J * (4.0 * abs(x) - 2.0))))
    ps = np.array(ps)
    idx = np.minimum((ps * 10).astype(int), 9)
    cnt = np.bincount(idx, minlength=10)
    chi2 = float(np.sum((cnt - ps.size / 10.0) ** 2 / (ps.size / 10.0)))
    from scipy import stats
    print(tag, "nev", ps.size, "J range", min(js), max(js),
          "fail%", round(100 * (ps < 0.01).mean(), 2),
          "meanp", round(ps.mean(), 3),
          "chi2_p", "%.2e" % stats.chi2.sf(chi2, 9),
          "KS", round(stats.kstest(ps, "uniform").pvalue, 3))
    print("  bins", cnt)

show("AES", N.gen_aes_keystream)
show("urandom", lambda s: np.unpackbits(np.frombuffer(os.urandom(125000), np.uint8)))
