from docx import Document
import re
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
pats = ["casia","webface","7.318","four","table ","figure ","fig. ","figs. ","  "]
for pat in pats:
    print("#####", repr(pat))
    n=0
    for i,p in enumerate(doc.paragraphs):
        low=p.text.lower()
        if pat in low:
            n+=1
            if n<=40:
                print(f"  [{i}] {p.text[:200]!r}")
    print("  total", n)
