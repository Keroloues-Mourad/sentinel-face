from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
p=doc.paragraphs[79]
done=False
for r in p.runs:
    if "integer value , the quotient" in r.text:
        r.text=r.text.replace("integer value , the quotient","integer value, the quotient"); done=True; break
if not done:
    t=p.text.replace("integer value , the quotient","integer value, the quotient")
    p.text=t
doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("fixed",done)
