import re
from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph

SRC = Path(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
doc = Document(str(SRC))


def del_para(p):
    el = p._element
    el.getparent().remove(el)


def rep_runs(p, old, new, count=1):
    n = 0
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, count)
            n += 1
            if n >= count:
                return True
    return False


# ---------------------------------------------------------------- 1. Fig. 7 caption repair
p = doc.paragraphs[526]
for r in p.runs:
    if "Fig. 7. Embedding geometry" in r.text:
        r.text = "Fig. 7. Embedding geometry under shared-key and per-user transformations."
        break

p532 = doc.paragraphs[532]
p533 = doc.paragraphs[533]
del_para(p532)
del_para(p533)

# ---------------------------------------------------------------- 2. cross-reference fixes
for p in doc.paragraphs:
    t = p.text
    if "As visualized in Fig. 4" in t:
        rep_runs(p, "Fig. 4", "Fig. 7")
# Figure 11/12 -> Fig. 39 (synthetic summary figure)
for p in doc.paragraphs:
    t = p.text
    if t.startswith("Figure 11 shows box plots"):
        rep_runs(p, "Figure 11", "Fig. 39")
    elif t.startswith("In the histogram in Figure 12"):
        rep_runs(p, "Figure 12", "Fig. 39")

# ---------------------------------------------------------------- 3. caption style for Figures 1-4
for p in doc.paragraphs:
    m = re.match(r"^Figure\s+([1-4])\.", p.text.strip())
    if m and p.style.name in ("Fig Caption", "Figure Caption"):
        for r in p.runs:
            if "Figure" in r.text:
                r.text = r.text.replace("Figure", "Fig.", 1)
                break

# ---------------------------------------------------------------- 4. Table I / Table II
for p in doc.paragraphs:
    t = p.text
    if t.strip().startswith("Table 1. List of abbreviations"):
        for r in p.runs:
            if "Table 1." in r.text:
                r.text = r.text.replace("Table 1.", "Table I.")
                break
    elif t.strip().startswith("Table 2. Comparison of Existing"):
        for r in p.runs:
            if "Table 2." in r.text:
                r.text = r.text.replace("Table 2.", "Table II.")
                break
    elif "provided in Table 1" in t:
        for r in p.runs:
            if r.text.strip() == "1":
                r.text = "I"
                break

# ---------------------------------------------------------------- 5. shift table numbers XVI..XXIV -> XVII..XXV
MAP = {
    "XVI": "XVII", "XVII": "XVIII", "XVIII": "XIX", "XIX": "XX",
    "XX": "XXI", "XXI": "XXII", "XXII": "XXIII", "XXIII": "XXIV", "XXIV": "XXV",
}
pat = re.compile(r"\b(TABLE|Table)\s+(XXV|XXIV|XXIII|XXII|XXI|XX|XIX|XVIII|XVII|XVI|XV)\b")


def repl(m):
    num = m.group(2)
    return f"{m.group(1)} {MAP.get(num, num)}"


for p in doc.paragraphs:
    if "Table" in p.text or "TABLE" in p.text:
        t = p.text
        new = pat.sub(repl, t)
        if new != t:
            # rewrite run-by-run keeping formatting when possible
            done = False
            for r in p.runs:
                if pat.search(r.text):
                    r.text = pat.sub(repl, r.text)
                    done = True
            if not done:
                # single-run fallback
                if p.runs:
                    p.runs[0].text = new
                else:
                    p.text = new

# ---------------------------------------------------------------- 6. number the average table and fix cross-context reference
for p in doc.paragraphs:
    if p.text.strip().startswith("Average recognition performance across the three evaluated datasets"):
        p.runs[0].text = p.runs[0].text.replace(
            "Average recognition performance",
            "Table XVI. Average recognition performance", 1)
        break

for p in doc.paragraphs:
    if p.text.strip().startswith("In Table XXV, the AUC, EER, and FRR are compared over the three evaluation contexts"):
        rep_runs(p, "Table XXV", "Table XV")
        break

# ---------------------------------------------------------------- 7. paper organization: mention NIST and further analyses
for p in doc.paragraphs:
    if p.text.strip().startswith("In Section IV, all the details of the experiment are given"):
        add = (" Section V also reports the ablation study, the evaluation of the pseudorandom number "
               "generator, the statistical randomness validation of the cryptographic sources with the "
               "NIST SP 800-22 battery, and the security analyses covering face reconstruction, template "
               "revocation, and unlinkability.")
        p.runs[-1].text = p.runs[-1].text.rstrip() + add
        break

# ---------------------------------------------------------------- 8. NIST caption: multiplication sign + explicit table reference
for p in doc.paragraphs:
    if p.text.strip().startswith("Table XIX. NIST SP 800-22 pass rates"):
        rep_runs(p, "40 sequences x 1,000,000", "40 sequences × 1,000,000")
        break

for p in doc.paragraphs:
    if p.text.strip().startswith("All four sources passed all fifteen tests"):
        add = "Table XIX reports the per-test pass rates for the four sources. "
        p.runs[0].text = add + p.runs[0].text
        break

doc.save(str(SRC))
print("saved")
print("paras", len(doc.paragraphs), "tables", len(doc.tables))
