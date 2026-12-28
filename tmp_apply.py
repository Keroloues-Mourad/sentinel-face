from docx import Document
from docx.shared import Emu
from docx.oxml.ns import qn
from PIL import Image

p = r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
doc = Document(p)

# 1) replace enhanced images 5..15
repl = {}
for i in range(5, 16):
    fn = r"C:\New-folder--17-\enh\image%d.png" % i
    im = Image.open(fn)
    repl["/word/media/image%d.png" % i] = (fn, im.size)

changed = []
for sh in doc.inline_shapes:
    blip = sh._inline.graphic.graphicData.pic.blipFill.blip
    rid = blip.embed
    part = doc.part.related_parts[rid]
    key = str(part.partname)
    if key in repl:
        fn, sz = repl[key]
        with open(fn, "rb") as f:
            data = f.read()
        part._blob = data
        w = sh.width
        newh = int(w * sz[1] / sz[0])
        sh.height = Emu(newh)
        changed.append((key, sz))

# 2) move image11 run from para420 to para419
def find_run_with_rid(doc, rid):
    for para in doc.paragraphs:
        for dr in para._p.findall('.//' + qn('w:drawing')):
            for b in dr.findall('.//' + qn('a:blip')):
                if b.get(qn('r:embed')) == rid:
                    r = dr.getparent()
                    while r is not None and r.tag != qn('w:r'):
                        r = r.getparent()
                    return para, r
    return None, None

p419 = doc.paragraphs[419]
para, run = find_run_with_rid(doc, "rId26")
moved = False
if run is not None:
    run.getparent().remove(run)
    p419._p.append(run)
    moved = True

# 3) delete CASIA drawings rId31..34 (legacy screenshots of CASIA)
targets = {"rId31", "rId32", "rId33", "rId34"}
removed_draw = 0
for dr in list(doc.element.body.iter(qn('w:drawing'))):
    bs = dr.findall('.//' + qn('a:blip'))
    if any(b.get(qn('r:embed')) in targets for b in bs):
        parent = dr.getparent()
        parent.remove(dr)
        removed_draw += 1

# remove empty runs
for r in list(doc.element.body.iter(qn('w:r'))):
    if len(r) == 0 or (len(r) == 1 and r[0].tag == qn('w:rPr')):
        r.getparent().remove(r)

# remove now-empty paragraphs (no text, no drawing, no break)
removed_par = 0
for para in list(doc.paragraphs):
    txt = para.text.strip()
    has_draw = para._p.findall('.//' + qn('w:drawing'))
    has_other = para._p.findall('.//' + qn('w:br'))
    if not txt and not has_draw and not has_other:
        el = para._p
        el.getparent().remove(el)
        removed_par += 1

# 4) delete stray "." paragraph if any
stray = 0
for para in list(doc.paragraphs):
    if para.text.strip() == ".":
        el = para._p
        el.getparent().remove(el)
        stray += 1

# 5) drop unreferenced image rels
import re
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
        doc.part.drop_rel(rid)
        dropped.append((rid, str(rel.target_part.partname)))

doc.save(p)
print("changed", len(changed))
print("moved", moved, "removed_draw", removed_draw, "removed_par", removed_par, "stray", stray)
print("dropped rels", len(dropped))
for d in dropped:
    print("  drop", d)
