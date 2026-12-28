from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Desktop\sent to maria.docx")
# locate table 22
t = doc.tables[22]
for ri,row in enumerate(t.rows):
    print(ri, [c.text.strip() for c in row.cells])
# also show neighboring paragraphs by scanning body elements? Easier: search
