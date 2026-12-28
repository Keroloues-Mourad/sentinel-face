import numpy as np, pandas as pd
import nist_sp800_22_cell as N
rows=[]
for s in range(20):
    b=N.gen_aes_keystream(s)
    u=N.t_universal(b)[0][1]
    l=N.t_linear_complexity(b)[0][1]
    m=N.t_monobit(b)[0][1]
    rows.append((s,m,u,l,b[:16].tobytes().hex()))
d=pd.DataFrame(rows,columns=['seq','monobit','universal','lincomp','head'])
pd.set_option('display.width',200)
print(d.to_string(index=False))
print('uniform', 'u<.01',(d.universal<0.01).sum(),'l<.01',(d.lincomp<0.01).sum())
