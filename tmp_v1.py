from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
# physical order of tables with preceding caption
body=doc.element.body
seq=[]
for child in body.iterchildren():
    tag=child.tag.split('}')[-1]
    if tag=='p':
        p=Paragraph(child,doc)
        seq.append(('P',p.style.name,p.text.strip()))
    elif tag=='tbl':
        t=Table(child,doc)
        seq.append(('T','',f"{len(t.rows)}x{len(t.columns)}"))
prev_cap=None
ti=0
for kind,style,text in seq:
    if kind=='P' and re.match(r"(TABLE|Table)\s+[IVX]+\.", text):
        prev_cap=text
    if kind=='T':
        out.append(f"T{ti}  <-- {prev_cap}")
        ti+=1
        prev_cap=None
out.append("=== in-text table refs ===")
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if re.match(r"(TABLE|Table)\s+[IVX]+\.", t):
        continue
    for m in re.finditer(r"\b(Table|TABLE)\s+([0-9]+|[IVX]+)\b", t):
        out.append(f"[{i}] {m.group(0)} :: {t[:120]}")
out.append("=== all figure refs ===")
for i,p in enumerate(doc.paragraphs):
    for m in re.finditer(r"\b(Fig\.|Figure|Figs\.|Figures)\s*(\d+)", p.text):
        out.append(f"[{i}] {m.group(0)} :: {p.text.strip()[:120]}")
open("tmp_v1.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
