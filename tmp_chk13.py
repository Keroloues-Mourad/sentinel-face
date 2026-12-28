from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in range(16,36):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:300]!r}")
out.append("=== para 463 runs ===")
p=doc.paragraphs[463]
out.append(repr(p.text))
for ri,r in enumerate(p.runs):
    out.append(f"run{ri} bold={r.bold} italic={r.italic} {r.text!r}")
out.append("=== headings list ===")
for i,p in enumerate(doc.paragraphs):
    if p.style.name.startswith(("Heading 1","Heading 2")):
        out.append(f"[{i}] {p.style.name}: {p.text[:100]}")
open("tmp_chk13.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
