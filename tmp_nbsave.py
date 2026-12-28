import json
nb=json.load(open("Cancellable_Face_Templates_LOCAL.ipynb",encoding="utf-8"))
cells=[c for c in nb["cells"] if c["cell_type"]=="code"]
print("code cells",len(cells))
for ci,c in enumerate(cells):
    src="".join(c["source"])
    if "savefig" in src:
        lines=[l for l in src.splitlines() if "savefig" in l]
        print(f"--- cell {ci} ---")
        for l in lines: print(l.strip()[:150])
