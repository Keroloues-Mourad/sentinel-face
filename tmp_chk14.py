from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in [26,27]:
    out.append(f"[{i}] {doc.paragraphs[i].text}")
open("tmp_chk14.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
