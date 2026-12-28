import numpy as np, math
import nist_sp800_22_cell as N
rng=np.random.default_rng(0); b=(rng.random(1_000_000)<0.5).astype(np.uint8)

# universal debug
n=b.size; L=7; Q=10*(1<<L); Nn=n//L; K=Nn-Q
blocks=b[:Nn*L].reshape(Nn,L).astype(np.int64)
w=blocks@(1<<np.arange(L-1,-1,-1))
T=np.zeros(1<<L,np.int64)
for i in range(1,Q+1): T[w[i-1]]=i
s=0.0; unseen=0
for i in range(Q+1,Q+K+1):
    pat=w[i-1]
    if T[pat]==0: unseen+=1
    s+=math.log2(i-T[pat]); T[pat]=i
phi=s/K
c=0.7-0.8/L+(4+32/L)*K**(-3/L)/15
sig=c*math.sqrt(3.238/K)
print('L,Q,K',L,Q,K,'phi',phi,'expected',7.1836656,'c',c,'sigma',sig,'unseen',unseen,'p',math.erfc(abs(phi-7.1836656)/(math.sqrt(2)*sig)))

# excursions debug
S=np.cumsum(2*b.astype(np.int64)-1)
zeros=np.flatnonzero(S==0)
print('zeros',len(zeros),'constraint',max(0.005*math.sqrt(n),500))
try:
    r=N.t_random_excursions(b); print(r[:2])
except Exception as e:
    import traceback; traceback.print_exc()
