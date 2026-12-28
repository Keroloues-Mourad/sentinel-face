from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in range(437,470):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:280]!r}")
out.append("=== 700-705 ===")
for i in range(700,706):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:400]!r}")
open("tmp_ctx9.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
