"""把看圖標註的版型碼套到全庫，換成「畫法」標籤。每一類的門檻取交叉驗證準確率達標者；輸出 cache/x/layouts.json：{畫法: [id…]} 與 data/layout-eval.json"""
import json, numpy as np, warnings; warnings.filterwarnings("ignore")
from collections import Counter; from concurrent.futures import ProcessPoolExecutor
from sklearn.svm import SVC; from sklearn.linear_model import LogisticRegression; from sklearn.model_selection import StratifiedKFold; from sklearn.feature_extraction.text import TfidfVectorizer
from vectors import load, R; from attrs import cap
MAP = {"dist": dict(H="histogram", D="density", B="boxplot", V="violin", C="ecdf", J="violin"), "share": dict(P="pie", A="areastack", V="colstack", H="barstack", S="sankey", Q="venn"), "map": dict(C="choropleth", L="studyarea", P="pointmap", F="flowmap"),
       "design": dict(F="workflow", T="timeline", S="stimuli"), "framework": dict(P="pathdiagram", T="typology", H="hierarchy", V="venn"), "formal": dict(H="phase", N="gametree"), "matrix": dict(H="heatmap", K="corrmat"), "network": dict(D="densenet", S="smallnet"),
       "trend": dict(B="timebars"), "margins": dict(I="interlines"), "scatter": dict(L="labelscatter"), "coef": dict(V="vertcoef")}
def job(a):
    t, F, y, T, FA, TA, w = a; y = np.array(y); c = Counter(y); y = np.array([v if c[v] >= 5 else "_" for v in y]); cl = sorted(set(y)); P = np.zeros((len(y), len(cl)))
    def fit(Fi, yi, Ti):
        m = SVC(C=4, gamma="scale", class_weight="balanced", probability=True, random_state=0).fit(Fi, yi); v = TfidfVectorizer(sublinear_tf=True, min_df=2, ngram_range=(1, 2)); l = LogisticRegression(C=10, class_weight="balanced", max_iter=400).fit(v.fit_transform(Ti), yi)
        def f(X, S): q = m.predict_proba(X) ** (1 - w) * l.predict_proba(v.transform(S)) ** w; return q / q.sum(1, keepdims=True)
        return f
    for a, b in StratifiedKFold(5, shuffle=True, random_state=0).split(F, y): P[b] = fit(F[a], y[a], [T[i] for i in a])(F[b], [T[i] for i in b])
    return t, cl, y, P, fit(F, y, T)(FA, TA)
if __name__ == "__main__":
    D, ids, E = load(); ix = {k: i for i, k in enumerate(ids)}; ty = np.array([f[4] for f in D["figs"]]); L = json.load(open(R / "data/layout-labels.json")); C = cap(); T = [C[i][:700] for i in ids]; TY = ["framework", "design", "formal", "coef", "margins", "trend", "compare", "dist", "scatter", "share", "map", "matrix", "network", "multi"]; J, meta = [], {}
    for t in MAP: K = [k for k in L if L[k][0] == t and k in ix]; I = [ix[k] for k in K]; A = np.where(ty == TY.index(t))[0]; J.append((t, E[I] * 28, [L[k][1] for k in K], [T[i] for i in I], E[A] * 28, [T[i] for i in A], .3)); meta[t] = A
    out, ev = {}, {}
    with ProcessPoolExecutor(6) as ex:
        for t, cl, y, P, Q in ex.map(job, J):
            h, q = P.argmax(1), P.max(1); H, S = Q.argmax(1), Q.max(1)
            for code, tech in MAP[t].items():
                if code not in cl: continue
                k = cl.index(code); same = {cl.index(c) for c, v in MAP[t].items() if v == tech and c in cl}; ok = np.array([cl.index(v) in same for v in y]); best = None
                for th in np.arange(.25, .85, .05):
                    s = (h == k) & (q >= th)
                    if s.sum() >= 4 and ok[s].mean() >= .85: best = (th, ok[s].mean(), ok[s].sum() / max(1, (y == code).sum()), int(s.sum())); break
                if not best: print(t, code, tech, "不收"); continue
                hit = [ids[i] for i, a, b in zip(meta[t], H, S) if a == k and b >= best[0]]; out.setdefault(tech, []).extend(hit); ev[f"{t}-{tech}"] = dict(t=round(float(best[0]), 2), precision=round(float(best[1]), 2), recall=round(float(best[2]), 2), cv_n=best[3], found=len(hit)); print(t, code, tech, ev[f"{t}-{tech}"])
    json.dump(out, open(R / "cache/x/layouts.json", "w")); json.dump(ev, open(R / "data/layout-eval.json", "w"), indent=1)
