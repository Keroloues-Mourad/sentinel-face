from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find tables containing EER and their captions (previous paragraph)
paras = doc.paragraphs
# build mapping by scanning table texts
for ti,t in enumerate(doc.tables):
    rows=[[c.text.strip() for c in r.cells] for r in t.rows]
    flat=' | '.join(' '.join(r) for r in rows[:3]).lower()
    if 'eer' in flat or 'table xv' in flat or 'table xvii' in flat or 'table 15' in flat or 'table 17' in flat:
        print('===TABLE',ti)
        for r in rows[:6]:
            print(r)
