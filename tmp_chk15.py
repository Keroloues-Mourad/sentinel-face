from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
t=doc.paragraphs[79].text
j=t.find(" ,")
print(repr(t[max(0,j-80):j+80]))
