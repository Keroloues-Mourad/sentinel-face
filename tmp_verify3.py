from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for ti,t in enumerate(doc.tables):
    out.append(f"T{ti}: {len(t.rows)}x{len(t.columns)} | " + " ; ".join(" | ".join(c.text.strip() for c in row.cells[:5]) for row in t.rows[:2]))
out.append("=== NIST TABLE (T19) ===")
for row in doc.tables[19].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== T2 ===")
for row in doc.tables[2].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== paragraph reprs ===")
for i in [5,462,463,610,735,747,748]:
    p=doc.paragraphs[i]
    out.append(f"[{i}] {p.style.name} {p.text!r}")
out.append("=== inline shapes ===")
out.append(f"count {len(doc.inline_shapes)}")
open("tmp_verify3.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
