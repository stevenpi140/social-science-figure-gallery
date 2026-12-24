"""整合畫法、版面特徵、主題、地區、字級等，輸出 assets/x/meta.js（篩選用）、vec.bin（影像向量）、top.bin（主題向量）、voc.json（語意搜尋詞彙）。
畫法＝圖說規則（taxo.py）∪ 看圖分類（layouts.py，只收交叉驗證準確率達 85% 的類別）。"""
import base64, json, re, sys, numpy as np
from collections import Counter
from pathlib import Path
import taxo; from attrs import cap; from vectors import R
TY = ["framework", "design", "formal", "coef", "margins", "trend", "compare", "dist", "scatter", "share", "map", "matrix", "network", "multi"]; X = R / "assets/x"
MERGE = dict(colstack="stackbar", areastack="stackarea", interlines="interaction"); ATTR = {"vertcoef": None, "labelscatter": "t"}; SKIP = {"workflow", "stimuli"}
AT = "hgbentvdpfskm"                                            # 版面特徵位元順序，之後接 c（圖說交代區間）、N（圖說交代樣本數）
b64 = lambda a: base64.b64encode(a.tobytes()).decode()
if __name__ == "__main__":
    D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); C = cap(); ids = [f[1] for f in D["figs"]]; ab = {}
    for f in ("selected.jsonl", "candidates-cup.jsonl"):
        for l in open(R / "data" / f, encoding="utf8"): r = json.loads(l); ab[r["doi"]] = r.get("abstract") or ""
    text = [p[0] + ". " + ab.get(p[7], "") for p in D["papers"]]; lay = json.load(open(R / "cache/x/layouts.json")); at = json.load(open(R / "cache/x/attrs.json")); ms = json.load(open(R / "cache/x/measure.json")); bg = json.load(open(R / "cache/x/bg.json"))
    L = {}; [L.setdefault(i, set()).add(MERGE.get(t, t)) for t, v in lay.items() if t not in ATTR for i in v]; extra = {k: set() for k in AT}; [extra[a].update(lay.get(t, [])) for t, a in ATTR.items() if a]; vert = set(lay.get("vertcoef", []))
    techs = [t[0] for t in taxo.TECH] + ["stackbar", "stackarea", "pie", "choropleth", "pathdiagram"]; ix = {t: i for i, t in enumerate(techs)}; F, A, src = [], np.zeros(len(ids), "<u2"), Counter()
    for n, (f, i) in enumerate(zip(D["figs"], ids)):
        c, ty, T = C[i], TY[f[4]], text[f[2]]; k = [a for a, b, s, d in taxo.TECH if (s is None or ty in s) and (b.search(c) or (d and ty in ("coef", "margins", "compare") and d.search(T)))]
        k = [a for a in k if not (a == "raneff" and "forest" in k) and not (a == "consort" and "prisma" in k) and not (a == "workflow" and ("prisma" in k or "consort" in k))]; g = {a for a in L.get(i, set()) if not (a == "stackarea" and "sankey" in k) and not (a == "density" and re.search(r"population density|density of", c, re.I))}; src["規則"] += len(k); src["看圖"] += len(g - set(k)); k = sorted(set(k) | g, key=lambda t: ix[t]); F.append([ix[t] for t in k])
        for b, a in enumerate(AT): A[n] |= (i in at.get(a, {}) or i in extra[a]) << b
        if i in vert: A[n] &= ~1 & 0xffff
        A[n] |= bool(taxo.CI.search(c)) << 13; A[n] |= bool(taxo.SAMPLE.search(c)) << 14
    topics, regions = [t for t, _ in taxo.TOPIC], [t for t, _ in taxo.REGION]; tp = [[j for j, (_, r) in enumerate(taxo.TOPIC) if r.search(t)] for t in text]
    def rank(t, js):                                             # 主題太多時留標題命中或出現次數最多的 5 個
        if len(js) <= 5: return js
        ti = t.split(". ")[0]; return sorted(sorted(js, key=lambda j: -(9 * bool(taxo.TOPIC[j][1].search(ti)) + len(taxo.TOPIC[j][1].findall(t))))[:5])
    tp = [rank(t, j) for t, j in zip(text, tp)]; rg = [[j for j, (_, r) in enumerate(taxo.REGION) if r.search(t)] for t in text]; eu = regions.index("europe"); rg = [[j for j in l if j != eu or len(l) <= 2] for l in rg]
    pt = np.array([min(255, round(ms[i][0] * 8.5 * 28.35 / .7 * 10)) for i in ids], np.uint8); de = np.array([ms[i][1] for i in ids]); lv = np.digitize(de, np.percentile(de, [33, 75])).astype(np.uint8); bits = (lv | np.array(bg, np.uint8) << 2).astype(np.uint8)
    X.mkdir(exist_ok=True); j = lambda l: ";".join(",".join(map(str, x)) for x in l)
    (X / "meta.js").write_text("window.XM=" + json.dumps(dict(tech=techs, topic=topics, region=regions, ft=j(F), tp=j(tp), rg=j(rg), at=b64(A), pt=b64(pt), bits=b64(bits)), separators=(",", ":")) + ";", "utf8")
    V = np.load(R / "cache/x/vec.npz")["P"][:, :64]; V = V / np.linalg.norm(V, axis=1, keepdims=True); np.clip(np.round(V * 200), -127, 127).astype(np.int8).tofile(X / "vec.bin")
    d = np.load(R / "cache/x/lsa.npz"); Z = d["Z"][:, :64]; Z = Z / np.linalg.norm(Z, axis=1, keepdims=True); np.clip(np.round(Z * 160), -127, 127).astype(np.int8).tofile(X / "top.bin")
    voc, df, W = d["voc"], d["df"], d["T"][:, :64] * d["idf"][:, None]; keep = np.array([n >= (8 if " " not in w else 14) for w, n in zip(voc, df)]); voc, W = voc[keep], W[keep]; mx = np.abs(W).max(1); Q = np.round(W / mx[:, None] * 127).astype(np.int8); Q.tofile(X / "voc.bin")
    (X / "voc.json").write_text(json.dumps(dict(w="|".join(voc.tolist()), s=b64((mx / mx.max() * 65535).astype("<u2"))), ensure_ascii=False, separators=(",", ":")), "utf8"); json.dump(dict(techs=techs, F=F, A=A.tolist()), open(R / "cache/x/tags.json", "w"))
    n = Counter(techs[t] for l in F for t in l); print("有畫法標籤", sum(bool(l) for l in F), "/", len(F), dict(src)); print(n.most_common()); print("特徵", {a: int((A >> b & 1).sum()) for b, a in enumerate(AT + "cN")}); print("詞彙", len(voc), {p.name: round(p.stat().st_size / 1e3) for p in X.glob("*.*")})
