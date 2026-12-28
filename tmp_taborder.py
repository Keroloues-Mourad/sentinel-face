from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
body=doc.element.body
out=[]
for ti,t in enumerate(doc.tables):
    prev=t._tbl.getprevious(); nxt=t._tbl.getnext()
    pv=Paragraph(prev,doc).text[:70] if prev is not None and prev.tag.endswith('}p') else None
    nx=Paragraph(nxt,doc).text[:70] if nxt is not None and nxt.tag.endswith('}p') else None
    out.append(f"T{ti} {len(t.rows)}x{len(t.columns)} | PREV={pv!r} | NEXT={nx!r}")
open("tmp_taborder.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
