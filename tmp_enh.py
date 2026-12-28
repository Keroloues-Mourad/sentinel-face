import zipfile, io, os
import numpy as np, cv2
from PIL import Image

src=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
z=zipfile.ZipFile(src)
os.makedirs("enh",exist_ok=True)
buf=[]
for i in range(5,16):
    nm="word/media/image%d.png"%i
    im=Image.open(io.BytesIO(z.read(nm))).convert("RGB")
    a=np.asarray(im)
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    ink=(g<235)
    rows=ink.sum(axis=1); H,W=g.shape
    start=int(H*0.72)
    bands=[]; cur=None
    for j in range(start,H):
        if rows[j]>0:
            if cur is None: cur=[j,j]
            else: cur[1]=j
        else:
            if cur is not None and j-cur[1]>2:
                bands.append(cur); cur=None
    if cur is not None: bands.append(cur)
    if len(bands)<2:
        cap_start=H; content_bottom=H-1
    else:
        cap_start=bands[-1][0]; content_bottom=bands[-2][1]
    crop=min(max(cap_start-4,0), content_bottom+10, H)
    im2=im.crop((0,0,W,crop))
    big=im2.resize((im2.size[0]*3, im2.size[1]*3), Image.LANCZOS)
    b=np.asarray(big).astype(np.float32)
    blur=cv2.GaussianBlur(b,(0,0),1.1)
    b=cv2.addWeighted(b,1.30,blur,-0.30,0)
    b=np.clip(b,0,255).astype(np.uint8)
    out=Image.fromarray(b)
    fn="enh/image%d.png"%i
    out.save(fn,optimize=True,dpi=(300,300))
    buf.append("image%d %dx%d -> crop %d -> %dx%d  bytes %d"%(i,W,H,crop,out.size[0],out.size[1],os.path.getsize(fn)))
open("tmp_enh.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
