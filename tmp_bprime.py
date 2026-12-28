import numpy as np, os, time
from scipy import stats
import nist_sp800_22_cell as N
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
Z=b"\x00"*16
def bits(key,n=1_000_000):
    raw=Cipher(algorithms.AES(key),modes.CTR(Z)).encryptor().update(b"\x00"*(n//8))
    return np.unpackbits(np.frombuffer(raw,np.uint8))[:n]
t0=time.time()
for tag in ("Bprime_hkdf_otherseed","Aprime_randkey"):
    pv=[]; keys=[]
    for s in range(200):
        if tag.startswith("Bprime"):
            k=N.CancellableTransform(N._eval_key(777),dim=512).seed(f"nist-aes|{s}", N._salt_fn(777,101)(s), 0)
        else:
            k=os.urandom(32)
        keys.append(k); pv.append(N.t_universal(bits(k))[0][1])
    pv=np.array(pv)
    allbits=np.unpackbits(np.frombuffer(b"".join(keys),np.uint8))
    print(tag,"fails",int((pv<0.01).sum()),"/200","KS",round(stats.kstest(pv,"uniform").pvalue,3),
          "keybits_mean",round(float(allbits.mean()),4))
print("elapsed",round(time.time()-t0,1))
