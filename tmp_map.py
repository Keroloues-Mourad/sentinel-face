import zipfile, io, glob, os, re
import numpy as np, cv2
from PIL import Image

def gray(im, maxw=1100):
    w,h=im.size
    if w>maxw:
        im=im.resize((maxw,max(1,int(h*maxw/w))), Image.LANCZOS)
    return np.array(im.convert("L"))

sift=cv2.SIFT_create(nfeatures=1200)
bf=cv2.BFMatcher()

docx_path=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
z=zipfile.ZipFile(docx_path)
docx=[]
for n in sorted(z.namelist()):
    if n.startswith("word/media/") and n.endswith(".png"):
        im=Image.open(io.BytesIO(z.read(n)))
        if im.size[0]<900: continue
        docx.append((n,im.size,im,gray(im)))
cands=[]
for fn in glob.glob("nb_imgs/*"):
    im=Image.open(fn); cands.append((fn,im.size,im,gray(im)))
root=r"C:\graduation face id\New folder (17)"
for fn in glob.glob(root+r"\sentinel_work_*\results\graphs\*.png"):
    im=Image.open(fn); cands.append((fn,im.size,im,gray(im)))
for fn in glob.glob(root+r"\sentinel_work_*\results\*_cancellable.png"):
    im=Image.open(fn); cands.append((fn,im.size,im,gray(im)))

desc={}
def feats(key,g):
    if key not in desc:
        desc[key]=sift.detectAndCompute(g,None)
    return desc[key]

rows=[]
for n,sz,im,g in docx:
    k1,d1=feats(n,g)
    if d1 is None or len(k1)<20: continue
    best=[]
    for fn,sz2,im2,g2 in cands:
        r1=sz[0]/sz[1]; r2=sz2[0]/sz2[1]
        if abs(r1-r2)/r1>0.18: continue
        k2,d2=feats(fn,g2)
        if d2 is None or len(k2)<20: continue
        m=bf.knnMatch(d1,d2,k=2)
        good=[a for a,b in m if a.distance<0.75*b.distance]
        if len(good)<12: continue
        src=np.float32([k1[x.queryIdx].pt for x in good]).reshape(-1,1,2)
        dst=np.float32([k2[x.trainIdx].pt for x in good]).reshape(-1,1,2)
        H,mask=cv2.findHomography(src,dst,cv2.RANSAC,4.0)
        inl=int(mask.sum()) if mask is not None else 0
        best.append((inl,len(good),fn,sz2))
    best.sort(reverse=True)
    rows.append((n,sz,best[:3]))

buf=[]
for n,sz,b in rows:
    buf.append("%s %dx%d"%(n,sz[0],sz[1]))
    for inl,g,fn,sz2 in b:
        buf.append("   inl=%4d good=%4d %s %dx%d"%(inl,g,fn,sz2[0],sz2[1]))
open("tmp_map.txt","w",encoding="utf-8").write("\n".join(buf))
print("done",len(rows))
