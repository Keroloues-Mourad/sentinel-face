from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# show table 3 (index 3?) find by header
for ti,t in enumerate(doc.tables):
    rows=[[c.text.strip()[:35] for c in row.cells[:5]] for row in t.rows]
    flat=' '.join(' '.join(r) for r in rows).lower()
    if 'total' in flat and ('lfw' in flat and 'pins' in flat):
        print('TABLE',ti)
        for r in rows: print(r)
