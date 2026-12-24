"""主題語意索引（LSA）：用全部論文的標題、摘要、圖說訓練，不依賴外部模型。
輸出 cache/x/lsa.npz：詞彙、詞向量、論文向量，供 enrich.py 打包給瀏覽器做語意搜尋。"""
import json, re, time, numpy as np
from pathlib import Path
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
R = Path(__file__).resolve().parent.parent
def rows(f): return map(json.loads, open(R / "data" / f, encoding="utf8"))
def corpus():
    D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); ab = {r["doi"]: r.get("abstract") or "" for f in ("selected.jsonl", "candidates-cup.jsonl") for r in rows(f)}
    cap = {r["id"]: r["cap"] for r in rows("images.jsonl")}; cap.update({f["id"]: f["cap"] for f in json.load(open(R / "data/v1.json", encoding="utf8"))["figs"]}); C = [[] for _ in D["papers"]]
    for f in D["figs"]: C[f[2]].append(cap[f[1]])
    return D, ab, cap, C
STOP = set("""a about above after again against all also although am among an and any are as at be because been before being below between both but by can cannot could did do does doing down during each either et al few for from further had has have having he her here hers him his how however i if in into is it its itself just less let ll may me might more most much must my no nor not note notes now of off on once one only or other our ours out over own per rather re s same she should since so some such than that the their theirs them then there these they this those through thus to too two under until up upon us very was we well were what when where whether which while who whom why will with within without would yet you your
abstract article paper study studies figure figures fig show shows shown showing using used use uses based results result find finds found finding findings research analysis analyses data also examine examines investigate explore explores present presents provide provides suggest suggests however including include across three four five first second new different large small high low higher lower important various several many current given source sources author authors reference see panel panels left right plot plots line lines colour color represents represent indicate indicates respectively website journal article copyright springer elsevier http https www doi org documentclass minimal usepackage amsmath amssymb begin end document wasysym amsfonts amsbsy mathrsfs upgreek setlength oddsidemargin 12pt 69pt""".split())
TOK = re.compile(r"[a-z][a-z0-9]+(?:-[a-z0-9]+)*")
def stem(w):                                                     # 與 assets/lab/search.js 的 stem 必須一致
    if len(w) > 4 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 4 and w.endswith("sses"): return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")): return w[:-1]
    return w
def words(t): return [stem(w) for w in TOK.findall(t.lower().replace("’", "'")) if w not in STOP and len(w) > 1]
def ana(t):
    w = words(t); return w + [a + " " + b for a, b in zip(w, w[1:])]
if __name__ == "__main__":
    t = time.time(); D, ab, cap, C = corpus(); clean = lambda s: re.sub(r"\\[a-zA-Z]+(\{[^}]*\})?|\$[^$]*\$", " ", s)
    docs = [" . ".join([p[0]] * 3 + [ab.get(p[7], "")] + [clean(c)[:500] for c in cs]) for p, cs in zip(D["papers"], C)]
    V = TfidfVectorizer(analyzer=ana, min_df=6, max_df=.25, sublinear_tf=True, max_features=60000); X = V.fit_transform(docs); print(X.shape, round(time.time() - t))
    S = TruncatedSVD(128, n_iter=6, random_state=0).fit(X); T = S.components_.T * 1.0; Z = X @ T; voc = np.array(V.get_feature_names_out().tolist()); df = np.asarray((X > 0).sum(0)).ravel(); print("解釋量", S.explained_variance_ratio_.sum(), round(time.time() - t))
    np.savez(R / "cache/x/lsa.npz", voc=voc, idf=V.idf_, T=T.astype(np.float32), Z=Z.astype(np.float32), df=df)
