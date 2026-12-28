from rapidocr_onnxruntime import RapidOCR
import zipfile, io
import numpy as np
from PIL import Image
engine=RapidOCR()
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
buf=[]
for i in range(5,16):
    nm="word/media/image%d.png"%i
    im=Image.open(io.BytesIO(z.read(nm))).convert("RGB")
    res,_=engine(np.asarray(im))
    H=im.size[1]
    lines=[]
    for box,txt,conf in (res or []):
        ys=[p[1] for p in box]; xs=[p[0] for p in box]
        lines.append((int(min(ys)),int(max(ys)),int(min(xs)),int(max(xs)),txt,round(float(conf),2)))
    lines.sort()
    fig=[l for l in lines if l[4].lower().startswith("figure")]
    buf.append("=== %s %dx%d OCR lines %d ==="%(nm,im.size[0],H,len(lines)))
    for l in lines[-8:]:
        buf.append("  y %d-%d x %d-%d %s"%(l[0],l[1],l[2],l[3],l[4][:90]))
    buf.append("  FIGLINE: %s"%fig)
open("tmp_ocrpos.txt","w",encoding="utf-8").write("\n".join(buf))
print("done")
