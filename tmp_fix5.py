from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# locate average caption and the following table (T15)
cap=None
for p in doc.paragraphs:
    if p.text.strip().startswith("Table XVI. Average recognition performance"):
        cap=p; break
if cap is None:
    raise SystemExit("caption not found")
# ensure table follows caption or follows 1 empty para
nxt=cap._p.getnext()
tbl_el=None
guard=0
while nxt is not None and guard<4:
    if nxt.tag.endswith('}tbl'):
        tbl_el=nxt; break
    nxt=nxt.getnext(); guard+=1
if tbl_el is None:
    print("table not after caption; moving caption above table")
    # find the table whose next sibling is the caption
    for t in doc.tables:
        if t._tbl.getnext() is cap._p:
            t._tbl.addprevious(cap._p)
            break
else:
    print("caption already above table")
doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("saved")
