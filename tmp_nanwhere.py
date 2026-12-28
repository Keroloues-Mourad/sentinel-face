from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
p = doc.paragraphs[384].text
low=p.lower()
idx=low.find('nan')
print(p[max(0,idx-60):idx+80])
