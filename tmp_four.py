from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i,p in enumerate(doc.paragraphs):
    if "four" in p.text.lower():
        j=p.text.lower().find("four")
        out.append(f"[{i}] ...{p.text[max(0,j-60):j+80]}...")
for ti,t in enumerate(doc.tables):
    txt=" ".join(c.text for r in t.rows for c in r.cells)
    if "four" in txt.lower(): out.append(f"T{ti}: four")
open("tmp_four.txt","w",encoding="utf-8").write("\n".join(out) or "none")
print("ok")
