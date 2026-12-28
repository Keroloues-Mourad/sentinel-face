from docx import Document
from docx.shared import Emu
doc=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
out=[]
for i,sh in enumerate(doc.inline_shapes):
    w=sh.width/914400; h=sh.height/914400
    try:
        img=sh._inline.graphic.graphicData.pic.blipFill.blip
        rid=img.embed
        part=doc.part.related_parts[rid]
        px_w,px_h=part.image.size
        dpi_x,dpi_y=part.image.dpi
    except Exception as e:
        px_w=px_h=dpi_x=dpi_y=0
    out.append(f"{i:2d} disp={w:5.2f}x{h:5.2f}in native={px_w}x{px_h} dpi={dpi_x:.0f} effDPI={px_w/w if w else 0:.0f}")
open("tmp_img.txt","w",encoding="utf-8").write("\n".join(out))
print("count",len(doc.inline_shapes))
