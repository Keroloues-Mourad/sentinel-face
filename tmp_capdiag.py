import zipfile, io
import numpy as np
from PIL import Image
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
buf=[]
for i in range(5,16):
    nm="word/media/image%d.png"%i
    im=Image.open(io.BytesIO(z.read(nm))).convert("L")
    a=np.asarray(im)
    H,W=a.shape
    ink=(a<200)
    rows=ink.sum(axis=1)
    nz=np.nonzero(rows>0)[0]
    top=int(nz[0]); bot=int(nz[-1])
    # candidate caption band at bottom
    t=bot
    gap=0
    # walk up from bottom while ink present, allow gaps up to 2
    j=bot; last=bot
    while j>=0:
        if rows[j]>0:
            t=j; last=j; gap=0
        else:
            gap+=1
            if gap>2: break
        j-=1
    cap_h=bot-t+1
    # gap above caption
    j=t-1; g=0
    while j>=0 and rows[j]==0:
        g+=1; j-=1
    fig_bot=j
    # horizontal extent of caption band
    band=ink[t:bot+1,:]
    cols=np.nonzero(band.any(axis=0))[0]
    span=(int(cols[0]),int(cols[-1])) if len(cols) else (0,0)
    buf.append("%s %dx%d content_rows %d..%d cap %d..%d h=%d gap=%d fig_bottom=%d capspan=%s capink=%d"%(
        nm,W,H,top,bot,t,bot,cap_h,g,fig_bot,span,int(band.sum())))
open("tmp_capdiag.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
