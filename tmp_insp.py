from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
idxs=[5,6,23,26,295,302,303,338,340,342,410,411,413,416,423,434,436,438,443,735]
for i in idxs:
    p=doc.paragraphs[i]
    print(f"=== [{i}] ({p.style.name})")
    print(p.text)
print("="*80)
for ti,t in enumerate(doc.tables):
    hdr=[c.text.strip().replace("\n"," ")[:28] for c in t.rows[0].cells]
    print(f"T{ti}: rows={len(t.rows)} cols={len(t.columns)} | {hdr}")
