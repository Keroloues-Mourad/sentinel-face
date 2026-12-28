from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# Table 2 caption split runs
p=doc.paragraphs[38]
for r in p.runs:
    if r.text=="2":
        r.text="II"; break
# Figure 4 caption (Normal style)
p=doc.paragraphs[133]
for r in p.runs:
    if "Figure 4." in r.text:
        r.text=r.text.replace("Figure 4.","Fig. 4."); break
doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("saved")
