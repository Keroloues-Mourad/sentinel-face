import json, base64, io, os
from PIL import Image
nb=json.load(open("Cancellable_Face_Templates_LOCAL.ipynb",encoding="utf-8"))
os.makedirs("nb_imgs",exist_ok=True)
rows=[]
idx=0
for ci,c in enumerate(nb["cells"]):
    outs=c.get("outputs",[]) if c["cell_type"]=="code" else []
    for oi,o in enumerate(outs):
        data=o.get("data",{})
        for mime in ("image/png","image/jpeg"):
            if mime in data:
                b=base64.b64decode(data[mime])
                try: im=Image.open(io.BytesIO(b)); sz=im.size
                except Exception: continue
                fn=f"nb_imgs/c{ci:02d}_{oi}_{mime.split('/')[-1]}_{idx:03d}.{mime.split('/')[-1]}"
                open(fn,"wb").write(b)
                rows.append((fn,len(b),sz))
                idx+=1
print("images",len(rows))
for r in rows[:60]: print(r)
