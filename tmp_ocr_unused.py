from rapidocr_onnxruntime import RapidOCR
import zipfile, io
from PIL import Image
import numpy as np
engine=RapidOCR()
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
names=["image1.jpeg","image52.png","image53.png","image54.png","image55.png","image56.png","image57.png","image58.png","image60.png","image64.png","image69.png","image70.png"]
buf=[]
for nm in names:
    im=Image.open(io.BytesIO(z.read("word/media/"+nm))).convert("RGB")
    res,_=engine(np.asarray(im))
    out=" | ".join(t[1] for t in (res or []))
    buf.append("=== %s %s ===\n%s\n"%(nm,im.size,out[:1000]))
open("tmp_ocr_unused.txt","w",encoding="utf-8").write("\n".join(buf))
print("done")
