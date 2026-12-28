import json
nb=json.load(open("Cancellable_Face_Templates_LOCAL.ipynb",encoding="utf-8"))
for ci,c in enumerate(nb["cells"]):
    src="".join(c["source"])
    low=src.lower()
    if any(k in low for k in ("qualitative","montage","pair_grid","show_pairs","thumbnail")):
        print("=== cell",ci,c["cell_type"],"===")
        print(src[:1500])
        print()
