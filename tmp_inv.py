import glob, os
from PIL import Image
root=r"C:\graduation face id\New folder (17)"
rows=[]
for fn in glob.glob(root+r"\**\*.png", recursive=True):
    if any(x in fn.lower() for x in ("\\.venv","insightface","__pycache__","\\raw\\",".ipynb_checkpoints")): continue
    try:
        im=Image.open(fn); rows.append((im.size,fn,os.path.getsize(fn)))
    except Exception: pass
rows.sort(key=lambda r:(r[0][0]*r[0][1]))
for sz,fn,size in rows:
    print(f"{sz[0]}x{sz[1]} {size:8d} {fn.replace(root,'.')}")
print("total",len(rows))
