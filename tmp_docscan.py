from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find table XV and XVII mentions
hits=[]
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if any(x in t.lower() for x in ['table xv','table xvii','table 15','table 17','eer discrepancy','aes-ctr','pcg64','quotient filter','scrypt','hsm','kms','16-byte','32-byte','16 byte','32 byte','own-token','liveness']):
        hits.append((i,t[:260]))
print('hits',len(hits))
for h in hits[:60]:
    print('---')
    print(h[0])
    print(h[1])
