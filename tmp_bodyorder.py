from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
body=doc.element.body
out=[]
seq=[]
for child in body.iterchildren():
    tag=child.tag.split('}')[-1]
    if tag=='p':
        p=Paragraph(child,doc)
        seq.append(('P',p.style.name,p.text[:90]))
    elif tag=='tbl':
        t=Table(child,doc)
        seq.append(('T',f"{len(t.rows)}x{len(t.columns)}",t.rows[0].cells[0].text[:40]))
for i,s in enumerate(seq):
    if 'NIST' in s[2] or 'Reconstruction' in s[2] or 'CONCLUSION' in s[2]:
        for j in range(max(0,i-3), min(len(seq), i+6)):
            out.append(f"{j}: {seq[j]}")
        out.append('---')
open("tmp_bodyorder.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
