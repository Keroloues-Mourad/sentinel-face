import numpy as np, time, os, math
from scipy import stats
import nist_sp800_22_cell as N
def ur(n=1_000_000): return np.unpackbits(np.frombuffer(os.urandom(n//8),np.uint8))
def phi(b):
    n=b.size; L=7; Q=10*(1<<L); Nb=n//L; K=Nb-Q
    blocks=b[:Nb*L].reshape(Nb,L).astype(np.int64)
    w=blocks@(1<<np.arange(L-1,-1,-1)); T=np.zeros(1<<L,np.int64)
    for i in range(1,Q+1): T[w[i-1]]=i
    s=0.0
    for i in range(Q+1,Q+K+1):
        p=int(w[i-1]); s+=math.log2(i-T[p]); T[p]=i
    return s/K
t0=time.time(); pp=[]; pu=[]
for s in range(500):
    bp=N.gen_aes_keystream(s); bu=ur()
    pp.append((phi(bp), N.t_universal(bp)[0][1]))
    pu.append((phi(bu), N.t_universal(bu)[0][1]))
for tag,d in (("proj",np.array(pp)),("urandom",np.array(pu))):
    ph=d[:,0]; pv=d[:,1]
    print(tag,"fails",int((pv<0.01).sum()),"/500  fail%",round(100*(pv<0.01).mean(),2),
          "meanphi",round(ph.mean(),6),"sdphi",round(ph.std(),6),
          "KS",round(stats.kstest(pv,"uniform").pvalue,4))
print("NIST sigma",0.002768,"elapsed",round(time.time()-t0,1))
