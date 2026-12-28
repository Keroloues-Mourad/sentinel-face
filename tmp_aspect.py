import zipfile, io
from docx import Document
from PIL import Image
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p); z=zipfile.ZipFile(p)
media=[n for n in z.namelist() if n.startswith("word/media/")]
print("media",len(media))
used=set()
for sh in doc.inline_shapes:
    part=doc.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed]
    used.add(str(part.partname).lstrip("/"))
print("unused media",[m for m in media if m not in used])
bad=[]
for sh in doc.inline_shapes:
    part=doc.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed]
    w,h=Image.open(io.BytesIO(part.blob)).size
    ar=w/h; box=sh.width/sh.height
    d=100*(box-ar)/ar
    if abs(d)>1.5:
        bad.append("%s ar %.3f box %.3f d%+.1f%% %.2fx%.2f in"%(str(part.partname),ar,box,d,sh.width/914400,sh.height/914400))
print("\n".join(bad))
