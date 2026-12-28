from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
# pull headings and their paragraph indices in order
items = []
for i,p in enumerate(doc.paragraphs):
    s = p.style.name if p.style else ''
    t = p.text.strip()
    if not t: continue
    if 'Heading' in s or s=='Table Caption':
        items.append((i,s,t[:160]))
for it in items[:160]:
    print(it)
