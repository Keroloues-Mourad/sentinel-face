import numpy as np, math, time
import nist_sp800_22_cell as N
t0=time.time()
rows=[]
for s in range(20):
    b=N.gen_aes_keystream(s)
    u=N.t_universal(b)[0][1]
    l=N.t_linear_complexity(b)[0][1]
    rows.append((s,u,l))
    print(s, f"{u:.4f}", f"{l:.4f}")
arr=np.array([(u,l) for _,u,l in rows])
print("universal fails", (arr[:,0]<0.01).sum(), "lincomp fails", (arr[:,1]<0.01).sum(), "time", round(time.time()-t0,1))
