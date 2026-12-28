from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if re.match(r"(FIGURE|Figure|Fig\.?)\s*[1-4]\b", t):
        out.append(f"[{i}] ({p.style.name}) {t[:150]!r}")
out.append("=== HEADINGS ===")
for i,p in enumerate(doc.paragraphs):
    if p.style.name.startswith(("Heading","H1","H2")) or p.text.strip().isupper() and len(p.text.strip())>6 and len(p.text.strip())<70:
        out.append(f"[{i}] ({p.style.name}) {p.text.strip()[:90]!r}")
open("tmp_chk7.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
