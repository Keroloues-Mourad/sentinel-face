import zipfile, io
import numpy as np
from PIL import Image
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
rows=[]
for i in range(2,72):
    nm="word/media/image%d.png"%i
    try: b=z.read(nm)
    except KeyError: continue
    im=Image.open(io.BytesIO(b)).convert("RGB")
    a=np.asarray(im).astype(np.float32)
    white=(a.min(axis=2)>235).mean()
    sat=(a.max(axis=2)-a.min(axis=2)).mean()
    std=a.std()
    rows.append((nm,im.size[0],im.size[1],white,sat,std))
for r in rows:
    print("%-18s %4dx%-4d white=%.2f sat=%5.1f std=%5.1f"%r)
