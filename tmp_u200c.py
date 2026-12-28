import numpy as np, time, os, math
from scipy import stats
import nist_sp800_22_cell as N
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def aes_bits(key, nbits=1_000_000, nonce=b"\x00"*16):
    nb=(nbits+7)//8
    raw=Cipher(algorithms.AES(key),modes.CTR(nonce)).encryptor().update(b"\x00"*nb)
    return np.unpackbits(np.frombuffer(raw,np.uint8))[:nbits]

def phi(b):
    n=b.size; L=7; Q=10*(1<<L); Nb=n//L; K=Nb-Q
    blocks=b[:Nb*L].reshape(Nb,L).astype(np.int64)
    w=blocks@(1<<np.arange(L-1,-1,-1))
    T=np.zeros(1<<L,np.int64)
    for i in range(1,Q+1): T[w[i-1]]=i
    s=0.0
    for i in range(Q+1,Q+K+1):
        p=int(w[i-1]); s+=math.log2(i-T[p]); T[p]=i
    return s/K

# independent AES key
rng=np.random.default_rng(0)
res={}
for tag in ("indep","proj"):
    ps=[]; ph=[]
    for s in range(120):
        if tag=="indep":
            key=os.urandom(32); nonce=os.urandom(16)
            b=aes_bits(key,nonce=nonce)
        else:
            b=N.gen_aes_keystream(s)
        ph.append(phi(b))
        ps.append(N.t_universal(b)[0][1])
    ps=np.array(ps); ph=np.array(ph)
    print(tag,"fails",int((ps<0.01).sum()),"/120  meanphi",round(ph.mean(),5),
          "sdphi",round(ph.std(),5),"KS",round(stats.kstest(ps,"uniform").pvalue,3))
print("expected phi 6.1962507, sigma≈0.002768")
