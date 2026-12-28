from docx import Document
doc=Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")

def replace_in_para(p, old, new):
    # try runs first
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    # fallback: rebuild single run
    if old in p.text:
        full = p.text.replace(old, new)
        # preserve first run style
        if p.runs:
            p.runs[0].text = full
            for r in p.runs[1:]:
                r.text = ""
        else:
            p.text = full
        return True
    return False

fixes = 0
for p in doc.paragraphs:
    t = p.text
    if "NIST SP 800-22 pass rates for the four randomness sources" in t:
        # fix caption
        fixes += replace_in_para(p, "40 sequences x 1,000,000 bits per source, \uFFFD = 0.01", "40 sequences \u00D7 1,000,000 bits per source, \u03B1 = 0.01")
        fixes += replace_in_para(p, "40 sequences x 1,000,000 bits per source, ? = 0.01", "40 sequences \u00D7 1,000,000 bits per source, \u03B1 = 0.01")
        fixes += replace_in_para(p, "40 sequences x 1,000,000 bits per source, � = 0.01", "40 sequences \u00D7 1,000,000 bits per source, \u03B1 = 0.01")
        # also handle the exact broken form by regex-ish manual
        if "40 sequences x 1,000,000" in p.text:
            fixes += replace_in_para(p, "40 sequences x 1,000,000 bits per source,", "40 sequences \u00D7 1,000,000 bits per source,")
        if "= 0.01" in p.text and "\u03B1" not in p.text:
            # replace the char before = 0.01
            for r in p.runs:
                if "= 0.01" in r.text and "\u03B1" not in r.text:
                    # find pattern like '� = 0.01' or '? = 0.01'
                    import re
                    r.text = re.sub(r". = 0\.01", "\u03B1 = 0.01", r.text)
                    fixes += 1
    if "smallest Bonferroni-adjusted uniformity p-value was 6.28" in t:
        fixes += replace_in_para(p, "6.28 x 10?3", "6.28 \u00D7 10\u207B\u00B3")
        fixes += replace_in_para(p, "10?4 decision", "10\u207B\u2074 decision")
        # generic cleanup
        for r in p.runs:
            if "10?3" in r.text:
                r.text = r.text.replace("10?3", "10\u207B\u00B3"); fixes+=1
            if "10?4" in r.text:
                r.text = r.text.replace("10?4", "10\u207B\u2074"); fixes+=1
            if "6.28 x 10" in r.text:
                r.text = r.text.replace("6.28 x 10", "6.28 \u00D7 10"); fixes+=1
    if "All fifteen tests of the suite were applied at a significance level" in t:
        for r in p.runs:
            if "= 0.01" in r.text and "\u03B1" not in r.text:
                import re
                r.text = re.sub(r". = 0\.01", "\u03B1 = 0.01", r.text)
                fixes += 1
            if "1 - \uFFFD - 3\uFFFD" in r.text:
                r.text = r.text.replace("1 - \uFFFD - 3\uFFFD", "1 \u2212 \u03B1 \u2212 3\u221A")
                fixes += 1
        # also handle common broken forms
        if "\u03B1" not in p.text and "= 0.01" in p.text:
            import re
            for r in p.runs:
                old=r.text
                r.text = re.sub(r"([^\s]) = 0\.01", "\u03B1 = 0.01", r.text)
                if r.text!=old: fixes+=1
        # fix the proportion formula garbling
        for r in p.runs:
            old=r.text
            r.text = r.text.replace("1 - � - 3�(�(1 - �)/m)", "1 \u2212 \u03B1 \u2212 3\u221A(\u03B1(1 \u2212 \u03B1)/m)")
            r.text = r.text.replace("1 - ? - 3?(?(1 - ?)/m)", "1 \u2212 \u03B1 \u2212 3\u221A(\u03B1(1 \u2212 \u03B1)/m)")
            if r.text!=old: fixes+=1

# para 79 space-before-comma (the run may be split oddly)
for p in doc.paragraphs:
    if "non-negative integer representation" in p.text and " , " in p.text:
        for r in p.runs:
            if " , " in r.text:
                r.text = r.text.replace(" , ", ", ")
                fixes += 1
        if " , " in p.text: # still there, maybe across runs - rebuild
            # careful rebuild
            full = "".join(r.text for r in p.runs)
            new = full.replace(" , ", ", ")
            if new != full and p.runs:
                # put into runs proportionally is hard; simplest: set first run, clear rest
                # but need to preserve formatting. Check if only 1 run
                if len(p.runs) == 1:
                    p.runs[0].text = new; fixes+=1
                else:
                    # try to locate split
                    pass

doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print("fixes", fixes)
