import zipfile, io, glob, re
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim

z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
def loadd(n):
    im=Image.open(io.BytesIO(z.read(n))); return im
nbi={}
for fn in glob.glob("nb_imgs/*"):
    nbi[fn]=Image.open(fn)

pat=re.compile(r"^(\S+) \((\d+), (\d+)\) -> (\S+) \((\d+), (\d+)\) ssim=([\d.]+)")
rows=[]
for line in open("tmp_ssim.txt",encoding="utf-8"):
    m=pat.match(line.strip())
    if not m: continue
    n=m.group(1); fn=m.group(4); s0=float(m.group(7))
    if s0<=0.5: continue
    a=loadd(n); b=nbi[fn]
    # resize a to b size
    a2=a.convert("L").resize(b.size, Image.LANCZOS)
    b2=b.convert("L")
    s=ssim(np.array(a2),np.array(b2),data_range=255)
    # color ssim
    s3=ssim(np.array(a.convert("RGB").resize(b.size,Image.LANCZOS)),np.array(b.convert("RGB")),data_range=255,channel_axis=2)
    rows.append((n,a.size,fn,b.size,s,s3))
rows.sort(key=lambda r:r[4],reverse=True)
out=[f"{n} {sz} -> {fn} {sz2} ssim_gray={s:.4f} ssim_rgb={s3:.4f}" for n,sz,fn,sz2,s,s3 in rows]
open("tmp_ssim2.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
