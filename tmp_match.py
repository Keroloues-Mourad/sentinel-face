import zipfile, io, os, glob
from PIL import Image
import numpy as np

def dhash(im, s=16):
    im=im.convert("L").resize((s+1,s), Image.LANCZOS)
    a=np.asarray(im,dtype=np.int16)
    return (a[:,1:]>a[:,:-1]).flatten()

def ahash(im, s=16):
    im=im.convert("L").resize((s,s), Image.LANCZOS)
    a=np.asarray(im,dtype=np.float32)
    return (a>a.mean()).flatten()

z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
docx=[]
for n in z.namelist():
    if n.startswith("word/media/"):
        b=z.read(n)
        try: im=Image.open(io.BytesIO(b)); sz=im.size
        except Exception: continue
        docx.append((n,sz,dhash(im),ahash(im)))
nb=[]
for fn in glob.glob("nb_imgs/*"):
    im=Image.open(fn); nb.append((fn,im.size,dhash(im),ahash(im)))

rows=[]
for n,sz,d1,a1 in docx:
    best=None
    for fn,sz2,d2,a2 in nb:
        dist=np.count_nonzero(d1!=d2)/len(d1)
        dist2=np.count_nonzero(a1!=a2)/len(a1)
        score=dist+0.3*dist2
        if best is None or score<best[0]:
            best=(score,fn,sz2,dist,dist2)
    rows.append((n,sz,best))

rows.sort(key=lambda r:r[2][0])
out=[]
for n,sz,b in rows:
    score,fn,sz2,d1,d2=b
    out.append(f"{n} {sz} -> {fn} {sz2} score={score:.3f} d={d1:.3f}/{d2:.3f}")
open("tmp_match.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
