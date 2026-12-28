import re
from docx import Document
from docx.shared import Emu
from docx.oxml.ns import qn
from PIL import Image

p = r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc = Document(p)

# 1) replace images 5..15 with enhanced (cropped + 3x)
repl = {}
for i in range(5, 16):
    fn = r"C:\New-folder--17-\enh\image%d.png" % i
    im = Image.open(fn)
    repl["/word/media/image%d.png" % i] = (fn, im.size)

changed = 0
for sh in doc.inline_shapes:
    blip = sh._inline.graphic.graphicData.pic.blipFill.blip
    rid = blip.embed
    part = doc.part.related_parts[rid]
    key = str(part.partname)
    if key in repl:
        fn, sz = repl[key]
        with open(fn, "rb") as f:
            part._blob = f.read()
        sh.height = Emu(int(sh.width * sz[1] / sz[0]))
        changed += 1

# 2) move image11 run (rId26) from para420 to para419
def find_run(rid):
    for para in doc.paragraphs:
        for dr in para._p.findall('.//' + qn('w:drawing')):
            for b in dr.findall('.//' + qn('a:blip')):
                if b.get(qn('r:embed')) == rid:
                    r = dr.getparent()
                    while r is not None and r.tag != qn('w:r'):
                        r = r.getparent()
                    return para, r
    return None, None

moved = False
_, run = find_run("rId26")
if run is not None:
    run.getparent().remove(run)
    doc.paragraphs[419]._p.append(run)
    moved = True

# 3) remove CASIA drawings 16..19 and only their own paragraphs if left empty
targets = {"rId31", "rId32", "rId33", "rId34"}
removed_par = 0
for dr in list(doc.element.body.iter(qn('w:drawing'))):
    bs = dr.findall('.//' + qn('a:blip'))
    if not any(b.get(qn('r:embed')) in targets for b in bs):
        continue
    par_el = dr.getparent()
    while par_el is not None and par_el.tag != qn('w:p'):
        par_el = par_el.getparent()
    run_el = dr.getparent()
    while run_el is not None and run_el.tag != qn('w:r'):
        run_el = run_el.getparent()
    dr.getparent().remove(dr)
    if run_el is not None and len(run_el) == 0:
        run_el.getparent().remove(run_el)
    if par_el is not None:
        txt = "".join(t.text or "" for t in par_el.iter(qn('w:t'))).strip()
        left = par_el.findall('.//' + qn('w:drawing'))
        if not txt and not left:
            par_el.getparent().remove(par_el)
            removed_par += 1

# 4) remove the literal "." paragraph (placeholder left in LFW section)
stray = 0
for para in list(doc.paragraphs):
    if para.text.strip() == ".":
        para._p.getparent().remove(para._p)
        stray += 1

# 5) drop unreferenced image relationships (deleted + previously unused)
used = set()
for part in [doc.part] + [s.header.part for s in doc.sections if s.header] + [s.footer.part for s in doc.sections if s.footer]:
    try:
        xml = part.element.xml
    except Exception:
        continue
    used |= set(re.findall(r'r:(?:embed|id|link)="([^"]+)"', xml))
dropped = []
for rid, rel in list(doc.part.rels.items()):
    if rel.reltype.endswith("/image") and rid not in used:
        dropped.append(str(rel.target_part.partname))
        doc.part.drop_rel(rid)

doc.save(p)
print("replaced", changed, "moved", moved, "removed_par", removed_par, "stray", stray)
print("dropped", len(dropped))
for d in sorted(dropped):
    print("  ", d)
