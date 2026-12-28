import time, numpy as np
from nistrng import run_all_battery, pack_sequence, SP800_22R1A_BATTERY
rng=np.random.default_rng(1)
bits=(rng.random(1_000_000)<0.5).astype(np.int8)
for name,t in SP800_22R1A_BATTERY.items():
    t0=time.time(); r=run_all_battery.__globals__['run_by_name_battery'](name,bits,SP800_22R1A_BATTERY); dt=time.time()-t0
    print(f"{name:35s} {dt:7.2f}s", None if r is None else (r[0].passed, np.atleast_1d(r[0].score)[:4], np.atleast_1d(r[0].score).size))
