import zipfile, io
import numpy as np
from PIL import Image
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
buf=[]
for i in range(5,16):
    nm="word/media/image%d.png"%i
    a=np.asarray(Image.open(io.BytesIO(z.read(nm))).convert("L"))
    H,W=a.shape
    ink=(a<235)
    rows=ink.sum(axis=1)
    start=int(H*0.78)
    # build bands allowing 1-row gaps
    bands=[]
    j=start
    cur=None
    while j<H:
        if rows[j]>0:
            if cur is None: cur=[j,j,int(rows[j])]
            else: cur[1]=j; cur[2]=max(cur[2],int(rows[j]))
        else:
            if cur is not None and j-cur[1]>2:
                bands.append(cur); cur=None
        j+=1
    if cur is not None: bands.append(cur)
    buf.append("%s %dx%d bottom bands (start,end,maxink): %s"%(nm,W,H,bands))
open("tmp_bands.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
