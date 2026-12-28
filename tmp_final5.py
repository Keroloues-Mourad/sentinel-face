from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
start=None
for i,p in enumerate(doc.paragraphs):
    if p.text.strip()=="Statistical Randomness Evaluation Using NIST SP 800-22":
        start=i; break
for i in range(start-2, start+10):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name})")
    out.append(p.text)
    out.append("")
open("tmp_final5.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
