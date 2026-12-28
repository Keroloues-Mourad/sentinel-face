from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i,p in enumerate(doc.paragraphs):
    if p.text.strip().startswith(("Table 2.","Figure 4.","Average recognition performance","Table XIX. NIST")):
        out.append(f"[{i}] style={p.style.name} text={p.text!r}")
        for ri,r in enumerate(p.runs):
            out.append(f"   run{ri}: {r.text!r}")
open("tmp_v2.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
