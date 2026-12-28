from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.style import WD_STYLE_TYPE
import copy

doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")

def set_text(p, text):
    # preserve first run style roughly
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r.text = ''

def delete_paragraph(p):
    el = p._element
    el.getparent().remove(el)

def delete_table(t):
    el = t._element
    el.getparent().remove(el)

# --- text replacements (simple) ---
repls = [
    ("LFW, Celebrity, PINs and CASIA-WebFace facial datasets", "LFW, Celebrity, and PINs facial datasets"),
    ("LFW, Celebrity, PINs, and CASIA-WebFace", "LFW, Celebrity, and PINs"),
    ("LFW, Celebrity, PINs, and CASIA", "LFW, Celebrity, and PINs"),
    ("LFW, Celebrity, PINs and CASIA-WebFace", "LFW, Celebrity, and PINs"),
    ("four facial image datasets", "three facial image datasets"),
    ("Four facial image datasets", "Three facial image datasets"),
    ("the four datasets", "the three datasets"),
    ("The four datasets", "The three datasets"),
    ("four datasets", "three datasets"),
    ("Four datasets", "Three datasets"),
    ("four analysed datasets", "three analysed datasets"),
    ("four image inventories together contain 543,365 images", "three image inventories together contain 48,951 images"),
    ("543,365 images", "48,951 images"),
    ("543,365 records", "48,951 records"),
    ("17,426", "6,851"),
    ("EERs of 0.101%, 0.234%, 0.043%, and 7.318% in a protected own-token scenario with regards to the LFW, Celebrity, PINs, and CASIA datasets respectively. The EER is lowest in the case of the PINs dataset, while it is comparatively higher in the case of CASIA. Thus, the system performs very well on several datasets. However, the effects of the template protection are different on different datasets.",
     "EERs of 0.101%, 0.234%, and 0.043% in a protected own-token scenario with regards to the LFW, Celebrity, and PINs datasets, respectively. The lowest EER is observed on PINs, while LFW and Celebrity also remain below 0.25%, indicating that the protected template preserves verification accuracy across the evaluated datasets."),
    ("EER equal to 0.101%, 0.234%, 0.043%, 7.318% on the LFW, Celebrity, PINs, and CASIA datasets respectively. These results show that the proposed system can preserve verification accuracy across multiple datasets, although the CASIA results indicate that performance may degrade on larger and more challenging datasets.",
     "EERs equal to 0.101%, 0.234%, and 0.043% on the LFW, Celebrity, and PINs datasets, respectively. These results show that the proposed system can preserve verification accuracy across the evaluated datasets."),
    ("0.101%, 0.234%, 0.043%, and 7.318% in a protected own-token scenario with regards to the LFW, Celebrity, PINs, and CASIA datasets respectively.",
     "0.101%, 0.234%, and 0.043% in a protected own-token scenario with regards to the LFW, Celebrity, and PINs datasets, respectively."),
    ("The average results can be used for descriptive representation. Table VIII. Average Recognition Performance across the Four Datasets",
     "The average results can be used for descriptive representation across the three evaluated datasets."),
    ("However, the average values are to be approached with care because the four datasets have various characteristics of recognition in terms of performance metrics. For example, increased CASIA error rate raises the overall average EER, despite extremely low EER in the LFW, Celebrity, and PINs.",
     "The averages should still be interpreted in light of dataset characteristics, but the three evaluated datasets show consistently low EER values under the protected own-token scenario."),
    ("for a small celebrity population with increased image samples per identity (Pins); standardized celebrity image size with identities (Celebrity Dataset); and the creation of large-scale representations with the CASIA-WebFace data set.",
     "for a small celebrity population with increased image samples per identity (Pins); and standardized celebrity image size with identities (Celebrity Dataset)."),
    ("In another cross-dataset approach, one can utilize the entire CASIA-WebFace set as the training collection and employ LFW pairs to perform an external verification task provided that identity overlaps have been dealt with beforehand.",
     "A cross-dataset protocol can also be considered in future work by training on one dataset and evaluating on another, provided that identity overlaps are removed."),
]

for p in doc.paragraphs:
    txt = p.text
    if not txt:
        continue
    new = txt
    for a,b in repls:
        if a in new:
            new = new.replace(a,b)
    # generic CASIA removals for remaining stray mentions
    if 'CASIA' in new or 'Casia' in new:
        # handle specific known leftovers
        new = new.replace(' and CASIA', '').replace(', and CASIA', '').replace(', CASIA', '').replace('CASIA, ', '')
        new = new.replace(' and CASIA-WebFace', '').replace(', CASIA-WebFace', '').replace('CASIA-WebFace, ', '')
        new = new.replace('CASIA-WebFace', '').replace('CASIA', '')
    if new != txt:
        # preserve style by replacing run texts
        if p.runs:
            p.runs[0].text = new
            for r in p.runs[1:]:
                r.text = ''
        else:
            p.text = new

# remove CASIA dataset detail block paragraphs (397-411) and the item 4 in datasets list (302-304)
# We do it by matching content
to_delete = []
for p in doc.paragraphs:
    t = p.text.strip()
    if t in ("4. CASIA-WebFace Dataset", "CASIA-WebFace", "Background and aim") :
        # be selective: "Background and aim" appears multiple times; only delete the one near CASIA
        pass

# delete by index ranges based on current text markers
# find index of paragraph whose text is exactly '4. CASIA-WebFace Dataset'
paras = doc.paragraphs
idx_302 = None
idx_397 = None
idx_412 = None
idx_681 = None
idx_719 = None
for i,p in enumerate(paras):
    t=p.text.strip()
    if t == '4. CASIA-WebFace Dataset':
        idx_302 = i
    if t == 'CASIA-WebFace' and idx_397 is None:
        # confirm next is Background and aim
        if i+1 < len(paras) and paras[i+1].text.strip() == 'Background and aim':
            idx_397 = i
    if t == 'RESULTS AND COMPARISON TO OTHER APPROACHES':
        idx_412 = i
    if t.lower() == 'casia simulation result' or t == 'Casia simulation result':
        idx_681 = i
    if t == 'Simulation results':
        # the one after CASIA block
        if idx_681 is not None and i > idx_681:
            idx_719 = i

print('idx_302',idx_302,'idx_397',idx_397,'idx_412',idx_412,'idx_681',idx_681,'idx_719',idx_719)

# delete CASIA simulation block
if idx_681 is not None and idx_719 is not None:
    for p in paras[idx_681:idx_719]:
        delete_paragraph(p)
    print('deleted casia sim block')

# refresh
paras = doc.paragraphs
# delete dataset detail block 397..411 (from 'CASIA-WebFace' heading before results to 'The three image inventories...' line is 411 but we modified text; better delete until RESULTS heading)
idx_397 = None
idx_412 = None
for i,p in enumerate(paras):
    t=p.text.strip()
    if t == 'CASIA-WebFace' and i+1 < len(paras) and paras[i+1].text.strip() == 'Background and aim':
        idx_397 = i
    if t == 'RESULTS AND COMPARISON TO OTHER APPROACHES':
        idx_412 = i
if idx_397 is not None and idx_412 is not None:
    for p in paras[idx_397:idx_412]:
        # keep? no delete all in block
        delete_paragraph(p)
    print('deleted casia detail block')

# refresh
paras = doc.paragraphs
idx_302 = None
for i,p in enumerate(paras):
    if p.text.strip() == '4. CASIA-WebFace Dataset':
        idx_302 = i
        break
if idx_302 is not None:
    # delete 4. CASIA-WebFace Dataset and next paragraph (description) and possibly blank line
    to_del = [paras[idx_302]]
    # next non-empty
    j = idx_302+1
    while j < len(paras) and j < idx_302+3:
        t=paras[j].text.strip()
        if t.startswith('CASIA-WebFace is a large-scale') or t == '':
            to_del.append(paras[j])
        j+=1
    for p in to_del:
        try: delete_paragraph(p)
        except: pass
    print('deleted dataset list item')

# delete tables rows containing CASIA
for t in doc.tables:
    # determine if any row has CASIA
    rows_to_remove = []
    for ri,row in enumerate(t.rows):
        row_text = ' '.join(c.text for c in row.cells)
        if 'CASIA' in row_text.upper():
            rows_to_remove.append(row)
    # don't remove header if header contains CASIA? (it won't)
    for row in rows_to_remove:
        tr = row._tr
        tr.getparent().remove(tr)
    if rows_to_remove:
        print('removed rows from a table:', len(rows_to_remove))

# also fix the "Four Datasets" in table III title area? paragraph 339 is TABLE III. COMPARISON OF FOUR DATASETS
for p in doc.paragraphs:
    if 'COMPARISON OF FOUR DATASETS' in p.text.upper():
        p.runs[0].text = p.text.upper().replace('FOUR DATASETS','THREE DATASETS') if p.runs else p.text
        if p.runs:
            for r in p.runs[1:]: r.text=''

# fix total rows in any table (TOTAL 543,365...)
for t in doc.tables:
    for row in t.rows:
        cells = row.cells
        for c in cells:
            if c.text.strip() == '543,365':
                c.text = '48,951'
            if c.text.strip() == '380,356':
                c.text = '34,266'
            if c.text.strip() == '163,009':
                c.text = '14,685'
            if 'Four Datasets' in c.text:
                c.text = c.text.replace('Four Datasets','Three Datasets')
        # also fix the TOTAL row values by recomputing? easier manual
        row_text = ' '.join(c.text.strip() for c in row.cells)
        if row_text.startswith('TOTAL') and '48,951' in row_text:
            # make sure split numbers make sense
            pass

# Fix abstract/intro lingering "CASIA" fragments
for p in doc.paragraphs:
    t = p.text
    if 'CASIA' in t or 'casia' in t.lower():
        new = t.replace('CASIA-WebFace', '').replace('CASIA', '').replace('casia', '')
        new = new.replace('  ', ' ').replace(' ,', ',').replace(', ,', ',')
        if p.runs:
            p.runs[0].text = new
            for r in p.runs[1:]: r.text=''
        else:
            p.text = new

# remove the now-empty 'Background and aim' / 'Detailed dataset characteristics' that belonged to CASIA if any remain orphaned
# (handled by block deletion)

# Also remove paragraph 442 which became empty table caption maybe
for p in doc.paragraphs:
    if p.style and p.style.name == 'Table Caption' and p.text.strip() == '':
        # check if it's the orphan after "Table VIII..." sentence we merged; leave if harmless
        pass

doc.save(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
print('saved')
