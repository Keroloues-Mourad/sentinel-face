from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find salt mentions
for i,p in enumerate(doc.paragraphs):
    t=p.text
    low=t.lower()
    if ('salt' in low and ('16' in low or '32' in low or 'byte' in low)) or 'quotient filter' in low or 'scrypt' in low or 'hsm' in low or 'kms' in low or 'multi-modal' in low.lower() or 'multimodal' in low.lower():
        print('---',i)
        print(t[:350])
