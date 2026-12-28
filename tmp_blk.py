from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in range(672,735):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:200]!r}")
open("tmp_blk.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
