import re
from pathlib import Path

p = Path(r"C:\New-folder--17-\nist_sp800_22_cell.py")
src = p.read_text(encoding="utf-8")
Path(r"C:\New-folder--17-\nist_sp800_22_cell_before_rename.py").write_text(src, encoding="utf-8")

mapping = {
    "USE_REAL_EMBEDDINGS": "NIST_USE_REAL_EMBEDDINGS",
    "N_BITS_TEMPLATE": "NIST_N_BITS_TEMPLATE",
    "N_SEQ_TEMPLATE": "NIST_N_SEQ_TEMPLATE",
    "SALT_SEED": "NIST_SALT_SEED",
    "SAVE_RESULTS": "NIST_SAVE_RESULTS",
    "MAKE_FIGURE": "NIST_MAKE_FIGURE",
    "HAVE_MPL": "NIST_HAVE_MPL",
    "N_BITS": "NIST_N_BITS",
    "N_SEQ": "NIST_N_SEQ",
    "SOURCES": "NIST_SOURCES",
    "run_battery": "run_nist_battery",
    "TESTS": "NIST_TESTS",
    "SEED": "NIST_SEED",
    "ALPHA": "NIST_ALPHA",
    "DIM": "NIST_DIM",
}
pat = re.compile(r"\b(" + "|".join(sorted(mapping, key=len, reverse=True)) + r")\b")


def repl(m):
    return mapping[m.group(1)]


new, n = pat.subn(repl, src)
p.write_text(new, encoding="utf-8")
print("replacements", n)

import ast
ast.parse(new)
print("syntax ok")
