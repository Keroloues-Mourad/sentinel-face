import json
nb = json.load(open(r'C:\New-folder--17-\Cancellable_Face_Templates_LOCAL.ipynb','r',encoding='utf-8'))
for i,cell in enumerate(nb['cells']):
    if cell['cell_type'] != 'code': continue
    outs = cell.get('outputs',[])
    for o in outs:
        text = ''
        if 'text' in o: text = ''.join(o['text'])
        if 'data' in o and 'text/plain' in o['data']: text += ''.join(o['data']['text/plain'])
        if 'unlinkability' in text.lower() and ('linkage' in text.lower() or 'auc' in text.lower()):
            print('---CELL',i)
            print(text[:2000])
