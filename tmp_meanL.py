import numpy as np, time
import nist_sp800_22_cell as N
rng=np.random.default_rng(7)
M=500
# generate many blocks
NB=60000
bits=(rng.random((NB,M))<0.5).astype(np.uint8)
t0=time.time()
Ls=np.empty(NB,np.int16)
packed=np.packbits(bits,axis=1,bitorder='big')
for i in range(NB):
    R=int.from_bytes(packed[i].tobytes(),'big')
    Ls[i]=N._bm_linear_complexity(R,M)
print("empirical mean L",round(float(Ls.mean()),6),"sd",round(float(Ls.std()),6))
print("doc mu (M even) 250.222222  C mu 250.277778")
print("SE of mean ~",round(float(Ls.std())/np.sqrt(NB),6),"elapsed",round(time.time()-t0,1))
