import numpy as np, time
import nist_sp800_22_cell as N
t0=time.time()
uf=[]; lf=[]; ph=[]
for s in range(60):
    b=N.gen_aes_keystream(s)
    u=N.t_universal(b)[0][1]; l=N.t_linear_complexity(b)[0][1]
    uf.append(u<0.01); lf.append(l<0.01)
print("AES 60 seq: universal fails",sum(uf),"lincomp fails",sum(lf),"time",round(time.time()-t0,1))
