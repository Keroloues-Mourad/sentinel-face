# search for linkage_auc values in notebook outputs
import json
nb = json.load(open(r'C:\New-folder--17-\Cancellable_Face_Templates_LOCAL.ipynb','r',encoding='utf-8'))
for i,cell in enumerate(nb['cells']):
    if cell['cell_type'] != 'code': continue
    src=''.join(cell.get('source',[]))
    outs = cell.get('outputs',[])
    for o in outs:
        text = ''
        if 'text' in o: text = ''.join(o['text'])
        if 'data' in o and 'text/plain' in o['data']: text += ''.join(o['data']['text/plain'])
        if 'linkage' in text.lower() and ('auc' in text.lower() or 'nan' in text.lower()):
            print('---CELL',i)
            print(text[:1500])
