"""圖型模型：訓練資料＝第一版逐張標註（data/seed.npz）＋本版標註（data/labels.json）。"""
import json, warnings; import numpy as np; warnings.filterwarnings("ignore")
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer; from sklearn.linear_model import LogisticRegression; from sklearn.svm import SVC; from sklearn.decomposition import PCA
D = Path(__file__).resolve().parent.parent / "data"
def rows(): return {r["id"]: r for r in map(json.loads, open(D / "images.jsonl", encoding="utf8")) if "bad" not in r}
class Model:
    def __init__(s, E, T, y):
        s.V = TfidfVectorizer(sublinear_tf=True, min_df=2, ngram_range=(1, 2)); A = s.V.fit_transform(T); s.t = LogisticRegression(C=10, class_weight="balanced", max_iter=300).fit(A, y)
        s.P = PCA(min(220, len(y) - 1), random_state=0).fit(E * 28); s.v = SVC(C=3, gamma="scale", class_weight="balanced", probability=True, random_state=0).fit(s.P.transform(E * 28), y); s.c = s.v.classes_
    def prob(s, E, T, w=.3): q = s.v.predict_proba(s.P.transform(E * 28)) ** (1 - w) * s.t.predict_proba(s.V.transform(T)) ** w; return q / q.sum(1, keepdims=True)
def data():
    d = np.load(D / "seed.npz"); I = rows(); e = np.load(D / "emb.npz"); ids = list(e["ids"]); pos = {k: i for i, k in enumerate(ids)}; E = e["E"].astype(np.float32)
    L = json.load(open(D / "labels.json", encoding="utf8")) if (D / "labels.json").exists() else {}; L = {k: {"Q": "Z"}.get(v, v) for k, v in L.items() if k in pos}
    return d, I, ids, pos, E, L
def train(d, I, pos, E, L, skip=()):
    k = [x for x in L if x not in skip]; X = np.concatenate([d["E"].astype(np.float32)] + ([E[[pos[x] for x in k]]] if k else [])); T = list(d["cap"]) + [I[x]["cap"] for x in k]; y = np.array(list(d["y"]) + [L[x] for x in k]); return Model(X, T, y)
