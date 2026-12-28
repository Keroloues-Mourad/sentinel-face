import json, re
nb=json.load(open("Cancellable_Face_Templates_LOCAL.ipynb",encoding="utf-8"))
cells=[c for c in nb["cells"] if c["cell_type"]=="code"]
paths=set()
for c in cells:
    src="".join(c["source"])
    for m in re.finditer(r"[\"']([A-Za-z]:[\\\\/][^\"']{2,120})[\"']", src):
        paths.add(m.group(1))
    for m in re.finditer(r"(?:Path|BASE|DATA|ROOT|RUN|OUT)[^\n]{0,40}?[\"']([^\"']{3,80})[\"']", src):
        paths.add(m.group(1))
print("npaths",len(paths))
for p in sorted(paths)[:60]: print(repr(p))
