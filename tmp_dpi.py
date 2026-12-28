from docx import Document
from docx.oxml.ns import qn
from PIL import Image
import io
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
buf=[]
for i,sh in enumerate(doc.inline_shapes):
    blip=sh._inline.graphic.graphicData.pic.blipFill.blip
    rid=blip.embed; part=doc.part.related_parts[rid]
    nm=str(part.partname).split("/")[-1]
    try:
        im=Image.open(io.BytesIO(part.blob)); w,h=im.size
    except Exception:
        w=h=0
    win=sh.width/914400.0; hin=sh.height/914400.0
    dpi=w/win if win else 0
    if nm in ["image%d.png"%k for k in range(5,16)] or dpi<300:
        buf.append("%-18s %4dx%-4d  %.2fx%.2f in  %.0f dpi"%(nm,w,h,win,hin,dpi))
open("tmp_dpi.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
