from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# verify no CASIA remains
hits=[]
for i,p in enumerate(doc.paragraphs):
    t=p.text
    if 'casia' in t.lower():
        hits.append((i,p.style.name,t[:180]))
for ti,t in enumerate(doc.tables):
    txt=' '.join(c.text for row in t.rows for c in row.cells)
    if 'casia' in txt.lower():
        hits.append(('table',ti,txt[:120]))
print('CASIA hits:', len(hits))
for h in hits[:30]:
    print(h)
