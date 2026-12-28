import zipfile, io
from docx import Document
from PIL import Image
p=r"C:\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx"
import os
p=os.path.expanduser(r"~\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
doc=Document(p)
want={"image20.png","image21.png","image25.png","image26.png","image63.png","image66.png","image68.png"}
for sh in doc.inline_shapes:
    part=doc.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed]
    nm=str(part.partname).split("/")[-1]
    if nm in want:
        w,h=Image.open(io.BytesIO(part.blob)).size
        ar=w/h; box=sh.width/sh.height
        print("%s native %dx%d ar %.3f box %.3f d%+.1f%%"%(nm,w,h,ar,box,100*(box-ar)/ar))
