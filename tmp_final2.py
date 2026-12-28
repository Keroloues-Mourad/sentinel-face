from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
body=doc.element.body
seq=[]
for child in body.iterchildren():
    tag=child.tag.split('}')[-1]
    if tag=='p':
        p=Paragraph(child,doc)
        blips=child.findall('.//'+'{http://schemas.openxmlformats.org/drawingml/2006/main}blip')
        seq.append(('P',p.style.name,('[IMG] ' if blips else '')+p.text.strip()[:110]))
    elif tag=='tbl':
        t=Table(child,doc)
        seq.append(('T',f"{len(t.rows)}x{len(t.columns)}",' | '.join(c.text.strip()[:22] for c in t.rows[0].cells[:3])))
out.append("=== around average table ===")
for i,s in enumerate(seq):
    if 'Average recognition performance' in s[2] or 'Overview of the performance' in s[2] or 'highest AUC' in s[2]:
        for j in range(max(0,i-2),min(len(seq),i+4)):
            out.append(f"{j}: {seq[j]}")
        out.append('---')
out.append("=== end of figure block ===")
for i,s in enumerate(seq):
    if 'Fig. 44' in s[2] or 'Fig. 45' in s[2] or 'CONCLUSION' in s[2]:
        for j in range(max(0,i-2),min(len(seq),i+3)):
            out.append(f"{j}: {seq[j]}")
        out.append('---')
out.append("=== organization para ===")
for p in doc.paragraphs:
    if p.text.strip().startswith("In Section IV, all the details"):
        out.append(p.text)
out.append("=== index terms ===")
for p in doc.paragraphs:
    if p.text.strip().startswith("INDEX TERMS"):
        out.append(p.text)
open("tmp_final2.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
