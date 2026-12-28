import zipfile, re
from docx import Document
p=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
doc=Document(p)
used=set()
for sh in doc.inline_shapes:
    rid=sh._inline.graphic.graphicData.pic.blipFill.blip.embed
    used.add(str(doc.part.related_parts[rid].partname))
z=zipfile.ZipFile(p)
media=sorted(n for n in z.namelist() if n.startswith("word/media/"))
unused=[n for n in media if "/"+n not in used and n not in used and n.replace("word/","/word/") not in used]
# normalize
usedn=set(u.lstrip("/") for u in used)
unused=[n for n in media if n not in usedn]
buf=["used %d media %d unused %d"%(len(usedn),len(media),len(unused))]
buf+=["UNUSED "+n+" %d bytes"%len(z.read(n)) for n in unused]
open("tmp_unused.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
