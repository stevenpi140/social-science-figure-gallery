"""版面特徵辨識：以 data/attr-labels.json 與 layout-labels.json 訓練，套用到全部圖。輸出 cache/x/attrs.json：{特徵代碼: {id: 機率}}（只留達門檻者）與 data/attr-eval.json（交叉驗證）。"""
import json, re, numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.svm import SVC; from sklearn.model_selection import StratifiedKFold; from sklearn.feature_extraction.text import TfidfVectorizer; from sklearn.linear_model import LogisticRegression
from concurrent.futures import ProcessPoolExecutor
from vectors import load, R
SCOPE = dict(h=[3, 6, 9, 7], g=[3, 4, 5, 6, 7, 8, 9], b=[2, 4, 5, 8, 7], e=[3, 4, 5, 6, 8], n=[6, 9, 3, 7, 5], t=[5, 8, 9, 4, 6], v=[5, 8, 7, 4], d=[4, 8, 3], p=[8, 7, 6, 5, 4, 3], f=[8, 5, 4, 7], s=[6, 3, 9], k=[5], m=list(range(14)))
def cap():
    c = {r["id"]: r["cap"] for r in map(json.loads, open(R / "data/images.jsonl", encoding="utf8"))}; c.update({x["id"]: x["cap"] for x in json.load(open(R / "data/v1.json", encoding="utf8"))["figs"]}); return c
def job(a):
    c, F, y, T, FA, TA, w = a; C = 3; P = np.zeros(len(y))
    def fit(Fi, yi, Ti): 
        m = SVC(C=C, gamma="scale", class_weight="balanced", probability=True, random_state=0).fit(Fi, yi)
        if not w: return lambda X, S: m.predict_proba(X)[:, 1]
        v = TfidfVectorizer(sublinear_tf=True, min_df=2, ngram_range=(1, 2)); l = LogisticRegression(C=6, class_weight="balanced", max_iter=400).fit(v.fit_transform(Ti), yi)
        def f(X, S): q, r = m.predict_proba(X)[:, 1], l.predict_proba(v.transform(S))[:, 1]; a, b = q ** (1 - w) * r ** w, (1 - q) ** (1 - w) * (1 - r) ** w; return a / (a + b)
        return f
    for a, b in StratifiedKFold(5, shuffle=True, random_state=0).split(F, y): P[b] = fit(F[a], y[a], [T[i] for i in a])(F[b], [T[i] for i in b])
    return c, P, fit(F, y, T)(FA, TA)
if __name__ == "__main__":
    D, ids, E = load(); ix = {k: i for i, k in enumerate(ids)}; ty = np.array([f[4] for f in D["figs"]]); A = json.load(open(R / "data/attr-labels.json")); L = json.load(open(R / "data/layout-labels.json")); K = [k for k in A if k in ix]; X = np.concatenate([E * 28, np.eye(14, dtype=np.float32)[ty] * 4], 1); C = cap(); T = [C[i][:700] for i in ids]; J = []; meta = {}
    for c, sc in SCOPE.items():
        I = [ix[k] for k in K if ty[ix[k]] in sc]; y = [int(c in A[ids[i]]) for i in I]
        if c == "m": J2 = [ix[k] for k in L if k in ix and k not in A]; I += J2; y += [int(L[ids[i]][2] == "m") for i in J2]
        all_ = np.where(np.isin(ty, sc))[0]; I = np.array(I); y = np.array(y); w = .3 if c in "vdkbem" else 0; J.append((c, X[I], y, [T[i] for i in I], X[all_], [T[i] for i in all_], w)); meta[c] = (y, all_)
    out, ev = {}, {}
    with ProcessPoolExecutor(6) as ex:
        for c, P, Q in ex.map(job, J):
            y, all_ = meta[c]; best = None
            for t in np.arange(.35, .9, .05):
                q = P >= t; pr, rc = (y[q].mean() if q.sum() else 0), y[q].sum() / y.sum()
                if best is None or (pr >= .85 and (best[1] < .85 or rc > best[2])) or (best[1] < .85 and pr > best[1] and rc > .3): best = (float(t), float(pr), float(rc))
            out[c] = {ids[i]: round(float(v), 3) for i, v in zip(all_, Q) if v >= best[0]}; ev[c] = dict(t=round(best[0], 2), precision=round(best[1], 3), recall=round(best[2], 3), pos=int(y.sum()), n=len(y), found=len(out[c])); print(c, ev[c], flush=True)
    json.dump(out, open(R / "cache/x/attrs.json", "w")); json.dump(ev, open(R / "data/attr-eval.json", "w"), indent=1)
