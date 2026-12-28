import time, numpy as np
import nist_sp800_22_cell as N

rng=np.random.default_rng(0)
b=(rng.random(1_000_000)<0.5).astype(np.uint8)
for name,fn in N.TESTS:
    t=time.time(); r=fn(b); dt=time.time()-t
    ps=[p for _,p in r]
    print(f"{name:32s} {dt:6.2f}s  n={len(ps):3d}  minp={min(ps):.3e}  pass={sum(p>=0.01 for p in ps)}/{len(ps)}")
