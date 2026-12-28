import time, numpy as np
import nist_sp800_22_cell as N
t=time.time(); b=N.gen_aes_keystream(0); print("aes gen", round(time.time()-t,2), b.mean())
t=time.time(); h=N.gen_hkdf_seeds(0); print("hkdf gen", round(time.time()-t,2), h.mean())
t=time.time(); s=N.gen_salts(0); print("salt gen", round(time.time()-t,2), s.mean())
t=time.time(); tp=N.gen_template_bits(0); print("template gen", round(time.time()-t,2), tp.size, tp.mean())
