import numpy as np
rng=np.random.default_rng(0); b=(rng.random(1_000_000)<0.5).astype(np.uint8)
print('mean',b.mean(),'ones',b.sum())
S=np.cumsum(2*b.astype(np.int64)-1)
print('S min/max',S.min(),S.max(),'zeros',np.count_nonzero(S==0))
for L in (5,6,7):
    Nn=len(b)//L
    blocks=b[:Nn*L].reshape(Nn,L).astype(np.int64)
    w=blocks@(1<<np.arange(L-1,-1,-1))
    print(L,'w max',w.max(),'unique',np.unique(w).size)
