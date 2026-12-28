from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append(f"paragraphs {len(doc.paragraphs)} tables {len(doc.tables)}")
bad = ["casia","webface","7.318","four benchmark","four facial","four datasets","four different","  dataset"]
for pat in bad:
    hits=[i for i,p in enumerate(doc.paragraphs) if pat in p.text.lower()]
    out.append(f"BAD {pat!r}: {hits}")
out.append("---- table captions in paragraphs ----")
for i,p in enumerate(doc.paragraphs):
    if re.search(r"\b(TABLE|Table)\s+[IVX]+\b", p.text):
        out.append(f"[{i}] {p.text[:160]}")
out.append("---- figure captions ----")
for i,p in enumerate(doc.paragraphs):
    if re.search(r"\b(Fig\.|Figure)\s*\d+", p.text):
        out.append(f"[{i}] {p.text[:140]}")
out.append("---- NIST area ----")
for i,p in enumerate(doc.paragraphs):
    if 455 <= i <= 500:
        out.append(f"[{i}] ({p.style.name}) {p.text[:260]}")
open("tmp_verify2.txt","w",encoding="utf-8").write("\n".join(out))
print("written")
