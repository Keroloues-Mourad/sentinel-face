from docx import Document
from docx.oxml.ns import qn
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
buf=[]
for i,para in enumerate(doc.paragraphs):
    t=para.text.strip()
    if t.lower().startswith(("fig.","figure")):
        n=len(para._p.findall('.//'+qn('w:drawing')))
        buf.append("[%d] shapes=%d style=%s | %s"%(i,n,para.style.name,t[:160]))
open("tmp_caps.txt","w",encoding="utf-8").write("\n".join(buf))
print(len(buf))
