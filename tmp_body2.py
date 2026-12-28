from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
body=doc.element.body
seq=[]
for child in body.iterchildren():
    tag=child.tag.split('}')[-1]
    if tag=='p':
        p=Paragraph(child,doc)
        has_img = bool(child.findall('.//'+'{http://schemas.openxmlformats.org/drawingml/2006/main}blip'))
        seq.append(('P',p.style.name,('[IMG] ' if has_img else '')+p.text[:70]))
    elif tag=='tbl':
        t=Table(child,doc)
        seq.append(('T',f"{len(t.rows)}x{len(t.columns)}",' | '.join(c.text[:18] for c in t.rows[0].cells[:3])))
out=[]
for i,s in enumerate(seq):
    if 'Overall Performance Comparison' in s[2] or 'Receiver Operating' in s[2]:
        for j in range(max(0,i-2),min(len(seq),i+10)):
            out.append(f"{j}: {seq[j]}")
        out.append('---')
# find image paragraph index
for i,s in enumerate(seq):
    if '[IMG]' in s[2]:
        out.append(f"IMG at {i}: {s}")
open("tmp_body2.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
