from docx import Document
doc = Document(r"C:\Users\NOUR SOFT\Desktop\sent to maria.docx")
# show context around table 22
# find paragraph index of table? easier print paragraphs around where "linkage" appears
paras = doc.paragraphs
for i,p in enumerate(paras):
    t=p.text.strip()
    if 'linkage' in t.lower() or 'unlink' in t.lower() or 'nan' in t.lower():
        # print neighbors
        start=max(0,i-3); end=min(len(paras), i+4)
        print('---PARA',i)
        for j in range(start,end):
            print('  ',repr(paras[j].text[:300]))
