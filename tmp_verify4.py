from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append("=== T15 average ===")
for row in doc.tables[15].rows:
    out.append(" | ".join(c.text.strip() for c in row.cells))
out.append("=== paras 428-456 ===")
for i in range(428,457):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:180]!r}")
out.append("=== table casia scan ===")
for ti,t in enumerate(doc.tables):
    txt=" ".join(c.text for r in t.rows for c in r.cells).lower()
    if "casia" in txt or "webface" in txt:
        out.append(f"T{ti} has casia")
out.append("=== special chars in NIST paras ===")
for i in [462,463]:
    t=doc.paragraphs[i].text
    for kw in ["= 0.01","10"]:
        j=t.find(kw)
        if j>=0:
            seg=t[max(0,j-12):j+12]
            out.append(f"[{i}] {seg!r} ords={[ord(ch) for ch in seg]}")
out.append("=== refs tail ===")
for i,p in enumerate(doc.paragraphs):
    if p.text.strip().startswith("[36]") or p.text.strip().startswith("[37]") or p.text.strip().startswith("[38]"):
        out.append(f"[{i}] {p.text[:220]}")
open("tmp_verify4.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
