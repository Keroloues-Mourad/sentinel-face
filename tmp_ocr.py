from rapidocr_onnxruntime import RapidOCR
import zipfile, io
from PIL import Image
import numpy as np
engine=RapidOCR()
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
for nm in ["image5.png","image6.png","image8.png","image13.png","image20.png","image24.png","image71.png"]:
    im=Image.open(io.BytesIO(z.read("word/media/"+nm))).convert("RGB")
    arr=np.asarray(im)
    res,_=engine(arr)
    out=" | ".join(t[1] for t in (res or []))
    print("=== ",nm, im.size, "===")
    print(out[:600])
    print()
