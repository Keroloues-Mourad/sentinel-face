from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append(f"paras {len(doc.paragraphs)} tables {len(doc.tables)} shapes {len(doc.inline_shapes)}")
out.append("=== stale figure refs (Figure/Figs without dot, low numbers) ===")
for i,p in enumerate(doc.paragraphs):
    for m in re.finditer(r"\b(Figure|Figs?\.)\s*(\d+)", p.text):
        n=int(m.group(2))
        if i>500 and n<33:
            out.append(f"[{i}] {m.group(0)} :: {p.text[:130]}")
out.append("=== table refs ===")
for i,p in enumerate(doc.paragraphs):
    for m in re.finditer(r"\b(Table|TABLE)\s+([0-9]+|[IVX]+)\b", p.text):
        if not m.group(2).isdigit():
            out.append(f"[{i}] {m.group(0)} :: {p.text[:120]}")
open("tmp_stale.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
