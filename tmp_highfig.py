from docx import Document
import re
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i,p in enumerate(doc.paragraphs):
    t=p.text
    for m in re.finditer(r"(?:Figs?\.|Figure)\s*(\d+)", t):
        n=int(m.group(1))
        if n>=33:
            out.append(f"[{i}] n={n} :: {t[:200]}")
open("tmp_highfig.txt","w",encoding="utf-8").write("\n".join(out) or "none")
print("hits",len(out))
