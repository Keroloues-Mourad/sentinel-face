from docx import Document
import re
orig=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
out=[]
out.append("=== original: Table 10 mentions ===")
for i,p in enumerate(orig.paragraphs):
    if re.search(r"Table\s*10\b", p.text):
        out.append(f"[{i}] {p.text[:400]}")
out.append("=== original: embedding geometry caption ===")
for i,p in enumerate(orig.paragraphs):
    if "mbedding geometry" in p.text or "shared-key and per-user" in p.text:
        out.append(f"[{i}] ({p.style.name}) {p.text[:200]!r}")
out.append("=== original: As visualized in Fig ===")
for i,p in enumerate(orig.paragraphs):
    if p.text.strip().startswith("As visualized in Fig"):
        out.append(f"[{i}] {p.text[:400]}")
out.append("=== original: Figure 11/12 mentions ===")
for i,p in enumerate(orig.paragraphs):
    if re.search(r"Figures?\s*(11|12)\b", p.text):
        out.append(f"[{i}] {p.text[:200]}")
open("tmp_orig.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
