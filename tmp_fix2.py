from docx import Document
from docx.oxml.ns import qn
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")

# T15 average values recomputed over the three datasets
vals = {
    1: ["0.99909","0.19767"],
    2: ["0.99909","0.21467"],
    3: ["0.99911","0.12600"],
}
t=doc.tables[15]
for ri,(a,e) in vals.items():
    row=t.rows[ri]
    row.cells[1].text=a
    row.cells[2].text=e

# caption for the average table (empty Table Caption paragraph before the discussion)
for p in doc.paragraphs:
    if p.style.name=="Table Caption" and p.text.strip()=="":
        nxt=p._element.getnext()
        if nxt is not None:
            # find paragraph after
            from docx.text.paragraph import Paragraph
            q=Paragraph(nxt,p._parent)
            if q.text.startswith("The Protected Own-Token scenario attained"):
                p.text="Average recognition performance across the three evaluated datasets (mean of the per-dataset values in Table XV)."
                break

# fix the remaining wrong table reference
for p in doc.paragraphs:
    if p.text.startswith("In Table XXIII, the AUC, EER, and FRR are compared"):
        p.text=p.text.replace("In Table XXIII,","In Table XXIV,")
        break

# remove stale 5th grid column of Table III
t2=doc.tables[2]
grid=t2._tbl.tblGrid
cols=grid.findall(qn('w:gridCol'))
if len(cols)==5:
    grid.remove(cols[-1])
print("grid cols now", len(t2._tbl.tblGrid.findall(qn('w:gridCol'))), "row cells", len(t2.rows[0].cells))

doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("saved")
