import zipfile, io, hashlib
from PIL import Image
p1=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW (1).docx"
p2=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
def media(path):
    z=zipfile.ZipFile(path)
    d={}
    for n in z.namelist():
        if n.startswith('word/media/'):
            b=z.read(n)
            try:
                im=Image.open(io.BytesIO(b)); sz=im.size
            except Exception:
                sz=None
            d[n]=(len(b),sz,hashlib.md5(b).hexdigest())
    return d
m1=media(p1); m2=media(p2)
print("orig media",len(m1),"final media",len(m2))
# map by md5 presence
h1={v[2]:k for k,v in m1.items()}
same=0; diff=[]
for n,(size,sz,h) in sorted(m2.items()):
    if h in h1: same+=1
    else: diff.append((n,size,sz))
print("same blobs:",same,"different:",len(diff))
for d in diff[:20]: print("DIFF",d)
# compare specific images used in final low-res figures
low=['image5.png','image6.png','image7.png','image8.png','image9.png','image10.png','image11.png','image12.png','image13.png','image14.png','image15.png','image16.png','image17.png','image18.png','image19.png']
for nm in low:
    k='word/media/'+nm
    a=m1.get(k); b=m2.get(k)
    print(nm, "orig",a[1] if a else None, "final",b[1] if b else None, "sizes", a[0] if a else None, b[0] if b else None)
