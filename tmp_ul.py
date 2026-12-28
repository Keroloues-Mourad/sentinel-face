import json
nb = json.load(open(r'C:\New-folder--17-\Cancellable_Face_Templates_LOCAL.ipynb','r',encoding='utf-8'))
for i,cell in enumerate(nb['cells']):
    src=''.join(cell.get('source',[]))
    if 'def _unlinkability' in src:
        idx = src.find('def _unlinkability')
        print(src[idx:idx+2200])
        break
