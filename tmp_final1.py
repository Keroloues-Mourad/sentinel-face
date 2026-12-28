from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
import re, zipfile
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append(f"paras {len(doc.paragraphs)} tables {len(doc.tables)} shapes {len(doc.inline_shapes)}")
# table order with nearest preceding caption
body=doc.element.body
prev=None; ti=0; msgs=[]
for child in body.iterchildren():
    tag=child.tag.split('}')[-1]
    if tag=='p':
        p=Paragraph(child,doc)
        if re.match(r"(TABLE|Table)\s+[IVX]+\.", p.text.strip()):
            prev=p.text.strip()[:80]
    elif tag=='tbl':
        t=Table(child,doc)
        cap=prev or "(none)"
        msgs.append(f"T{ti}: {cap}")
        ti+=1; prev=None
out.extend(msgs)
out.append("=== caption sequence ===")
caps=[re.match(r"(TABLE|Table)\s+([IVX]+)\.",p.text.strip()).group(2) for p in doc.paragraphs if re.match(r"(TABLE|Table)\s+[IVX]+\.",p.text.strip())]
out.append(",".join(caps))
out.append("=== figure caption sequence ===")
figs=[int(m.group(1)) for p in doc.paragraphs for m in [re.match(r"Fig\.\s*(\d+)\.",p.text.strip())] if m]
out.append(str(figs))
out.append("missing: %s"%[n for n in range(1,46) if n not in figs])
# leftovers
for k in ["casia","webface","7.318","four datasets","four benchmark","four facial","four different","  dataset","Table 10","Table XXVI"]:
    ph=[i for i,p in enumerate(doc.paragraphs) if k.lower() in p.text.lower()]
    out.append(f"LEFT {k!r}: {ph}")
# xml scan
z=zipfile.ZipFile(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
hits=[]
for name in z.namelist():
    if name.endswith(('.xml','.rels')):
        d=z.read(name).decode('utf-8','ignore').lower()
        for kw in ['casia','webface']:
            if kw in d: hits.append((name,kw))
out.append("XML casia/webface: %s"%hits)
# nist block
out.append("=== NIST block ===")
for i in range(455,466):
    out.append(f"[{i}] ({doc.paragraphs[i].style.name}) {doc.paragraphs[i].text[:230]}")
out.append("=== NIST table head/tail ===")
t=doc.tables[18]
out.append(" | ".join(c.text for c in t.rows[0].cells))
out.append(" | ".join(c.text for c in t.rows[1].cells))
out.append(" | ".join(c.text for c in t.rows[-1].cells))
open("tmp_final1.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
