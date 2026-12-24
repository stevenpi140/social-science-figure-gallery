"""寫入版面特徵標註 data/attr-labels.json。stdin：第一欄總覽名，之後每張一組代碼，以空白分隔（- 表示都沒有）；一張總覽可分多行。
h 橫排 g 分組對照 b 信賴帶 e 誤差線 n 標數值 t 直接標名 v 事件或門檻線 d 附分布 p 原始資料點 f 配適線 s 依大小排序 m 多格 k 陰影時期"""
import json, sys; from pathlib import Path; from collections import Counter
D = Path(__file__).resolve().parent.parent / "data"; f = D / "attr-labels.json"; L = json.load(open(f)) if f.exists() else {}; B = json.load(open(D / "attr-batch.json")); G, cur = {}, None
for l in sys.stdin:
    w = l.split()
    if not w: continue
    if w[0] in B: cur = w.pop(0)
    G.setdefault(cur, []).extend(w)
for k, v in G.items():
    if len(v) != len(B[k]) or not set("".join(v)) <= set("hgbentvdpfsmk-"): print("錯誤，未寫入", k, len(v), set("".join(v)) - set("hgbentvdpfsmk-")); continue
    L.update(zip(B[k], v)); print(k, dict(Counter("".join(v))))
json.dump(L, open(f, "w"), indent=0); print(len(L))
