from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find paragraph indices for CASIA dataset detail block (397-411) and CASIA simulation block (681-718)
# Also find table objects that contain CASIA to edit/remove rows.
body = doc.element.body
paras = body.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p')
print('para elements', len(paras))
# map paragraph objects to elements
p_to_el = {p._element: p for p in doc.paragraphs}
print('doc.paragraphs', len(doc.paragraphs))
