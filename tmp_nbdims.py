import glob
from PIL import Image
rows=[]
for fn in glob.glob("nb_imgs/*"):
    im=Image.open(fn); w,h=im.size
    if 500<=w<=900 and 300<=h<=750:
        rows.append((fn,w,h))
print(len(rows))
for r in rows[:40]: print(r)
