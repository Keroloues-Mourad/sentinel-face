import json
nb = json.load(open(r'C:\New-folder--17-\Cancellable_Face_Templates_LOCAL.ipynb','r',encoding='utf-8'))
# find ablation call and PRNG comparison
for i,cell in enumerate(nb['cells']):
    src=''.join(cell.get('source',[]))
    if 'cancellable_ablation' in src or ('AES-CTR' in src and 'PCG64' in src) or 'prng' in src.lower() and 'compare' in src.lower():
        print('---CELL',i)
        print(src[:2000])
