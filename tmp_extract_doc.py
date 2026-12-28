from docx import Document
import json
doc = Document(r"C:\Users\NOUR SOFT\Desktop\sent to maria.docx")
out = []
for ti, t in enumerate(doc.tables):
    rows = []
    for r in t.rows:
        rows.append([c.text.strip().replace('\n',' ') for c in r.cells])
    out.append({'table_index': ti, 'rows': rows})
nan_tables = []
for t in out:
    flat = ' '.join(' '.join(r) for r in t['rows']).lower()
    if 'nan' in flat or 'n/a' in flat:
        nan_tables.append(t)
with open(r'C:\New-folder--17-\tmp_doc_tables.json','w',encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)
with open(r'C:\New-folder--17-\tmp_doc_nan_tables.json','w',encoding='utf-8') as f:
    json.dump(nan_tables, f, ensure_ascii=False)
print('total_tables', len(out))
print('nan_tables', len(nan_tables))
for t in nan_tables:
    print('===TABLE', t['table_index'])
    for row in t['rows']:
        print('|'.join(row))
