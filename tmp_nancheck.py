from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# check any remaining NaN anywhere
nans=[]
for i,p in enumerate(doc.paragraphs):
    if 'nan' in p.text.lower():
        nans.append((i,'para',p.text[:180]))
for ti,t in enumerate(doc.tables):
    for ri,row in enumerate(t.rows):
        for ci,c in enumerate(row.cells):
            if 'nan' in c.text.lower():
                nans.append((ti,'table',ri,ci,c.text[:120]))
print('NAN occurrences', len(nans))
for n in nans[:20]:
    print(n)
