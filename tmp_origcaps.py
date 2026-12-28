from docx import Document
import re
orig=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
out=[]
for i,p in enumerate(orig.paragraphs):
    if re.match(r"\s*(TABLE|Table)\s*\d+", p.text.strip()):
        out.append(f"[{i}] {p.text.strip()[:110]!r}")
open("tmp_origcaps.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
