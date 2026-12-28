from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in [461,462,463]:
    t=doc.paragraphs[i].text
    out.append(f"=== {i} ===")
    out.append(ascii(t))
open("tmp_chk17.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
