import numpy as np, time
from scipy import stats
import nist_sp800_22_cell as N
rng=np.random.default_rng(321)
K=200; ps=[]
t0=time.time()
for s in range(K):
    b=(rng.random(1_000_000)<0.5).astype(np.uint8)
    ps.append(N.t_linear_complexity(b)[0][1])
ps=np.array(ps)
print("random lincomp fails",int((ps<0.01).sum()),"/",K,"= %.2f%%"%(100*(ps<0.01).mean()),
      "KS_p",round(stats.kstest(ps,"uniform").pvalue,3),"meanp",round(ps.mean(),3),"elapsed",round(time.time()-t0,1))
