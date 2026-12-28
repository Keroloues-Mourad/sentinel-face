from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for i in [5,6,23,295,333,338,413,416,423,438,443,618,735]:
    p=doc.paragraphs[i]
    print(i, "runs", len(p.runs), "style", p.style.name, "|", [r.text[:20] for r in p.runs[:4]])
