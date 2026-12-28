import json
nb = json.load(open(r'C:\New-folder--17-\Cancellable_Face_Templates_LOCAL.ipynb','r',encoding='utf-8'))
# map outputs to images by cell
img_idx=0
for i,cell in enumerate(nb['cells']):
    if cell['cell_type']!='code': continue
    for oi,o in enumerate(cell.get('outputs',[])):
        data=o.get('data',{})
        if 'image/png' in data:
            name=f"c{i}_{oi}_png_{img_idx:03d}.png"
            img_idx+=1
            src=''.join(cell.get('source',[]))[:120].replace('\n',' ')
            print(name,'|',src)
