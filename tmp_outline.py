from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("paragraphs", len(doc.paragraphs), "tables", len(doc.tables), "sections", len(doc.sections))
print("="*100)
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip().replace("\n"," ")
    if not t: continue
    s=p.style.name if p.style else ""
    if s.startswith("Heading") or "Caption" in s or s.startswith("Title"):
        print(f"[{i}] ({s}) {t[:150]}")
