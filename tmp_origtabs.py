from docx import Document
from docx.text.paragraph import Paragraph
orig=Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
out=[]
for ti,t in enumerate(orig.tables):
    prev=t._tbl.getprevious()
    pv=Paragraph(prev,orig).text.strip()[:90] if prev is not None and prev.tag.endswith('}p') else None
    out.append(f"T{ti} {len(t.rows)}x{len(t.columns)} PREV={pv!r}")
open("tmp_origtabs.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
