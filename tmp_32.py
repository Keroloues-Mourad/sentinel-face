from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find 32-byte mention specifically
for i,p in enumerate(doc.paragraphs):
    t=p.text
    if '32' in t and ('salt' in t.lower() or 'byte' in t.lower() or 'bits' in t.lower()):
        print('---',i)
        print(t[:500])
# also in tables
for ti,tab in enumerate(doc.tables):
    for ri,row in enumerate(tab.rows):
        for ci,c in enumerate(row.cells):
            txt=c.text.strip()
            if '32' in txt and ('salt' in txt.lower() or 'byte' in txt.lower()):
                print('TABLE',ti,ri,ci,txt[:200])
