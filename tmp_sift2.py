import zipfile, io, glob, re
import numpy as np, cv2
from PIL import Image

def gray(im, maxw=1600):
    w,h=im.size
    if w>maxw:
        im=im.resize((maxw,int(h*maxw/w)), Image.LANCZOS)
    return np.array(im.convert("L"))

sift=cv2.SIFT_create(nfeatures=3000)
bf=cv2.BFMatcher()

z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
docx={}
for n in z.namelist():
    if n.startswith("word/media/"):
        try:
            im=Image.open(io.BytesIO(z.read(n))); docx[n]=(im.size,im)
        except Exception: pass
nbi={}
for fn in glob.glob("nb_imgs/*"):
    im=Image.open(fn); nbi[fn]=(im.size,im)

def match_score(im1,im2):
    g1=gray(im1); g2=gray(im2)
    k1,d1=sift.detectAndCompute(g1,None); k2,d2=sift.detectAndCompute(g2,None)
    if d1 is None or d2 is None or len(k1)<10 or len(k2)<10: return 0,0
    m=bf.knnMatch(d1,d2,k=2)
    good=[a for a,b in m if a.distance<0.75*b.distance]
    if len(good)<8: return 0,len(good)
    src=np.float32([k1[g.queryIdx].pt for g in good]).reshape(-1,1,2)
    dst=np.float32([k2[g.trainIdx].pt for g in good]).reshape(-1,1,2)
    H,mask=cv2.findHomography(src,dst,cv2.RANSAC,5.0)
    inl=int(mask.sum()) if mask is not None else 0
    return inl,len(good)

rows=[]
pat=re.compile(r"^(\S+) \((\d+), (\d+)\) -> (\S+) \((\d+), (\d+)\) ssim=([\d.]+)")
for line in open("tmp_ssim.txt",encoding="utf-8"):
    m=pat.match(line.strip())
    if not m: continue
    n=m.group(1); fn=m.group(4); s=float(m.group(7))
    if s<=0.5: continue
    sz=docx[n][0]; im=docx[n][1]; im2=nbi[fn][1]
    inl,good=match_score(im,im2)
    rows.append((n,sz,fn,inl,good,s))
rows.sort(key=lambda r:r[3],reverse=True)
out=[f"{n} {sz} -> {fn} inl={inl} good={good} ssim={s:.3f}" for n,sz,fn,inl,good,s in rows]
open("tmp_sift.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
