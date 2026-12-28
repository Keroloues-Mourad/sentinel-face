import zipfile, re, io
from docx import Document
from docx.oxml.ns import qn
from PIL import Image

p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
z=zipfile.ZipFile(p)
buf=[]
buf.append("paras %d tables %d shapes %d"%(len(doc.paragraphs),len(doc.tables),len(doc.inline_shapes)))
# casia / webface anywhere
hits={}
for n in z.namelist():
    if n.endswith(".xml") or n.endswith(".rels"):
        t=z.read(n).decode("utf-8","ignore").lower()
        c=t.count("casia"); w=t.count("webface")
        if c or w: hits[n]=(c,w)
buf.append("casia/webface hits: %s"%hits)
# captions
caps=[]
for x in doc.paragraphs:
    t=x.text.strip()
    m=re.match(r"^Fig\. (\d+)\.",t)
    if m: caps.append(int(m.group(1)))
buf.append("figure captions %d seq_ok=%s nums %s..%s dup=%s"%(len(caps),caps==list(range(1,len(caps)+1)),caps[:3],caps[-3:],[c for c in set(caps) if caps.count(c)>1]))
# tables
tcaps=[x.text.strip() for x in doc.paragraphs if x.text.strip().startswith("Table ")]
buf.append("table caption paras %d"%len(tcaps))
# image-only paragraphs & refs
used=[]
for i,para in enumerate(doc.paragraphs):
    d=para._p.findall('.//'+qn('w:drawing'))
    if d:
        for dr in d:
            for b in dr.findall('.//'+qn('a:blip')):
                used.append((i,b.get(qn('r:embed'))))
buf.append("drawing refs %d"%len(used))
# rels used vs parts
usedrids=set(r for _,r in used)
relimgs=[(rid,str(rel.target_part.partname)) for rid,rel in doc.part.rels.items() if rel.reltype.endswith("/image")]
buf.append("image rels %d used %d unused %s"%(len(relimgs),len(usedrids),[x for x in relimgs if x[0] not in usedrids]))
# aspect check
bad=[]
for sh in doc.inline_shapes:
    blip=sh._inline.graphic.graphicData.pic.blipFill.blip
    part=doc.part.related_parts[blip.embed]
    try: w,h=Image.open(io.BytesIO(part.blob)).size
    except Exception: continue
    ar_img=w/h; ar_box=sh.width/sh.height
    if abs(ar_img-ar_box)/ar_img>0.02:
        bad.append((str(part.partname),round(ar_img,3),round(ar_box,3)))
buf.append("aspect mismatches %d %s"%(len(bad),bad[:5]))
# empty paragraphs with drawing?
buf.append("empty paras with drawing %d"%sum(1 for x in doc.paragraphs if not x.text.strip() and x._p.findall('.//'+qn('w:drawing'))))
open("tmp_final.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
