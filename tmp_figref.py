from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for i,p in enumerate(doc.paragraphs):
    t=p.text
    if any(k in t for k in ["Fig. 4","Fig. 5","Fig. 3","Fig. 2","Fig. 1","Fig. 6","Fig. 7","Fig. 8","Fig. 9"]) or "Fig. 4" in t or "Figs." in t:
        print(f"[{i}] {t[:180]}")
