from docx import Document
import re, zipfile
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append("=== paras 495-540 ===")
for i in range(495,541):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:110]!r}")
out.append("=== T14 (Table XV) ===")
for row in doc.tables[14].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== paras 600-620 ===")
for i in range(600,621):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:200]!r}")
out.append("=== raw xml scan ===")
z=zipfile.ZipFile(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for name in z.namelist():
    if name.endswith('.xml'):
        data=z.read(name).decode('utf-8','ignore').lower()
        for kw in ['casia','webface']:
            if kw in data:
                out.append(f"{name}: {kw} x{data.count(kw)}")
open("tmp_chk6.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
