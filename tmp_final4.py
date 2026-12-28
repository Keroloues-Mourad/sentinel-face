from docx import Document
import re, shutil
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
out=[]
t=doc.paragraphs[79].text
out.append("79: "+repr(t[:160]))
out.append("refs:")
nums=[]
for p in doc.paragraphs:
    m=re.match(r"\[(\d+)\]", p.text.strip())
    if m:
        nums.append(int(m.group(1)))
out.append(str(nums))
out.append("sequential: %s"% (nums==list(range(1,39))))
# citations to 38
for i,p in enumerate(doc.paragraphs):
    if "[38]" in p.text and not p.text.strip().startswith("[38]"):
        out.append(f"cite38 [{i}] {p.text[:180]}")
# NIST ref full
for p in doc.paragraphs:
    if p.text.strip().startswith("[38]"):
        out.append("REF38: "+p.text)
        break
open("tmp_final4.txt","w",encoding="utf-8").write("\n".join(out))
print("ok")
