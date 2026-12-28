from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for ti in [2,3,6,13,14,16,18,19,21,23,25]:
    t=doc.tables[ti]
    print(f"===== TABLE OBJECT {ti}: {len(t.rows)}x{len(t.columns)}")
    for ri,row in enumerate(t.rows):
        print(ri, " | ".join(c.text.strip().replace("\n"," ")[:38] for c in row.cells))
