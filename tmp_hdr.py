import zipfile
p=r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx"
z=zipfile.ZipFile(p)
for n in z.namelist():
    if n.startswith("word/header") or n.startswith("word/footer"):
        t=z.read(n).decode("utf-8","ignore")
        if "image1.jpeg" in t or "rId1" in t:
            print(n, "mentions media:", "image1.jpeg" in t)
for n in z.namelist():
    if n.endswith(".rels"):
        t=z.read(n).decode("utf-8","ignore")
        if "image1.jpeg" in t:
            print(n, "-> image1.jpeg")
