from docx import Document
# check latest desktop fixed file
path = r"C:\Users\NOUR SOFT\Desktop\Sentinel_Face_IEEE_Access_ONE ROW_work_fixed.docx"
doc = Document(path)
# find NaN / linkage issues
nans=[]
for i,p in enumerate(doc.paragraphs):
    t=p.text
    low=t.lower()
    if 'nan' in low:
        nans.append((i, t[max(0,low.find("nan")-40): low.find("nan")+60]))
print('NAN count', len(nans))
for n in nans[:20]:
    print(n)

# table 22
for ti,t in enumerate(doc.tables):
    flat=' '.join(c.text for r in t.rows for c in r.cells).lower()
    if 'linkage' in flat and ('auc' in flat or 'dataset' in flat):
        rows=[[c.text.strip() for c in r.cells] for r in t.rows]
        print('LINKAGE TABLE',ti)
        for r in rows[:6]:
            print(r)
