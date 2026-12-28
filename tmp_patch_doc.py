from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Desktop\sent to maria.docx")

# Table 22
t = doc.tables[22]
# header
t.rows[0].cells[0].text = 'Dataset'
t.rows[0].cells[1].text = 'Linkage AUC (mated re-enrolment vs. non-mated)'
t.rows[0].cells[2].text = 'Evaluation status'
vals = {
    'LFW': ('Not reported', 'Not exported in the available run artifact; metric implemented (AUC, 0.5 = unlinkable).'),
    'Celebrity': ('Not reported', 'Not exported in the available run artifact; metric implemented (AUC, 0.5 = unlinkable).'),
    'PINs': ('Not reported', 'Not exported in the available run artifact; metric implemented (AUC, 0.5 = unlinkable).'),
}
for row in t.rows[1:]:
    name = row.cells[0].text.strip()
    if name in vals:
        row.cells[1].text = vals[name][0]
        row.cells[2].text = vals[name][1]

# Replace text occurrences in paragraphs
repls = [
    ("The proposed framework introduces a method for carrying out a procedure for template linkage verification. However, all the obtained AUC values for all three datasets were NaN.",
     "The proposed framework includes a linkage-evaluation procedure in which the same subject is re-enrolled with a new salt and template version (mated) and compared against different-subject protected templates (non-mated). Linkability is quantified by the ROC-AUC of this score separation, where AUC = 0.5 indicates unlinkability (a linkage attack no better than random). For the available LFW, Celebrity, and PINs run artifacts, per-dataset linkage-AUC values were not exported; therefore, Table XXIII reports them as not reported rather than fabricated numerical results. In the synthetic demonstration shown in Fig. 36, the linkage-attack AUC was 0.478, which is close to random."),
    ("The above-mentioned results are not sufficient to prove that the described system has a property of unlinkability. Although different types of salts and transformation matrices enable the system to provide the functionality of renderability, the system cannot be considered unlinkable due to that. ",
     "Because the per-dataset linkage-AUC values were not exported for the reported real-image experiments, the available artifacts are insufficient to claim measured unlinkability on LFW, Celebrity, and PINs. The use of distinct salts and versioned transformation matrices provides the mechanism required for revocability and re-enrolment; however, unlinkability must be supported by exported linkage metrics (mated/non-mated AUC, score distributions, and a cross-matching attack) for each evaluated dataset. "),
    ("Thus, a more rigorous evaluation of the system's unlinkability by the means of proper traceability metrics, and a specially constructed crossmatch attack is required.",
     "Therefore, the paper reports the linkage protocol and treats the missing per-dataset AUC exports as unavailable results; a completed evaluation should include the exported linkage AUC, score distributions, and a formal cross-match attack for each dataset."),
    ("Notice: FAR and FRR are calculated at selected thresholds, whereas EER is based on the threshold where it crosses zero. Csv linkage AUC values are NaN despite the figures in notebook for unlinkability.",
     "Note: FAR and FRR are reported at the selected operating threshold, whereas EER is reported at the threshold where FAR and FRR are equal. Linkage AUC values were not exported in the available CSV/run artifacts; the linkage protocol is defined in Section V (AUC = 0.5 indicates unlinkability), and the synthetic demonstration in Fig. 36 reports a linkage-attack AUC of 0.478."),
    ("Csv linkage AUC values are NaN despite the figures in notebook for unlinkability.",
     "Linkage AUC values were not exported in the available CSV/run artifacts; the synthetic demonstration in Fig. 36 reports a linkage-attack AUC of 0.478 (near random)."),
    ("all the obtained AUC values for all three datasets were NaN","per-dataset linkage-AUC values were not exported in the available run artifacts"),
]

def replace_in_para(para, old, new):
    if old not in para.text:
        return False
    # handle runs: simple approach rebuild paragraph text in first run
    full = ''.join(run.text for run in para.runs)
    if old not in full:
        # maybe in text but split oddly; fallback
        if old in para.text:
            para.text = para.text.replace(old, new)
            return True
        return False
    new_full = full.replace(old, new)
    if not para.runs:
        para.text = new_full
        return True
    para.runs[0].text = new_full
    for run in para.runs[1:]:
        run.text = ''
    return True

changed = 0
for para in doc.paragraphs:
    for old,new in repls:
        if old in para.text or old in ''.join(run.text for run in para.runs):
            if replace_in_para(para, old, new):
                changed += 1

# also tables cells
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                for old,new in repls:
                    if old in para.text or old in ''.join(run.text for run in para.runs):
                        replace_in_para(para, old, new)

out = r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc.save(out)
print('changed', changed)
print('saved', out)
