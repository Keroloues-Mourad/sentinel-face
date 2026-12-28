from docx import Document
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc=Document(p)
print("paras",len(doc.paragraphs),"shapes",len(doc.inline_shapes))
