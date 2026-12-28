import zipfile
z=zipfile.ZipFile(r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx")
for nm in ["image5.png","image8.png","image9.png","image16.png","image19.png"]:
    open("tmp_view/"+nm,"wb").write(z.read("word/media/"+nm))
print("ok")
