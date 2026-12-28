import zipfile, hashlib, shutil, os
src=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
dst=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
z=zipfile.ZipFile(src)
bad=[]
for n in z.namelist():
    if n.endswith(('.xml','.rels')):
        d=z.read(n).decode('utf-8','ignore').lower()
        for kw in ('casia','webface'):
            if kw in d: bad.append((n,kw))
print("bad refs:", bad)
shutil.copy2(src,dst)
h1=hashlib.md5(open(src,'rb').read()).hexdigest()
h2=hashlib.md5(open(dst,'rb').read()).hexdigest()
print("copied:", dst)
print("size MB: %.2f"%(os.path.getsize(dst)/1048576))
print("hash match:", h1==h2)
