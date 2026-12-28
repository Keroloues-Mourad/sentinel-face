from docx import Document
from docx.oxml.ns import qn
import zipfile, io
from PIL import Image
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
print("paras",len(doc.paragraphs),"tables",len(doc.tables),"shapes",len(doc.inline_shapes))
caps=[x.text.strip() for x in doc.paragraphs if x.text.strip().startswith(("Fig. ","Figure "))]
print("captions",len(caps),caps[0][:40],"...",caps[-1][:50])
buf=[]
for i in range(408,427):
    para=doc.paragraphs[i]
    n=len(para._p.findall('.//'+qn('w:drawing')))
    buf.append("[%d] shapes=%d style=%s | %s"%(i,n,para.style.name,para.text.strip()[:90]))
open("tmp_ctx3.txt","w",encoding="utf-8").write("\n".join(buf))
# enhanced image dims mapped to shapes
z=zipfile.ZipFile(p)
for nm in ["word/media/image%d.png"%i for i in range(5,16)]:
    im=Image.open(io.BytesIO(z.read(nm)))
    buf2=getattr(Image.open(io.BytesIO(z.read(nm))),"size")
print("media count",len([n for n in z.namelist() if n.startswith("word/media/")]))
# no CASIA in xml
xml=z.read("word/document.xml").decode("utf-8").lower()
print("casia hits",xml.count("casia"),"webface hits",xml.count("webface"))
print("ok")
