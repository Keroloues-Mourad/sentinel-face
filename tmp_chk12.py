from docx import Document
from lxml import etree
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in [526,532,533]:
    p=doc.paragraphs[i]
    out.append(f"--- {i} style={p.style.name} text={p.text!r}")
    for ri,r in enumerate(p.runs):
        has=bool(r._element.findall('.//'+'{http://schemas.openxmlformats.org/drawingml/2006/main}blip'))
        out.append(f"  run{ri} img={has} text={r.text!r}")
    out.append("  XML="+etree.tostring(p._p,encoding='unicode')[:1200])
open("tmp_chk12.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
