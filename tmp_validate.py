import time, numpy as np
from scipy import stats
import nist_sp800_22_cell as N

K=40
rng=np.random.default_rng(123)
pools={name: [] for name,_ in N.TESTS}
elig={name: 0 for name,_ in N.TESTS}
t0=time.time()
for s in range(K):
    b=(rng.random(1_000_000)<0.5).astype(np.uint8)
    for name,fn in N.TESTS:
        ps=[p for _,p in fn(b) if np.isfinite(p)]
        if ps: elig[name]+=1
        pools[name].extend(ps)
    print('seq',s+1,'elapsed',round(time.time()-t0,1))
print()
for name,_ in N.TESTS:
    ps=np.array(pools[name])
    if ps.size==0:
        print(f"{name:32s} no data"); continue
    ks=stats.kstest(ps,'uniform')
    frac=np.mean(ps>=0.01)
    print(f"{name:32s} elig={elig[name]:2d}/{K} n_p={ps.size:5d} frac_p>=.01={frac:.3f} KS p={ks.pvalue:.3f} {'OK' if ks.pvalue>0.01 else 'SUSPECT'}")
