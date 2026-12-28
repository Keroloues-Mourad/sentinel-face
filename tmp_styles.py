from docx import Document
from docx.shared import Emu
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print([s.name for s in doc.styles if s.type is not None][:60])
print("T16 style:", doc.tables[16].style.name if doc.tables[16].style else None)
print("T19 style:", doc.tables[19].style.name if doc.tables[19].style else None)
sec=doc.sections[0]
print("page", sec.page_width, sec.page_height, "margins", sec.left_margin, sec.right_margin)
print("usable in", (sec.page_width-sec.left_margin-sec.right_margin)/914400)
