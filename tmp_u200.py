import numpy as np, time
from scipy import stats
import nist_sp800_22_cell as N
t0=time.time()
pa=[]; pn=[]
rng=np.random.default_rng(5)
for s in range(200):
    pa.append(N.t_universal(N.gen_aes_keystream(s))[0][1])
    pn.append(N.t_universal((rng.random(1_000_000)<0.5).astype(np.uint8))[0][1])
pa=np.array(pa); pn=np.array(pn)
for tag,p in (("AES",pa),("numpy",pn)):
    print(tag,"fails",int((p<0.01).sum()),"/200  KS_p",round(stats.kstest(p,"uniform").pvalue,3),
          "mean",round(p.mean(),3),"min",f"{p.min():.4f}","5 smallest",np.round(np.sort(p)[:5],4))
print("elapsed",round(time.time()-t0,1))
