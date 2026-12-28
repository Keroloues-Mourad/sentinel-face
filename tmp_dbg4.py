import numpy as np, math
rng=np.random.default_rng(0); b=(rng.random(1_000_000)<0.5).astype(np.uint8)
def phi(L):
    n=len(b); Q=10*(1<<L); N=n//L; K=N-Q
    blocks=b[:N*L].reshape(N,L).astype(np.int64)
    w=blocks@(1<<np.arange(L-1,-1,-1))
    T={}
    s=0.0
    for i in range(1,Q+K+1):
        p=int(w[i-1])
        if i>Q:
            s+=math.log2(i-T.get(p,0))
        T[p]=i
    return s/K
for L in (5,6,7):
    print(L, phi(L))
