import glob, os
from PIL import Image
from collections import Counter
rows=[]
for fn in glob.glob("nb_imgs/*"):
    try:
        im=Image.open(fn); rows.append((im.size,fn,os.path.getsize(fn)))
    except Exception: pass
c=Counter(sz for sz,_,_ in rows)
for sz,n in sorted(c.items(), key=lambda x:-x[1]):
    print(sz,n)
print("total",len(rows))
