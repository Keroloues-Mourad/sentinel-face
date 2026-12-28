from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# check references for CASIA
for i,p in enumerate(doc.paragraphs):
    t=p.text
    if ('CASIA' in t or 'casia' in t.lower()) and i>=777:
        print(i, t[:200])
