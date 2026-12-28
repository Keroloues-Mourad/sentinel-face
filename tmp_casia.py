from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
for i,p in enumerate(doc.paragraphs):
    t=p.text
    if 'CASIA' in t or 'casia' in t.lower():
        style = p.style.name if p.style else ''
        print(f'[{i}] ({style}) {t[:220]}')
