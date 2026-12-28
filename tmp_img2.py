from docx import Document
from PIL import Image
import io
doc=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
out=[]
seen={}
for i,sh in enumerate(doc.inline_shapes):
    w=sh.width/914400; h=sh.height/914400
    blip=sh._inline.graphic.graphicData.pic.blipFill.blip
    rid=blip.embed
    part=doc.part.related_parts[rid]
    blob=part.blob
    try:
        im=Image.open(io.BytesIO(blob))
        px=im.size
    except Exception as e:
        px=("?","?")
    out.append(f"{i:2d} disp={w:5.2f}x{h:5.2f}in px={px[0]}x{px[1]} effDPI={px[0]/w if w else 0:6.0f} part={part.partname}")
    seen[rid]=seen.get(rid,0)+1
out.append("unique images %d"%len(seen))
open("tmp_img2.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
