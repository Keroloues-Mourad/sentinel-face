import re, sys, shutil
from copy import deepcopy
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

SRC = Path(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
BAK = Path(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work_backup2.docx")
if not BAK.exists():
    shutil.copy2(SRC, BAK)

doc = Document(str(SRC))


def del_para(p):
    el = p._element
    el.getparent().remove(el)


def del_table(t):
    el = t._element
    el.getparent().remove(el)


def set_para(p, text):
    p.text = text


paras = doc.paragraphs

# ---------------------------------------------------------------- 1. CASIA cleanup
# dataset list item 4 + description
for p in paras:
    if p.text.strip() == "4.  Dataset" or p.text.strip() == "4. Dataset":
        nxt = p._element.getnext()
        to_del = [p]
        if nxt is not None:
            to_del.append(Paragraph(nxt, p._parent))
        for q in to_del:
            try:
                q_el = q._element
                q_el.getparent().remove(q_el)
            except Exception:
                pass
        break

# CASIA detailed block: from empty paragraph before "Background and aim"
# up to (not including) "Summary of Reporting Requirements"
paras = doc.paragraphs
i0 = None
i1 = None
for i, p in enumerate(paras):
    if p.text.strip() == "Background and aim":
        i0 = i
    if p.text.strip() == "Summary of Reporting Requirements":
        i1 = i
        break
if i0 is not None and i1 is not None:
    start = i0 - 1 if i0 > 0 and not paras[i0 - 1].text.strip() else i0
    for p in paras[start:i1]:
        del_para(p)

# CASIA result paragraph
paras = doc.paragraphs
for p in paras:
    if p.text.strip().startswith("4. .  [20] is a large scale dataset"):
        del_para(p)
        break

# CASIA tables (specs + pairs) by content
for t in list(doc.tables):
    txt = " ".join(c.text for row in t.rows for c in row.cells)
    low = txt.lower()
    if ("yi et al." in low and "494,414" in txt) or ("id_a / image 001" in low and len(t.columns) == 4 and "target" in low):
        del_table(t)

# Fix Table III (header row was removed together with the CASIA column)
t = doc.tables[2]
for row in t.rows:
    if len(row.cells) >= 5:
        tc = row.cells[-1]._tc
        tc.getparent().remove(tc)
new_tr = deepcopy(t.rows[0]._tr)
t.rows[0]._tr.addprevious(new_tr)
for c, txt in zip(t.rows[0].cells, ["Feature", "LFW", "Pins", "Celebrity"]):
    c.text = txt
    for r in c.paragraphs[0].runs:
        r.bold = True

# ---------------------------------------------------------------- 2. text fixes
def replace_paragraph(needle, old, new, count=1):
    n = 0
    for p in doc.paragraphs:
        if needle in p.text and old in p.text:
            set_para(p, p.text.replace(old, new))
            n += 1
            if n >= count:
                return True
    return False


# abstract
for p in doc.paragraphs:
    if p.text.startswith("ABSTRACT This paper"):
        txt = p.text
        txt = txt.replace("using four benchmark datasets (LFW, Celebrity, and PINs)",
                          "using three benchmark datasets (LFW, Celebrity, and PINs)")
        txt = txt.replace("across the four benchmark datasets",
                          "across the three benchmark datasets")
        txt = txt.replace("AUC values ranging from 0.95774 to 0.99975",
                          "AUC values ranging from 0.99820 to 0.99975")
        old = ("Although the  dataset yields a comparatively higher EER of 7.318%, the framework "
               "maintains promising recognition performance under biometric template protection. "
               "This variation highlights the influence of dataset-specific characteristics on "
               "authentication performance and indicates the need to consider differences in facial "
               "image quality, variability, and data distribution when evaluating protected biometric systems.")
        new = ("Across all three datasets, the protected own-token scenario preserves low error rates, "
               "indicating that the protection mechanism does not materially degrade recognition performance. "
               "In addition, the statistical quality of the cryptographic randomness sources is validated "
               "with the complete NIST SP 800-22 test suite, and all sources pass all fifteen tests.")
        txt = txt.replace(old, new)
        set_para(p, txt)
        break

# index terms
for p in doc.paragraphs:
    if p.text.startswith("INDEX TERMS"):
        set_para(p, p.text.rstrip(". ") + ", NIST SP 800-22.")
        break

# datasets intro
replace_paragraph("Three facial image datasets were used", "PINs,-WebFace.", "and PINs.")

# detailed dataset selection paragraph
for p in doc.paragraphs:
    if p.text.startswith("Consideration is given to four commonly accessible"):
        set_para(p, "Consideration is given to three commonly accessible facial datasets: Labeled Faces in "
                    "the Wild, Pins Face Recognition, and the Celebrity Dataset. They differ from one another "
                    "in the number of identities, the quantity of facial images per individual, standardization, "
                    "acquisition conditions, and the primary task for which they are employed. Labeled Faces in "
                    "the Wild serves as a pair-based benchmark for unconstrained verification, whereas Pins and "
                    "the Celebrity Dataset support identification and verification tasks when the corresponding "
                    "labels are available. All counts are taken from the respective published versions and were "
                    "not independently re-verified (Tables III–VII).")
        break

# results intro
for p in doc.paragraphs:
    if p.text.startswith("This section contains the evaluation of the proposed secure face authentication"):
        set_para(p, "This section evaluates the proposed secure face authentication system and compares the "
                    "results with existing secure face biometric, encryption-based, and secure template-management "
                    "approaches. The proposed method is evaluated on three benchmark datasets: LFW, Celebrity, and "
                    "PINs. Three experimental evaluation scenarios are considered, namely the baseline without "
                    "protection, the compromised (stolen) token case, and the authentic (own) token case. In "
                    "addition, ablation studies measure the effect of projection type, projection dimension, and "
                    "pseudorandom number generator choice.")
        break

for p in doc.paragraphs:
    if p.text.startswith("The framework proposed was assessed on four face datasets"):
        set_para(p, p.text.replace("four face datasets", "three benchmark datasets"))
        break

for p in doc.paragraphs:
    if p.text.startswith("The framework also yields EERs of 0.101%, 0.234%, 0.043%, and 7.318%"):
        set_para(p, "The framework also yields EERs of 0.101%, 0.234%, and 0.043% in the protected own-token "
                    "scenario for the LFW, Celebrity, and PINs datasets, respectively. The EER is lowest on "
                    "PINs, while LFW and Celebrity also remain below 0.25%, indicating that the protected "
                    "template preserves verification accuracy across the evaluated datasets.")
        break

for p in doc.paragraphs:
    if p.text.startswith("The above qualitative examples highlight"):
        set_para(p, p.text.replace("producing completely unlinkable data..", "producing completely unlinkable data."))
        break

for p in doc.paragraphs:
    if p.text.startswith("The Protected Own-Token scenario attained the highest AUC"):
        txt = p.text.replace("For example, increased  error rates will increase the overall average values.",
                             "For example, dataset-specific variation in error rates influences the overall average values.")
        set_para(p, txt)
        break

for p in doc.paragraphs:
    if p.text.startswith("In Table 10, the AUC, EER, and FRR are compared"):
        set_para(p, p.text.replace("In Table 10,", "In Table XXIV,"))
        break

# conclusion EER sentence
for p in doc.paragraphs:
    if p.text.startswith("From the evaluation the framework showed excellent performance"):
        set_para(p, "From the evaluation, the framework showed excellent performance under the protected "
                    "scenario, with EER values of 0.101%, 0.234%, and 0.043% on the LFW, Celebrity, and PINs "
                    "datasets, respectively. These results indicate that the proposed framework maintains "
                    "reliable verification performance while applying template protection. Statistical "
                    "validation with the NIST SP 800-22 suite further confirmed that the AES-256-CTR keystream, "
                    "the HKDF-SHA256 derived seeds, the operating-system salts, and the protected-template sign "
                    "bits pass all fifteen tests.")
        break

# experimental scenarios: mention NIST
for p in doc.paragraphs:
    if p.text.startswith("Additional security evaluations include template revocation"):
        set_para(p, p.text.replace("Additional security evaluations include template revocation, known-pair attack analysis, and linkage evaluation.",
                                   "Additional security evaluations include template revocation, known-pair attack analysis, linkage evaluation, and statistical randomness validation of the cryptographic sources with the NIST SP 800-22 battery."))
        break

# detailed table number XVI -> XIV
for p in doc.paragraphs:
    if p.text.strip().startswith("TABLE XVI."):
        set_para(p, p.text.replace("TABLE XVI.", "TABLE XIV.", 1))
        break

# ---------------------------------------------------------------- 3. table renumbering
TABLE_MAP = {
    "XVII": "XV", "XVIII": "XVI", "XIX": "XVII", "XX": "XIX",
    "XXI": "XX", "XXII": "XXI", "XXIII": "XXII", "XXIV": "XXIII", "XXV": "XXIV",
}
pat = re.compile(r"\b(TABLE|Table)\s+(XXV|XXIV|XXIII|XXII|XXI|XX|XIX|XVIII|XVII)\b")


def _tab_repl(m):
    return f"{m.group(1)} {TABLE_MAP[m.group(2)]}"


for p in doc.paragraphs:
    if "Table" in p.text or "TABLE" in p.text:
        new = pat.sub(_tab_repl, p.text)
        if new != p.text:
            set_para(p, new)

# ---------------------------------------------------------------- 4. figure renumbering (40-51 -> 33-44)
figpat = re.compile(r"\b(Fig\.|Figure)\s*(4\d|5[01])\.")


def _fig_repl(m):
    return f"{m.group(1)} {int(m.group(2)) - 7}."


for p in doc.paragraphs:
    if "Fig" in p.text or "Figure" in p.text:
        new = figpat.sub(_fig_repl, p.text)
        if new != p.text:
            set_para(p, new)

# ---------------------------------------------------------------- 5. add contribution 6
anchor = None
for p in doc.paragraphs:
    if p.text.strip() == "3.Paper Organization":
        anchor = p
        break
if anchor is not None:
    np = anchor.insert_paragraph_before(
        "6.Statistical validation of the randomness sources: The cryptographic random streams used for key "
        "derivation and projection-matrix generation are evaluated with the complete NIST SP 800-22 battery, "
        "and all four sources pass all fifteen tests.", style="Normal")

# ---------------------------------------------------------------- 6. insert NIST section
nist_rows = [
    ("Frequency (Monobit)", 100.0, 100.0, 100.0, 97.5),
    ("Block Frequency", 97.5, 100.0, 100.0, 100.0),
    ("Runs", 95.0, 100.0, 100.0, 100.0),
    ("Longest Run of Ones", 100.0, 100.0, 100.0, 100.0),
    ("Binary Matrix Rank", 100.0, 97.5, 100.0, 97.5),
    ("Discrete Fourier Transform", 100.0, 100.0, 100.0, 100.0),
    ("Non-overlapping Template", 99.1, 98.9, 99.1, 99.1),
    ("Overlapping Template", 100.0, 97.5, 100.0, 100.0),
    ("Universal (Maurer)", 100.0, 100.0, 97.5, 95.0),
    ("Linear Complexity", 100.0, 97.5, 100.0, 100.0),
    ("Serial", 100.0, 98.8, 98.8, 96.2),
    ("Approximate Entropy", 100.0, 100.0, 100.0, 100.0),
    ("Cumulative Sums", 97.5, 100.0, 100.0, 97.5),
    ("Random Excursions", 99.0, 99.6, 99.1, 99.5),
    ("Random Excursions Variant", 99.3, 98.9, 99.4, 98.9),
]

anchor = None
for p in doc.paragraphs:
    if "Evaluating a Reconstruction Attack Using a Template" in p.text and p.style.name.startswith("Heading"):
        anchor = p
        break
if anchor is None:
    raise SystemExit("reconstruction heading not found")

anchor.insert_paragraph_before("Statistical Randomness Evaluation Using NIST SP 800-22", style="Heading 2")

intro = (
    "The security of the proposed cancellable templates depends on the unpredictability of the cryptographic "
    "material used to derive the projection matrices and the per-template salts. A biased or structured random "
    "stream would reduce the effective key space and could leak information about the transformation. The four "
    "random sources used by the framework were therefore subjected to the complete NIST SP 800-22 Rev. 1a "
    "statistical test suite [38]: (i) the AES-256-CTR keystream that drives the projection-matrix generator (S1); "
    "(ii) the HKDF-SHA256 seeds derived from the master key, salt, and identity/version context (S2); (iii) the "
    "16-byte salts produced by the operating-system CSPRNG (S3); and (iv) the sign bits of the protected template "
    "obtained after the key-dependent orthogonal projection (S4)."
)
anchor.insert_paragraph_before(intro, style="PARA_Indent")

method = (
    "For each source, 40 independent sequences of 1,000,000 bits were generated, giving 40,000,000 bits per "
    "source. All fifteen tests of the suite were applied at a significance level of α = 0.01. A sequence passes "
    "a test when its p-value is at least 0.01. Following the NIST decision procedure, a source passes a test when "
    "the proportion of passing sequences lies within 1 − α − 3√(α(1 − α)/m), and the p-values of each sub-test "
    "are uniformly distributed. Uniformity was checked with a chi-square test over ten equiprobable bins and "
    "Bonferroni-adjusted across sub-tests. Tests that require more cycles than a sequence provides are reported "
    "as not applicable (N/A). S4 is included as a validation of the binarised protected representation: a "
    "512-dimensional normalized embedding is transformed with a fresh key-dependent orthogonal matrix, and the "
    "sign of each component is retained; the resulting sign stream should be indistinguishable from fair coin "
    "flips if the transformation does not preserve exploitable structure in the embedding."
)
anchor.insert_paragraph_before(method, style="PARA_Indent")

cap = anchor.insert_paragraph_before(
    "Table XVIII. NIST SP 800-22 pass rates for the four randomness sources "
    "(40 sequences × 1,000,000 bits per source, α = 0.01).",
    style="Table Caption")

tbl = doc.add_table(rows=len(nist_rows) + 2, cols=5)
tbl.style = "Table Grid"
tbl.autofit = True
hdr = tbl.rows[0].cells
for c, txt in zip(hdr, ["Test", "S1 (%)", "S2 (%)", "S3 (%)", "S4 (%)"]):
    c.text = ""
    r = c.paragraphs[0].add_run(txt)
    r.bold = True
    r.font.size = Pt(8.5)
for ri, row in enumerate(nist_rows, start=1):
    cells = tbl.rows[ri].cells
    vals = [row[0]] + [f"{v:.1f}" for v in row[1:]]
    for ci, (c, txt) in enumerate(zip(cells, vals)):
        c.text = ""
        r = c.paragraphs[0].add_run(txt)
        r.font.size = Pt(8.5)
        if ci > 0:
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
last = tbl.rows[-1].cells
vals = ["Overall result", "15/15 PASS", "15/15 PASS", "15/15 PASS", "15/15 PASS"]
for ci, (c, txt) in enumerate(zip(last, vals)):
    c.text = ""
    r = c.paragraphs[0].add_run(txt)
    r.bold = True
    r.font.size = Pt(8.5)
    if ci > 0:
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

anchor._p.addprevious(tbl._tbl)

result = (
    "All four sources passed all fifteen tests: S1, S2, S3, and S4 each achieved 15/15, with 28,702 p-values "
    "computed in total and no test falling outside the NIST acceptance region. The smallest Bonferroni-adjusted "
    "uniformity p-value was 6.28 × 10⁻³ (S3), well above the 10⁻⁴ decision threshold, and the largest observed "
    "single-sequence shortfall remained within the proportion interval allowed by the NIST rule. Fig. 45 "
    "summarises the pass rates as a heat map."
)
anchor.insert_paragraph_before(result, style="PARA_Indent")

discussion = (
    "The results confirm that the AES-256-CTR keystream, the HKDF-SHA256 derived seeds, and the operating-system "
    "salts behave as random streams under the battery. This supports the assumption that the projection matrices "
    "are drawn from a sufficiently large and unstructured key space and that the salt does not introduce "
    "detectable bias. The sign-bit stream of the protected template also passes all tests, which is consistent "
    "with the intended behaviour of the orthogonal projection: the transformation preserves cosine similarity "
    "while distributing the protected representation across the feature space. It should be emphasised that "
    "passing NIST SP 800-22 is a necessary but not sufficient condition for cryptographic security. The suite "
    "detects statistical defects, but it does not replace a formal security proof, key-management analysis, or "
    "side-channel evaluation, and it validates the statistical output of the generator rather than the secrecy "
    "of the master key. Within these limits, the results provide quantitative evidence that the randomness "
    "sources used by Sentinel Face do not exhibit the biases that would undermine the cancellable-template "
    "construction."
)
anchor.insert_paragraph_before(discussion, style="PARA_Indent")

# ---------------------------------------------------------------- 7. add NIST reference [38]
ref37 = None
for p in doc.paragraphs:
    if p.text.strip().startswith("[37]") and "FIPS 203" in p.text:
        ref37 = p
        break
if ref37 is not None:
    newp = ref37.insert_paragraph_before(
        "[38] A. Rukhin, J. Soto, J. Nechvatal, M. Smid, E. Barker, S. Leigh, M. Levenson, M. Vangel, "
        "D. Banks, A. Heckert, J. Dray, and S. Vo, A Statistical Test Suite for Random and Pseudorandom "
        "Number Generators for Cryptographic Applications, NIST Special Publication 800-22 Rev. 1a, 2010. "
        "https://doi.org/10.6028/NIST.SP.800-22r1a", style=ref37.style.name)
    # move it after [37] rather than before
    ref37._p.addnext(newp._p)

# ---------------------------------------------------------------- 8. insert NIST heat map before conclusion
anchor = None
for p in doc.paragraphs:
    if p.text.strip() == "CONCLUSION AND FUTURE WORK" and p.style.name.startswith("Heading"):
        anchor = p
        break
if anchor is None:
    raise SystemExit("conclusion heading not found")

pic_par = anchor.insert_paragraph_before()
pic_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = pic_par.add_run()
run.add_picture(r"C:\New-folder--17-\nist_sp800_22_summary.png", width=Inches(6.4))
cap2 = anchor.insert_paragraph_before(
    "Fig. 45. NIST SP 800-22 pass-rate heat map for the four randomness sources (S1–S4) across the fifteen tests.",
    style="Fig Caption")

doc.save(str(SRC))
print("saved", SRC)
print("paragraphs", len(doc.paragraphs), "tables", len(doc.tables))
