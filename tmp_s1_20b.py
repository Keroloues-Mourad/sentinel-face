import time
import numpy as np, pandas as pd
import nist_sp800_22_cell as N
pd.set_option("display.width",200)
t0=time.time()
per=[N.run_battery(N.gen_aes_keystream(s)) for s in range(20)]
rows=N._aggregate(per)
print(N._fmt(pd.DataFrame(rows)).to_string(index=False))
print("time",round(time.time()-t0,1))
