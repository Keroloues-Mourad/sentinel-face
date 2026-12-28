from docx import Document
import re
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# fix caption
for p in doc.paragraphs:
    if "NIST SP 800-22 pass rates for the four randomness sources" in p.text:
        # replace whole text cleanly (single run caption)
        new = "Table XIX. NIST SP 800-22 pass rates for the four randomness sources (40 sequences \u00D7 1,000,000 bits per source, \u03B1 = 0.01)."
        if p.runs:
            p.runs[0].text = new
            for r in p.runs[1:]: r.text=""
        else:
            p.text = new
        print("caption fixed")
    if "All fifteen tests of the suite were applied at a significance level" in p.text:
        txt = p.text
        txt = txt.replace("level of � = 0.01", "level of \u03B1 = 0.01")
        txt = txt.replace("level of ? = 0.01", "level of \u03B1 = 0.01")
        txt = re.sub(r"level of . = 0\.01", "level of \u03B1 = 0.01", txt)
        txt = txt.replace("within 1 - � - 3�(�(1 - �)/m)", "within 1 \u2212 \u03B1 \u2212 3\u221A(\u03B1(1 \u2212 \u03B1)/m)")
        txt = txt.replace("within 1 - ? - 3?(?(1 - ?)/m)", "within 1 \u2212 \u03B1 \u2212 3\u221A(\u03B1(1 \u2212 \u03B1)/m)")
        if txt != p.text:
            if p.runs:
                p.runs[0].text = txt
                for r in p.runs[1:]: r.text=""
            else:
                p.text = txt
            print("method fixed")
    if "smallest Bonferroni-adjusted uniformity p-value was 6.28" in p.text:
        txt = p.text
        txt = txt.replace("6.28 x 10?3", "6.28 \u00D7 10\u207B\u00B3")
        txt = txt.replace("10?4 decision", "10\u207B\u2074 decision")
        txt = txt.replace("6.28 \u00d7 10\u22123", "6.28 \u00D7 10\u207B\u00B3")
        if txt != p.text:
            if p.runs:
                p.runs[0].text = txt
                for r in p.runs[1:]: r.text=""
            else:
                p.text = txt
            print("result fixed")
# fix the " , " in para 79 (might be split across runs)
p = doc.paragraphs[79]
full = "".join(r.text for r in p.runs)
if " , " in full:
    # rebuild preserving first run's style by putting all in first run
    # but keep run structure by simple replacement
    for r in p.runs:
        if r.text.endswith(" " ) and "integer value" in r.text:
            r.text = r.text.rstrip()
        if r.text == ", the quotient":
            r.text = ", the quotient"
    # try simple join fix
    full2 = "".join(r.text for r in p.runs)
    if " , " in full2:
        # last resort: set whole paragraph text in first run
        # this loses per-run formatting but fixes content
        runs = p.runs
        new = full2.replace(" , ", ", ")
        runs[0].text = new
        for r in runs[1:]: r.text=""
        print("comma fixed")
else:
    print("comma ok")

doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("saved")
