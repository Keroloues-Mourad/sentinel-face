from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# table 16 is XVII? print around
for ti in [14,15,16,17,24]:
    t=doc.tables[ti]
    rows=[[c.text.strip() for c in r.cells] for r in t.rows]
    print('===TABLE IDX',ti)
    for r in rows[:10]:
        print(r)
