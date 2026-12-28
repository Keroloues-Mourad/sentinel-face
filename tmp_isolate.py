import numpy as np, time, os, math
from scipy import stats
import nist_sp800_22_cell as N
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def bits(key, nonce, n=1_000_000):
    nb=(n+7)//8
    raw=Cipher(algorithms.AES(key),modes.CTR(nonce)).encryptor().update(b"\x00"*nb)
    return np.unpackbits(np.frombuffer(raw,np.uint8))[:n]
def phi(b):
    n=b.size; L=7; Q=10*(1<<L); Nb=n//L; K=Nb-Q
    blocks=b[:Nb*L].reshape(Nb,L).astype(np.int64)
    w=blocks@(1<<np.arange(L-1,-1,-1)); T=np.zeros(1<<L,np.int64)
    for i in range(1,Q+1): T[w[i-1]]=i
    s=0.0
    for i in range(Q+1,Q+K+1):
        p=int(w[i-1]); s+=math.log2(i-T[p]); T[p]=i
    return s/K
Z=b"\x00"*16
t0=time.time()
for tag in ("A_randkey_zerononce","B_hkdf_zerononce","C_randkey_randnonce"):
    ph=[]; pv=[]
    for s in range(300):
        if tag.startswith("B"):
            key=N._GLOBAL_T.seed(f"nist-aes|{s}", N._salt_fn(N.SEED,100)(s), 0); nonce=Z
        elif tag.startswith("A"):
            key=os.urandom(32); nonce=Z
        else:
            key=os.urandom(32); nonce=os.urandom(16)
        b=bits(key,nonce); ph.append(phi(b)); pv.append(N.t_universal(b)[0][1])
    ph=np.array(ph); pv=np.array(pv)
    print(tag,"fails",int((pv<0.01).sum()),"/300 fail%",round(100*(pv<0.01).mean(),2),
          "meanphi",round(ph.mean(),6),"sdphi",round(ph.std(),6),"KS",round(stats.kstest(pv,"uniform").pvalue,3))
print("elapsed",round(time.time()-t0,1))
