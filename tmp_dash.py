import json
nb=json.load(open("Cancellable_Face_Templates_LOCAL.ipynb",encoding="utf-8"))
keys=["input face","system parameters","template revocation","cosine scores","processing pipeline","time analysis","vault record","genuine and impostor examples"]
for ci,c in enumerate(nb["cells"]):
    src="".join(c["source"]).lower()
    hits=[k for k in keys if k in src]
    if hits:
        print("=== cell",ci,c["cell_type"],hits,"len",len(src),"===")
        print("".join(c["source"])[:800])
        print()
