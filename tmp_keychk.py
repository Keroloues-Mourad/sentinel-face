import numpy as np, hashlib
import nist_sp800_22_cell as N
keys=[N._GLOBAL_T.seed(f"nist-aes|{s}", N._salt_fn(N.SEED,100)(s), 0) for s in range(8)]
print("unique keys", len(set(keys)), "of 8")
print("key0", keys[0].hex()[:16], "key1", keys[1].hex()[:16])
b0=N.gen_aes_keystream(0)[:8192].astype(np.uint8)
b1=N.gen_aes_keystream(1)[:8192].astype(np.uint8)
b2=N.gen_aes_keystream(2)[:8192].astype(np.uint8)
print("hamming(b0,b1)", int((b0!=b1).sum()), "of", b0.size)
print("hamming(b0,b2)", int((b0!=b2).sum()))
print("corr(b0,b1)", round(float(np.corrcoef(b0.astype(float),b1.astype(float))[0,1]),4))
# cross-correlation at several lags
x=b0.astype(float)-0.5; y=b1.astype(float)-0.5
for lag in (0,1,2,7,64,1000):
    a=x[:len(x)-lag] if lag else x; b=y[lag:] if lag else y
    a=a-x.mean(); b=b-b.mean()
    c=float((a*b).mean()/ (a.std()*b.std()+1e-12))
    print("lag",lag,"corr",round(c,4))
