import zipfile, io, glob
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim

def load(im):
    a=np.asarray(im.convert("L").resize((320,240), Image.LANCZOS),dtype=np.float32)
    a=(a-a.mean())/(a.std()+1e-6)
    return a

z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
docx=[]
for n in z.namelist():
    if n.startswith("word/media/"):
        try:
            im=Image.open(io.BytesIO(z.read(n)))
            docx.append((n,im.size,load(im)))
        except Exception: pass
nb=[]
for fn in glob.glob("nb_imgs/*"):
    im=Image.open(fn); nb.append((fn,im.size,load(im)))

rows=[]
for n,sz,a in docx:
    best=(-1,None,None)
    for fn,sz2,b in nb:
        s=ssim(a,b,data_range=4.0)
        if s>best[0]: best=(s,fn,sz2)
    rows.append((n,sz)+best)
rows.sort(key=lambda r:r[2], reverse=True)
out=[]
for n,sz,s,fn,sz2 in rows:
    out.append(f"{n} {sz} -> {fn} {sz2} ssim={s:.3f}")
open("tmp_ssim.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
