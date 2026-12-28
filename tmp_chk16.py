from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
for i in [461,462,463]:
    t=doc.paragraphs[i].text
    print(i)
    print(t[:220])
    print("---")
    # show suspicious chars
    for ch in t:
        if ord(ch) > 127:
            pass
    bad=[(ch,hex(ord(ch))) for ch in t if ord(ch)>127 and ch not in 'α×−√⁻³⁴≤≥']
    print("non-ascii unusual:", bad[:10])
