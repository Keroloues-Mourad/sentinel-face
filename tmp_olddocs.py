import zipfile, io, os
from PIL import Image
docs={
 "CORRECTED":r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_CORRECTED.docx",
 "ONEROW":r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW.docx",
 "FINALEDIT":r"C:\Users\NOUR SOFT\Downloads\paper ieee Final edit.docx",
 "BIOPAPER":r"C:\Users\NOUR SOFT\Downloads\final biometric paper.docx",
 "DR":r"C:\Users\NOUR SOFT\Downloads\paper ieee dr.docx",
}
buf=[]
for k,p in docs.items():
    z=zipfile.ZipFile(p)
    rows=[]
    for n in z.namelist():
        if n.startswith("word/media/"):
            try:
                im=Image.open(io.BytesIO(z.read(n)))
                rows.append((im.size[0]*im.size[1],im.size,n))
            except Exception: pass
    rows.sort()
    big=[r for r in rows if r[1][0]>=1000]
    buf.append("%s: media=%d big=%d"%(k,len(rows),len(big)))
    for a,sz,n in big[:40]:
        buf.append("   %s %dx%d"%(n,sz[0],sz[1]))
open("tmp_olddocs.txt","w",encoding="utf-8").write("\n".join(buf))
print("ok")
