"""把一批「編號:代碼」標註寫入 data/labels.json。用法：addlab.py <批名> <起始編號> <代碼字串>；代碼以空白分隔，? 表示略過"""
import json, sys; from pathlib import Path; from collections import Counter
D = Path(__file__).resolve().parent.parent / "data"; f = D / "labels.json"; L = json.load(open(f)) if f.exists() else {}
C = json.load(open(D / f"batch-{sys.argv[1]}.json")); s = int(sys.argv[2]); c = "".join(sys.argv[3:]).replace(" ", "")
assert set(c) <= set("FDSCMTBHRPGXNZ-?"), set(c); print(len(c), "碼")
for i, x in enumerate(c):
    if x != "?" and s + i < len(C): L[C[s + i]] = x
json.dump(L, open(f, "w"), indent=0); print(len(L), Counter(L.values()))
