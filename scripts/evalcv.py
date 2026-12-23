"""以標註資料做分組交叉驗證，估計各批次的正確率"""
from model import *; from sklearn.model_selection import GroupKFold
d, I, ids, pos, E, L = data(); k = list(L); X = np.concatenate([d["E"].astype(np.float32), E[[pos[i] for i in k]]]); T = np.array(list(d["cap"]) + [I[i]["cap"] for i in k]); y = np.array(list(d["y"]) + [L[i] for i in k]); g = list(d["doi"]) + [I[i]["doi"] for i in k]
q = np.zeros(len(y), y.dtype); c = np.zeros(len(y))
for tr, te in GroupKFold(5).split(X, y, g): m = Model(X[tr], T[tr], y[tr]); p = m.prob(X[te], T[te]); q[te] = m.c[p.argmax(1)]; c[te] = p.max(1)
n = len(d["y"]); o = q == y; print("總數", len(y), "第一版圖", o[:n].mean().round(3), "新批次（刻意挑難的）", o[n:].mean().round(3)); [print(t, "占比", (c >= t).mean().round(2), "正確", o[c >= t].mean().round(3)) for t in (.3, .4, .5, .6, .7)]
for u in np.unique(y): print(u, (y == u).sum(), "召回", o[y == u].mean().round(2), "精確", o[q == u].mean().round(2), end="｜")
