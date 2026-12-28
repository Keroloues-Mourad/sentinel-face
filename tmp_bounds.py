from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# show around 390-415
for i in range(388, 416):
    p=doc.paragraphs[i]
    t=p.text.strip().replace('\n',' ')
    if t:
        print(f'[{i}] ({p.style.name}) {t[:240]}')
print("===")
for i in range(670, 722):
    p=doc.paragraphs[i]
    t=p.text.strip().replace('\n',' ')
    if t:
        print(f'[{i}] ({p.style.name}) {t[:220]}')
