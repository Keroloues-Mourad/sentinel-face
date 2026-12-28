from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find 32 byte / 16 byte mentions
for i,p in enumerate(doc.paragraphs):
    t=p.text
    low=t.lower()
    if ('32' in t and ('byte' in low or 'salt' in low)) or ('16' in t and ('byte' in low or 'salt' in low)):
        print('---',i)
        print(t[:400])
