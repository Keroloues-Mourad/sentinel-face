from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for row in doc.tables[18].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
open("tmp_nisttab.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
