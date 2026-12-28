from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find captions near tables
# look for paragraphs that contain "Table XV" or "Table XVII"
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if re_match := None: pass
    tl=t.lower()
    if 'table xv' in tl.replace('.','') or 'table xvii' in tl.replace('.','') or t.startswith('Table XV') or t.startswith('Table XVII') or t.startswith('TABLE XV') or t.startswith('TABLE XVII'):
        print('PARA',i,':',t[:260])
# also find by "Table X" pattern
import re
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    m=re.match(r'^Table\s+([XVI]+)\b', t, re.I)
    if m:
        print('CAP',i,m.group(1),':',t[:220])
