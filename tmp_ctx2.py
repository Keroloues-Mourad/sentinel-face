from docx import Document
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
buf=[]
for i in (412,418,420,424):
    buf.append("=== [%d] ==="%i)
    buf.append(doc.paragraphs[i].text)
open("tmp_ctx2.txt","w",encoding="utf-8").write("\n\n".join(buf))
print("ok")
