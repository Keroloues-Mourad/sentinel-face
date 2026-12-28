import numpy as np
rng=np.random.default_rng(1)
for n in (1000,10000,100000,1000000):
    Js=[]
    for _ in range(8):
        b=(rng.random(n)<0.5)
        S=np.cumsum(2*b.astype(np.int64)-1)
        Js.append(int(np.count_nonzero(S==0)))
    print(n, Js, 'expected~', round((2*n/np.pi)**0.5,1))
