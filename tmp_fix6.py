from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
target=None
for p in doc.paragraphs:
    if p.text.strip().startswith("In Section IV, all the details"):
        target=p; break
done=False
for r in target.runs:
    if "Section V also reports" in r.text:
        r.text=r.text.replace("Section V also reports", "; it also reports")
        done=True
        break
if not done:
    # fallback: single text rewrite
    t=target.text.replace("Section V also reports", "; it also reports")
    target.text=t
doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("fixed",done)
for p in doc.paragraphs:
    if p.text.strip().startswith("From the evaluation, the framework showed excellent"):
        print(p.text)
