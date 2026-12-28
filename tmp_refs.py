from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if re.match(r"(Fig\.|Figure|FIGURE)\s*\d+\.", t):
        continue
    for m in re.finditer(r"\b(Figs?\.|Figures?)\s*(\d+)", t):
        out.append(f"[{i}] {m.group(0)} :: {t[:170]}")
out.append("=== table text refs (non-caption) ===")
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if re.match(r"(TABLE|Table)\s+[IVX0-9]+\.", t) and len(t)<140:
        continue
    for m in re.finditer(r"\b(Table|TABLE)\s+([0-9]+|[IVX]+)\b", t):
        out.append(f"[{i}] {m.group(0)} :: {t[:170]}")
open("tmp_refs.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
