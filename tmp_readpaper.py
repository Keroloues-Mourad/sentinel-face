from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx")
for i,p in enumerate(doc.paragraphs):
    style = p.style.name if p.style else ''
    t = p.text.strip()
    if not t: 
        continue
    if 'Heading' in style or style.startswith('Title') or t.lower().startswith(('abstract','i.','ii.','iii.','iv.','v.','vi.','vii.','viii.','ix.','x.')):
        print(f'[{i}] ({style}) {t[:180]}')
