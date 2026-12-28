from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for i in range(718, 772):
    p=doc.paragraphs[i]
    t=p.text.strip().replace('\n',' ')
    if t:
        print(f'[{i}] ({p.style.name}) {t[:220]}')
