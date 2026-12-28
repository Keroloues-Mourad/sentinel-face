from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
keys=["0.95774","2.18450","2.19725","1.92400","494,414","10,575","46.75","543,365","163,009","346,090","148,324","CASIA","WebFace","7.318","four datasets","four benchmark","four facial","four different"]
for k in keys:
    ph=[i for i,p in enumerate(doc.paragraphs) if k.lower() in p.text.lower()]
    th=[]
    for ti,t in enumerate(doc.tables):
        txt=" ".join(c.text for r in t.rows for c in r.cells)
        if k.lower() in txt.lower(): th.append(ti)
    if ph or th:
        out.append(f"{k}: paras {ph} tables {th}")
open("tmp_verify5.txt","w",encoding="utf-8").write("\n".join(out) or "none")
print("\n".join(out) or "none")
