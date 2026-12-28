import time, numpy as np
from scipy import stats
import nist_sp800_22_cell as N

K=60
rng=np.random.default_rng(999)
pools={name: [] for name,_ in N.TESTS}
fail={name: 0 for name,_ in N.TESTS}
elig={name: 0 for name,_ in N.TESTS}
t0=time.time()
for s in range(K):
    b=(rng.random(1_000_000)<0.5).astype(np.uint8)
    for name,fn in N.TESTS:
        ps=[p for _,p in fn(b) if np.isfinite(p)]
        if ps: elig[name]+=1
        fail[name]+=sum(p<0.01 for p in ps)
        pools[name].extend(ps)
for name,_ in N.TESTS:
    ps=np.array(pools[name])
    if ps.size==0:
        print(f"{name:30s} no data"); continue
    frac=fail[name]/ps.size
    ks=stats.kstest(ps,"uniform").pvalue
    flag="" if (0.001 < frac < 0.03 and ks>0.001) else "  <-- CHECK"
    print(f"{name:30s} n_p={ps.size:5d} fail={frac*100:5.2f}%  KS_p={ks:.3f}{flag}")
print("elapsed", round(time.time()-t0,1))
