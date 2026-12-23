"""用全部標註訓練，替其餘的圖判定圖型。輸出 data/pred.json：{id: [代碼, 信心, 第二可能]}"""
from model import *
d, I, ids, pos, E, L = data(); m = train(d, I, pos, E, L); k = [i for i in ids if i in I]; q = m.prob(E[[pos[i] for i in k]], [I[i]["cap"] for i in k]); o = np.argsort(-q, 1)
json.dump({i: [str(m.c[o[a, 0]]), round(float(q[a, o[a, 0]]), 3), str(m.c[o[a, 1]])] for a, i in enumerate(k)}, open(D / "pred.json", "w"))
from collections import Counter; print(len(k), Counter(str(m.c[x]) for x in o[:, 0]), "信心中位", np.median(q.max(1)).round(2), [(t, (q.max(1) >= t).mean().round(2)) for t in (.4, .5, .7)])
