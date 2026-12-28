import numpy as np, time, os
from scipy import stats
import nist_sp800_22_cell as N
def bits_urandom(n=1_000_000):
    return np.unpackbits(np.frombuffer(os.urandom(n//8),np.uint8))
t0=time.time()
pa=[]; pu=[]
for s in range(200):
    pa.append(N.t_universal(N.gen_aes_keystream(s))[0][1])
    pu.append(N.t_universal(bits_urandom())[0][1])
for tag,p in (("AES",np.array(pa)),("urandom",np.array(pu))):
    print(tag,"fails",int((p<0.01).sum()),"/200 KS_p",round(stats.kstest(p,"uniform").pvalue,3),"mean",round(p.mean(),3))
print("elapsed",round(time.time()-t0,1))
