from docx import Document
from docx.oxml.ns import qn
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
buf=[]
for i in range(405,432):
    para=doc.paragraphs[i]
    n=len(para._p.findall('.//'+qn('w:drawing')))
    buf.append("[%d] shapes=%d style=%s | %s"%(i,n,para.style.name,para.text.strip()[:200]))
open("tmp_ctx.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
