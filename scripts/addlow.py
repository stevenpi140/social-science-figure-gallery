"""寫入 sheet_low.py 總覽的逐張標註到 data/low-labels.json。stdin 每行：<總覽編號> <56 個代碼，可含空白>"""
import json, sys; from pathlib import Path; from collections import Counter
D = Path(__file__).resolve().parent.parent / "data"; f = D / "low-labels.json"; L = json.load(open(f)) if f.exists() else {}; ids = json.load(open(D / "low.json"))
for l in sys.stdin:
    if not l.strip(): continue
    s, *c = l.split(); c = "".join(c); k = ids[int(s) * 56:int(s) * 56 + 56]
    if len(c) != len(k) or not set(c) <= set("FDSCMTBHRPGXNZ-"): print("錯誤，未寫入：", s, len(c), set(c) - set("FDSCMTBHRPGXNZ-")); continue
    L.update(zip(k, c))
json.dump(L, open(f, "w"), indent=0); print(len(L), "/", len(ids), dict(Counter(L.values())))
