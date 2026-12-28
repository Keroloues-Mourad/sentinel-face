from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
out.append(f"paragraphs {len(doc.paragraphs)} tables {len(doc.tables)}")
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip().replace("\n"," ")
    if not t: continue
    s=p.style.name if p.style else ""
    out.append(f"[{i}] ({s}) {t}")
open(r"C:\New-folder--17-\tmp_dump.txt","w",encoding="utf-8").write("\n".join(out))
print("written", len(out))
