from docx import Document
doc = Document(r"C:\New-folder--17-\Sentinel_Face_IEEE_Access_ONE ROW_work.docx")
# find the PRNG section end / reconstruction heading
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if 'Reconstruction Attack Using a Template' in t and p.style.name.startswith('Heading'):
        print('recon heading at',i, p.style.name)
    if 'Evaluation of Pseudo-Random Number Generator' in t:
        print('prng heading at',i, p.style.name)
    if 'Average Recognition Performance across' in t:
        print('avg table text at',i, p.style.name, repr(t[:120]))
