from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in [551,557,558,10,31,702,703,610]:
    p=doc.paragraphs[i]
    out.append(f"[{i}] style={p.style.name} runs={[(r.text, bool(r._element.findall('.//'+'{http://schemas.openxmlformats.org/drawingml/2006/main}blip'))) for r in p.runs]}")
out.append("=== T2 ===")
for row in doc.tables[2].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== T3 ===")
for row in doc.tables[3].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== T6 ===")
for row in doc.tables[6].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== NIST para 463 codepoints ===")
t=doc.paragraphs[463].text
for seg in ["6.28","10","decision"]:
    j=t.find(seg)
    if j>=0:
        out.append(repr(t[max(0,j-8):j+14]))
open("tmp_chk10.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
