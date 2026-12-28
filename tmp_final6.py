from docx import Document
import re
doc=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
out=[]
out.append("paras %d tables %d shapes %d"%(len(doc.paragraphs),len(doc.tables),len(doc.inline_shapes)))
tabs=[re.match(r"(TABLE|Table)\s+([IVX]+)\.",p.text.strip()).group(2) for p in doc.paragraphs if re.match(r"(TABLE|Table)\s+[IVX]+\.",p.text.strip())]
out.append("tables: "+",".join(tabs))
figs=[int(m.group(1)) for p in doc.paragraphs for m in [re.match(r"Fig\.\s*(\d+)\.",p.text.strip())] if m]
out.append("figs %d-%d count %d unique %d"%(min(figs),max(figs),len(figs),len(set(figs))))
out.append("avg caption: "+[p.text for p in doc.paragraphs if "Average recognition performance" in p.text][0][:110])
out.append("fig7: "+[p.text for p in doc.paragraphs if p.text.strip().startswith("Fig. 7.")][0])
out.append("table XV ref: "+str([p.text[:60] for p in doc.paragraphs if p.text.strip().startswith("In Table XV,")]))
bad=[i for i,p in enumerate(doc.paragraphs) if any(k in p.text.lower() for k in ['casia','webface','7.318'])]
out.append("bad paras: %s"%bad)
open("tmp_final6.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
