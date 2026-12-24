"""寫入版型標註。stdin 每三行一組：<總覽名> <56 個版型代碼>、P <56 個 s/m>、U <56 個 y/n>；代碼 . 表示略過"""
import json, sys; from pathlib import Path; from collections import Counter
D = Path(__file__).resolve().parent.parent / "data"; f = D / "layout-labels.json"; L = json.load(open(f)) if f.exists() else {}; B = json.load(open(D / "layout-batch.json")); l = [x.split() for x in sys.stdin if x.strip()]
for a, p, u in zip(l[::3], l[1::3], l[2::3]):
    k, c, p, u = a[0], "".join(a[1:]), "".join(p[1:]), "".join(u[1:])
    if not len(c) == len(p) == len(u) == len(B[k]): print("長度錯誤", k, len(c), len(p), len(u)); continue
    for i, x, y, z in zip(B[k], c, p, u): L[i] = [k.split("-")[0], x, y, z]
    print(k, dict(Counter(c)), Counter(p)["m"], Counter(u)["y"])
json.dump(L, open(f, "w"), indent=0); print(len(L))
