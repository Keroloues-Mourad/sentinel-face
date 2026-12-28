from docx import Document
import re, zipfile
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append("paras %d tables %d shapes %d sections %d"%(len(doc.paragraphs),len(doc.tables),len(doc.inline_shapes),len(doc.sections)))
tabs=[re.match(r"(TABLE|Table)\s+([IVX]+)\.",p.text.strip()).group(2) for p in doc.paragraphs if re.match(r"(TABLE|Table)\s+[IVX]+\.",p.text.strip())]
out.append("table caps: "+",".join(tabs))
figs=[int(m.group(1)) for p in doc.paragraphs for m in [re.match(r"Fig\.\s*(\d+)\.",p.text.strip())] if m]
out.append("fig caps: %d..%d count=%d missing=%s"%(min(figs),max(figs),len(figs),[n for n in range(1,46) if n not in figs]))
out.append("=== NIST mentions ===")
for i,p in enumerate(doc.paragraphs):
    t=p.text
    if "NIST" in t:
        out.append(f"[{i}] ({p.style.name}) {t[:150]}")
out.append("=== words count ===")
words=sum(len(p.text.split()) for p in doc.paragraphs)
out.append(str(words))
out.append("=== leftover suspicious ===")
for pat in [r"\.\.(?!\.)"," ,","\b(und|WebFace)\b",r"Fig\. 4\b",r"Figure 1[12]\b"]:
    hits=[]
    for i,p in enumerate(doc.paragraphs):
        if re.search(pat,p.text): hits.append(i)
    out.append(f"{pat!r}: {hits[:15]}")
# image-caption adjacency for Fig45
for i,p in enumerate(doc.paragraphs):
    if p.text.strip().startswith("Fig. 45."):
        prev=doc.paragraphs[i-1]
        blips=prev._p.findall('.//'+'{http://schemas.openxmlformats.org/drawingml/2006/main}blip')
        out.append(f"Fig45 at {i}, previous has image: {bool(blips)}")
open("tmp_final3.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
