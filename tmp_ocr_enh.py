from rapidocr_onnxruntime import RapidOCR
from PIL import Image
import numpy as np
engine=RapidOCR()
buf=[]
for nm in ["image5","image6","image12","image15"]:
    im=Image.open("enh/%s.png"%nm).convert("RGB")
    res,_=engine(np.asarray(im))
    txt=" | ".join(t[1] for t in (res or []))
    buf.append("=== %s %s ===\n%s\n"%(nm,im.size,txt[:900]))
open("tmp_ocr_enh.txt","w",encoding="utf-8").write("\n".join(buf))
print("done")
