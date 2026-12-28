import zipfile, re
from docx import Document
p=r"C:\Users\NOUR SOFT\Downloads\Sentinel_Face_IEEE_Access_ONE ROW_NO_CASIA_NIST.docx"
z=zipfile.ZipFile(p)
print("zip test", z.testzip())
doc=Document(p)
print("paras",len(doc.paragraphs),"tables",len(doc.tables),"shapes",len(doc.inline_shapes),"media",len([n for n in z.namelist() if n.startswith("word/media/")]))
txt="\n".join(x.text for x in doc.paragraphs)
print("NIST mentions", txt.lower().count("nist"), "| Table XIX ref", "Table XIX" in txt)
print("casia",txt.lower().count("casia"),"webface",txt.lower().count("webface"))
figs=[int(m.group(1)) for m in re.finditer(r"Fig\. (\d+)\.",txt)]
print("fig captions",len(figs),figs==list(range(1,46)))
nums=[]
for x in doc.paragraphs:
    m=re.match(r"^Table ([IVXL]+)\.",x.text.strip())
    if m: nums.append(m.group(1))
print("table captions",len(nums),nums)
