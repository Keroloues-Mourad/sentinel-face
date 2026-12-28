import time
import numpy as np, pandas as pd
import nist_sp800_22_cell as N
pd.set_option("display.width",250); pd.set_option("display.max_columns",20)
label,gen,nbits,nseq=N.SOURCES[1]
t=time.time(); per=[N.run_battery(gen(s)) for s in range(20)]
rows=N._aggregate(per)
print(N._fmt(pd.DataFrame(rows)).to_string(index=False))
print('time',round(time.time()-t,1))
