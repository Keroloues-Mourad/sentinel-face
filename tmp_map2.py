from docx import Document
from docx.oxml.ns import qn
p=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
doc=Document(p)
buf=[]
for pi,para in enumerate(doc.paragraphs):
    for dr in para._p.findall('.//'+qn('w:drawing')):
        blips=dr.findall('.//'+qn('a:blip'))
        for b in blips:
            rid=b.get(qn('r:embed'))
            part=doc.part.related_parts[rid]
            buf.append("para %d rid %s %s text='%s'"%(pi,rid,part.partname,para.text.strip()[:40]))
open("tmp_map2.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
