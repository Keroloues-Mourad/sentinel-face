from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for i in list(range(392,416))+list(range(425,441))+list(range(675,690))+list(range(725,740)):
    p=doc.paragraphs[i]
    print(f"[{i}] ({p.style.name}) {p.text!r}"[:320])
