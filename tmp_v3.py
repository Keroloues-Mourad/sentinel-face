from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i,p in enumerate(doc.paragraphs):
    if "Average recognition performance" in p.text:
        out.append(f"[{i}] {p.text!r}")
t=doc.paragraphs[462].text
j=t.find("40 sequences")
out.append(ascii(t[j:j+80]))
open("tmp_v3.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
