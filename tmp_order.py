from docx import Document
from docx.oxml.ns import qn
doc=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
body=doc.element.body
out=[]
idx=0
for p in body.iter(qn('w:p')):
    txt="".join(n.text or "" for n in p.iter(qn('w:t')))
    blips=p.findall('.//'+qn('a:blip'))
    if blips:
        for b in blips:
            rid=b.get(qn('r:embed'))
            part=doc.part.related_parts[rid]
            out.append(f"IMG{idx:02d} rid={rid} part={part.partname} text='{txt.strip()[:60]}'")
            idx+=1
    elif txt.strip().startswith(("Fig.","TABLE","Table")):
        out.append(f"CAP '{txt.strip()[:90]}'")
open("tmp_order.txt","w",encoding="utf-8").write("\n".join(out))
print("ok",idx)
