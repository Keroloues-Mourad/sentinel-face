from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
# figure caption sequence
caps=[]
for i,p in enumerate(doc.paragraphs):
    m=re.match(r"\s*Fig\.\s*(\d+)\.", p.text)
    if m: caps.append((int(m.group(1)), i, p.text[:80]))
nums=[c[0] for c in caps]
out.append("captions count %d"%len(caps))
out.append("numbers: "+",".join(map(str,nums)))
dups=[n for n in set(nums) if nums.count(n)>1]
missing=[n for n in range(1,46) if n not in nums]
out.append("dups %s missing %s"%(dups,missing))
out.append("=== abstract ===")
out.append(doc.paragraphs[5].text)
out.append("=== index terms ===")
out.append(doc.paragraphs[6].text)
out.append("=== refs 35-38 ===")
for i,p in enumerate(doc.paragraphs):
    if re.match(r"\[3[5-8]\]", p.text.strip()):
        out.append(f"[{i}] {p.text[:200]}")
out.append("=== T15 caption + rows ===")
for i in range(424,430):
    out.append(f"[{i}] ({doc.paragraphs[i].style.name}) {doc.paragraphs[i].text[:160]!r}")
for row in doc.tables[15].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== T24 (own-token) ===")
for row in doc.tables[24].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== para 610 ===")
out.append(doc.paragraphs[610].text[:300])
open("tmp_finalchk.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
