from docx import Document
doc=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
buf=[]
for i in range(411,427):
    p=doc.paragraphs[i]
    buf.append("[%d] %s"%(i,p.text.strip()))
open("tmp_qualtext.txt","w",encoding="utf-8").write("\n\n".join(buf))
print("ok")
