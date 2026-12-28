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
        blips=child.findall('.//'+'{http://schemas.openxmlformats.org/drawingml/2006/main}blip')
        hasobj=len(child.findall('.//'+'{http://schemas.openxmlformats.org/wordprocessingml/2006/main}object'))
        seq.append(('P',p.style.name,('IMG%d '%len(blips) if blips else '')+('OBJ ' if hasobj else '')+p.text[:80]))
    elif tag=='tbl':
        seq.append(('T','', ''))
out=[]
for i,s in enumerate(seq):
    if 'Embedding geometry' in s[2] or s[2].startswith('er shared-key') or 'Fig. 7' in s[2]:
        for j in range(max(0,i-4),min(len(seq),i+6)):
            out.append(f"{j}: {seq[j]}")
        out.append('---')
open("tmp_chk8.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
