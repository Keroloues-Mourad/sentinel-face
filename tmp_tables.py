from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
print('tables', len(doc.tables))
for ti,t in enumerate(doc.tables):
    rows=[]
    for r in t.rows[:6]:
        rows.append([c.text.strip()[:40].replace('\n',' ') for c in r.cells[:6]])
    # detect casia
    txt = ' '.join(c.text for row in t.rows for c in row.cells).lower()
    has='casia' in txt
    if has:
        print('TABLE',ti,'HAS CASIA, rows=',len(t.rows))
        for ri,r in enumerate(t.rows[:10]):
            print('  ',ri, [c.text.strip()[:60].replace('\n',' ') for c in r.cells[:5]])
