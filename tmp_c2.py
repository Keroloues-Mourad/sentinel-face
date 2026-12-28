from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
for i in range(670, 740):
    p=doc.paragraphs[i]
    t=p.text.strip().replace('\n',' ')
    if t:
        st=p.style.name if p.style else ''
        print(f'[{i}] ({st}) {t[:260]}')
