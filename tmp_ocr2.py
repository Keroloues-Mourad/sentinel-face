from rapidocr_onnxruntime import RapidOCR
import zipfile, io
from PIL import Image
import numpy as np
engine=RapidOCR()
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
buf=[]
for nm in ["image5.png","image6.png","image7.png","image8.png","image9.png","image10.png","image11.png","image12.png","image13.png","image14.png","image15.png","image16.png","image17.png","image18.png","image19.png","image20.png","image24.png","image35.png","image45.png","image71.png"]:
    im=Image.open(io.BytesIO(z.read("word/media/"+nm))).convert("RGB")
    res,_=engine(np.asarray(im))
    out=" | ".join(t[1] for t in (res or []))
    buf.append("=== %s %s ===\n%s\n"%(nm,im.size,out[:1200]))
open("tmp_ocr.txt","w",encoding="utf-8").write("\n".join(buf))
print("done")
