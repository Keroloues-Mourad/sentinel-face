import json
nb = json.load(open(r'C:\New-folder--17-\Cancellable_Face_Templates_LOCAL.ipynb','r',encoding='utf-8'))
hits=[]
for i,cell in enumerate(nb['cells']):
    src=''.join(cell.get('source',[]))
    if 'linkage' in src.lower():
        hits.append((i, cell['cell_type'], src))
print('hits',len(hits))
for h in hits[:8]:
    print('---CELL',h[0],h[1])
    print(h[2][:1200])
