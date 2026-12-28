from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
for i in range(515,575):
    p=doc.paragraphs[i]
    out.append(f"[{i}] ({p.style.name}) {p.text[:100]!r}")
out.append("=== nist ascii ===")
t=doc.paragraphs[463].text
j=t.find("6.28")
seg=t[j-5:j+60]
out.append(ascii(seg))
open("tmp_chk11.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
