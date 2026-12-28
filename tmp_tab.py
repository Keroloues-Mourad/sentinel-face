import re
from docx import Document
p=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
doc=Document(p)
seen=[]
for x in doc.paragraphs:
    for m in re.finditer(r"(?i)\btable\s+([IVXL]+)\b",x.text):
        seen.append(m.group(1))
# dedupe preserving order
order=[]
for s in seen:
    if s not in order: order.append(s)
print(len(seen),"mentions;",len(order),"unique:",order)
