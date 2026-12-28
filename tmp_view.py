import zipfile, os
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
os.makedirs("tmp_view",exist_ok=True)
for nm in ["image5.png","image6.png","image10.png","image23.png","image28.png","image51.png","image20.png"]:
    open("tmp_view/"+nm,"wb").write(z.read("word/media/"+nm))
print("ok")
