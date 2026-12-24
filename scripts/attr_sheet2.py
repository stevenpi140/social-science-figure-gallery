"""主動抽樣：用現有標註訓練，挑出最可能有某特徵的圖供複查，補足少見特徵的樣本。用法：attr_sheet2.py <輸出夾> <批名> 特徵=張數 ..."""
import json, sys, numpy as np, warnings; warnings.filterwarnings("ignore")
from pathlib import Path; from concurrent.futures import ProcessPoolExecutor; from sklearn.svm import SVC
from vectors import load; from attr_sheet import sheet, R
OK = dict(b=[4, 5, 8, 2], n=[6, 9, 3, 7, 4], t=[5, 8, 9, 4], v=[5, 8, 7], d=[4, 8], p=[8, 7, 6, 5, 4, 3], s=[6, 3], h=[6, 9, 3, 7], g=[3, 4, 5, 6, 7, 9], f=[8, 5, 4], k=[5], e=[3, 4, 5, 6])
CAP = dict(v="vertical (dashed |dotted |red |solid )?line|vertical bars? (mark|indicat|show)|dashed line (mark|indicat|show|denote)", d="rug|histogram (shows|of|at the bottom|depict)|distribution of (the )?(moderator|x)|marginal (histogram|distribution)", k="shaded (area|bar|region)s? (indicate|denote|mark|represent) (rec|the|period|elect)|grey (bars|areas) (indicate|mark)", s="sorted|ranked|ordered by", t="", n="")
if __name__ == "__main__":
    import re
    out, tag = Path(sys.argv[1]), sys.argv[2]; out.mkdir(parents=True, exist_ok=True); D, ids, E = load(); ix = {k: i for i, k in enumerate(ids)}; ty = np.array([f[4] for f in D["figs"]]); A = json.load(open(R / "data/attr-labels.json")); K = list(A); F = np.concatenate([E * 28, np.eye(14, dtype=np.float32)[ty] * 4], 1); I = np.array([ix[k] for k in K]); f = R / "data/attr-batch.json"; B = json.load(open(f))
    cap = {r["id"]: r["cap"] for r in map(json.loads, open(R / "data/images.jsonl", encoding="utf8"))}; cap.update({x["id"]: x["cap"] for x in json.load(open(R / "data/v1.json", encoding="utf8"))["figs"]}); used = {i for v in B.values() for i in v}; rng = np.random.default_rng(5); pick = []
    for a in sys.argv[3:]:
        c, n = a.split("="); n = int(n); y = np.array([c in A[k] for k in K]).astype(int); m = SVC(C=3, gamma="scale", class_weight="balanced", probability=True, random_state=0).fit(F[I], y); J = np.where(np.isin(ty, OK[c]))[0]; J = rng.choice(J, min(6000, len(J)), replace=False); p = m.predict_proba(F[J])[:, 1]
        r = CAP.get(c); bonus = np.array([bool(re.search(r, cap[ids[j]], re.I)) for j in J]) * .35 if r else 0; s = p + bonus; o = [j for j in J[np.argsort(-s)] if ids[j] not in used]; q = o[: n * 5]; q = rng.choice(q, n, replace=False); used |= {ids[j] for j in q}; pick += [ids[j] for j in q]
    rng.shuffle(pick); J = []
    for k in range(0, len(pick), 40): key = f"{tag}-{k // 40}"; B[key] = pick[k:k + 40]; J.append((key, B[key], str(out)))
    json.dump(B, open(f, "w"))
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, J))
    print(len(J), len(pick))
