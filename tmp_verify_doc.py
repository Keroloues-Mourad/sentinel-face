from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# verify table 22
t = doc.tables[22]
for row in t.rows:
    print([c.text.strip() for c in row.cells])
# verify no NaN/linkage nan remains in bad context
bad = []
for i,p in enumerate(doc.paragraphs):
    txt=p.text
    low=txt.lower()
    if 'nan' in low and ('linkage' in low or 'table xxiii' in low or 'auc values' in low):
        bad.append((i, txt[:250]))
print('BAD COUNT', len(bad))
for b in bad[:10]:
    print('BAD', b[0])
    print('  ', b[1])
