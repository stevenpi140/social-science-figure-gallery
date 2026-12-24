"""彙整資料，輸出 assets/data.js（精簡索引）、assets/detail/*.js（圖說、作者、原圖網址）、api/*.json、llms.txt。
用法：python -X utf8 scripts/build.py [網站網址]"""
import hashlib, json, re, shutil, sys
from collections import Counter, defaultdict
from datetime import date
import numpy as np
from pathlib import Path
from images import DESIGN, rows
ROOT = Path(__file__).resolve().parent.parent; DATA = ROOT / "data"; BASE = sys.argv[1].rstrip("/") + "/" if len(sys.argv) > 1 else ""; CHUNK = 250; MINCONF = .6
load = lambda f, d=None: json.load(open(DATA / f, encoding="utf8")) if (DATA / f).exists() else d
TYPES = dict(F="framework", D="design", S="formal", C="coef", M="margins", T="trend", B="compare", H="dist", R="scatter", P="share", G="map", X="matrix", N="network", Z="multi", Q="multi")
ORDER = ["framework", "design", "formal", "coef", "margins", "trend", "compare", "dist", "scatter", "share", "map", "matrix", "network", "multi"]; FAM = ["blue", "red", "amber", "green", "purple", "gray"]
CANON = {"Scientific reports": "Scientific Reports", "Science advances": "Science Advances", "Nature human behaviour": "Nature Human Behaviour", "PLoS ONE": "PLOS ONE", "Royal Society open science": "Royal Society Open Science", "Palgrave Communications": "Humanities & Social Sciences Communications",
         "Proceedings of the National Academy of Sciences of the United States of America": "PNAS", "Proceedings of the National Academy of Sciences": "PNAS", "Italian Political Science Review/Rivista Italiana di Scienza Politica": "Italian Political Science Review", "VOLUNTAS: International Journal of Voluntary and Nonprofit Organizations": "Voluntas", "Journal of Behavioural Public Policy": "Behavioural Public Policy", "Humanities and Social Sciences Communications": "Humanities & Social Sciences Communications", "The Journal of Race Ethnicity and Politics": "Journal of Race, Ethnicity, and Politics"}
FLAG = {"American Political Science Review", "British Journal of Political Science", "International Organization", "World Politics", "American Journal of Political Science", "The Journal of Economic History", "The Quarterly Journal of Economics", "The Economic Journal", "Econometrica", "Journal of the European Economic Association", "Journal of Public Economics", "Journal of Development Economics",
        "Journal of Financial and Quantitative Analysis", "American Sociological Review", "Social Forces", "Demography", "Population and Development Review", "Psychological Science", "Journal of Personality and Social Psychology", "Public Opinion Quarterly", "Comparative Political Studies", "Journal of Policy Analysis and Management", "Public Administration Review", "Journal of Communication", "Political Communication", "Research Policy", "European Economic Review", "Criminology"}
GENERAL = {"PLOS ONE", "Scientific Reports", "Nature Communications", "Science Advances", "PNAS", "PNAS Nexus", "Royal Society Open Science", "Nature Human Behaviour", "Nature", "Science", "Humanities & Social Sciences Communications", "Ambio", "Sustainability Science", "Environmental Research Letters", "Climatic Change", "Global Environmental Change", "Global Sustainability"}
METHODS = [
 ("experiment", r"conjoint|survey experiment|vignette|randomi[sz]ed|randomly assign|field experiment|lab(oratory)? experiment|online experiment|we conduct(ed)? (an|two|three|four) (preregistered |pre-registered )?experiment|\bRCT\b|list experiment|\bexperiments?\b|megastudy"),
 ("causal", r"difference.in.differences|diff-in-diff|event.study|regression discontinuity|instrumental variable|synthetic control|natural experiment|quasi.experiment|staggered|two-way fixed"),
 ("survey", r"\bsurveys?\b|panel data|respondents|public opinion|longitudinal|cohort|census|questionnaire|barometer"),
 ("text", r"text analysis|text-as-data|machine learning|large language model|\bLLMs?\b|natural language|topic model|word embedding|deep learning|classifier|computational|tweets|twitter|social media data|GPT"),
 ("network", r"network analysis|social network|network structure|bipartite|centrality|homophily"),
 ("formal", r"formal model|game.theor|agent.based|simulation|equilibrium|evolutionary (dynamics|game)|we model|microsimulation"),
 ("meta", r"meta-analy|systematic review|scoping review"),
 ("history", r"historical (data|record|evidence|census|sources?)|archiv|nineteenth|19th|eighteenth|medieval|\b1[6-8]\d\ds?\b|\b19[0-4]\ds?\b")]
lin = lambda h: np.where((c := np.array([int(h[i:i+2], 16) for i in (1, 3, 5)]) / 255) <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
XYZ = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]); WH = np.array([.9505, 1, 1.089])
def lab(l): x = XYZ @ np.clip(l, 0, 1) / WH; f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116); return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])
# Machado et al. (2009) 完全型 protan / deutan 矩陣，作用於線性 RGB
CVD = [np.array([[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]]), np.array([[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]])]
def safe(pal):
    if len(pal) < 2: return True, True
    l = [lin(h) for h in pal]; pr = [(i, j) for i in range(len(l)) for j in range(i)]; ok = True
    for M in CVD: a = [lab(M @ x) for x in l]; ok = ok and all(np.linalg.norm(a[i] - a[j]) >= 15 for i, j in pr)
    L = [lab(x)[0] for x in l]; return bool(ok), all(abs(L[i] - L[j]) >= 10 for i, j in pr)
def family(pal, mono):
    if mono: return "gray"
    n = Counter()
    for w, h in zip((5, 4, 3, 2, 1), pal):
        _, a, b = lab(lin(h)); c = np.hypot(a, b); t = np.degrees(np.arctan2(b, a)) % 360
        if c >= 12: n["red" if t < 48 or t >= 345 else "amber" if t < 100 else "green" if t < 195 else "blue" if t < 300 else "purple"] += w
    return n.most_common(1)[0][0] if n else "gray"
slug = lambda n: re.sub(r"[^a-z0-9]+", "-", re.sub(r"^the ", "", n.lower())).strip("-")

v1 = load("v1.json"); META = {p["doi"]: p for f in ("candidates-cup.jsonl", "selected.jsonl") for p in rows(f)}; RE = {h["doi"]: h.get("repl") for f in ("cup.jsonl", "pmc.jsonl") for h in rows(f)}
labels, pred = load("labels.json", {}), load("pred.json", {}); DROP = set(v1["drop"]) | set(load("repl_drop.json", [])); OFF = set(load("off_topic.json", []))
P, F = {}, defaultdict(list)
def paper(p, r): return dict(t=p["title"] if "title" in p else p["t"], jn=CANON.get(p["jn"], p["jn"]), y=p.get("year", p.get("y")), m=p.get("month", p.get("m")), a=p.get("authors", p.get("a")), doi=p["doi"], pmc=p.get("pmcid", p.get("pmc")), c=p.get("cites", p.get("c")) or 0, r=None if p["doi"] in DROP else r, d=p.get("disc", p.get("d")), ab=p.get("abstract", ""), na=p.get("na"))
for p in v1["papers"]: P[p["doi"]] = dict(paper(p, p["r"]), me=p["me"])
for f in v1["figs"]: F[f["doi"]].append(dict(f, sec=TYPES[f["code"]], seen=True))
skip = Counter(); have = {(f["doi"], f["n"]) for f in v1["figs"]}
for f in rows("images.jsonl"):
    if "bad" in f or f["doi"] in OFF or (f["doi"], f["n"]) in have: continue
    have.add((f["doi"], f["n"])); p = META.get(f["doi"]); c = labels.get(f["id"]); q = pred.get(f["id"])
    if not p or not (c or q): skip["缺資料"] += 1; continue
    if (c or q[0]) == "-": skip["非圖表"] += 1; continue
    if not c and q[1] < MINCONF: skip["信心不足"] += 1; continue
    if "S2513843X" in f["url"] and "pmc-oa" in f["url"] and re.search(r"\(a\)|\(b\)", f["cap"]): skip["來源圖檔損壞"] += 1; continue   # PMC 收錄的 Evolutionary Human Sciences 多格圖被編號遮住
    if f["doi"] in P and len(F[f["doi"]]) >= 4: continue
    if f["doi"] not in P: P[f["doi"]] = paper(p, RE.get(f["doi"]))
    F[f["doi"]].append(dict(f, sid=hashlib.sha1(f["id"].encode()).hexdigest()[:8], sec=TYPES[c or q[0]], seen=bool(c)))
P = [P[d] for d in P if F[d]]; J = {}
for p in P:
    k = p["j"] = slug(p["jn"]); J.setdefault(k, dict(n=p["jn"], tier="general" if p["jn"] in GENERAL else "flagship" if p["jn"] in FLAG else "field", ds=Counter())); J[k]["ds"][p["d"]] += 1
    if "me" not in p: x = p["t"] + " " + p["ab"]; p["me"] = [m for m, r in METHODS if re.search(r, x, re.I)]
JO = {k: dict(n=v["n"], tier=v["tier"], d="general" if v["tier"] == "general" else v["ds"].most_common(1)[0][0]) for k, v in sorted(J.items())}
P.sort(key=lambda p: (-p["y"], -(p["m"] or 0), p["doi"])); assert len({f["sid"] for l in F.values() for f in l}) == sum(map(len, F.values()))
figs, det, api = [], [], defaultdict(list); shutil.rmtree(ROOT / "assets/detail", ignore_errors=True); (ROOT / "assets/detail").mkdir(parents=True); S3 = "https://pmc-oa-opendata.s3.amazonaws.com/"
flat = []
for i, p in enumerate(P):
    p["a"] = [a for a in p["a"] if a][:12] or ["Anonymous"]; na = p["na"] or len(META.get(p["doi"], {}).get("authors", p["a"])); p["na"] = max(na, len(p["a"])); fs = sorted(F[p["doi"]], key=lambda f: (int(re.match(r"\d+", f["n"]).group()), f["n"])); L = []
    for f in fs:
        cb, gr = safe(f["pal"]); cb = cb or f["mono"]; cap = f["cap"] if len(f["cap"]) <= 700 else f["cap"][:700].rsplit(" ", 1)[0] + " …"; fam = family(f["pal"], f["mono"])
        figs.append([f["sid"], f["id"], i, f["n"], ORDER.index(f["sec"]), f["w"], f["h"], "".join(c[1:] for c in f["pal"]), FAM.index(fam), cb | gr << 1 | f["seen"] << 2]); L.append([cap, f["url"].replace(S3, "~")]); flat.append((f, p, cb, gr, cap, fam))
    det.append((p["a"], L))
for n in range(0, len(P), CHUNK):
    c = det[n:n + CHUNK]; (ROOT / f"assets/detail/{n // CHUNK:02d}.js").write_text(f"(window.DETAIL??={{}})[{n // CHUNK}]=" + json.dumps(dict(a=[a for a, _ in c], f=[l for _, l in c]), ensure_ascii=False, separators=(",", ":")) + ";", "utf8")
ev = load("eval.json", {}); hand = sum(f["seen"] for f, *_ in flat); N, acc = len(flat), ev.get("acc")
how = [f"{hand:,} 張圖由 AI 模型逐張看圖標註，其餘 {N - hand:,} 張由分類器依圖片與圖說自動判定。" + (f"另外抽查 {ev['n']} 張自動判定的圖，圖型正確率約 {acc:.0%}。" if acc else "") + (f"逐張標註的圖中，分類器原本沒把握的那批隨機重看 {ev['re_n']} 張，前後兩次判定一致的約 {ev['re_acc']:.0%}，不一致的多是介於兩種圖型之間的圖。" if ev.get("re_acc") else "") + "研究方法依標題與摘要的關鍵字判定，學科由文字分類器判定。複製資料連結取自論文中說明資料或程式可取得的段落，少數可能指向作者使用的其他資料集。色盲與黑白可分度由圖中最多五個主色自動估算，只能當初步參考。",
       f"An AI model labelled {hand:,} figures one by one; a classifier assigned the other {N - hand:,} from the image and caption." + (f" In a separate check of {ev['n']} automatic labels, about {acc:.0%} were right." if acc else "") + (f" Among figures the classifier was unsure about, a second look at {ev['re_n']} random ones gave the same type {ev['re_acc']:.0%} of the time; most differences were borderline cases." if ev.get("re_acc") else "") + " Methods come from keywords in titles and abstracts, disciplines from a text classifier. Replication links are taken from passages about data or code availability; a few may point to other datasets the authors used. Colour-blind and greyscale flags are automatic estimates from up to five main colours; treat them as a first check."]
fmt = lambda p: [p["t"], p["j"], p["d"], p["y"], p["m"], "|".join(p["a"][:2 if p["na"] <= 2 else 1]), p["na"], p["doi"], int(p["pmc"][3:]) if p["pmc"] else 0, p["c"], p["r"] or 0, ",".join(p["me"])]
js = "window.DATA=" + json.dumps(dict(updated=date.today().isoformat(), chunk=CHUNK, how=how, journals=JO, curated=v1["curated"], papers=[fmt(p) for p in P], figs=figs), ensure_ascii=False, separators=(",", ":")) + ";"
(ROOT / "assets/data.js").write_text(js, "utf8")
A = ROOT / "api"; shutil.rmtree(A, ignore_errors=True); A.mkdir(); g = defaultdict(list)
for f, p, cb, gr, cap, fam in flat: g[f["sec"]].append(dict(id=f["sid"], title=p["t"], journal=p["jn"], discipline=p["d"], methods=p["me"], year=p["y"], cites=p["c"], figure=f"Fig. {f['n']}", caption=cap[:240], palette=f["pal"], colorblind_ok=bool(cb), grayscale_ok=gr, page=f"{BASE}#fig-{f['sid']}", thumb=f"{BASE}img/{f['id']}.webp", image=f["url"], doi="https://doi.org/" + p["doi"], replication=p["r"], type_checked=f["seen"]))
man = {}
for t, l in g.items():
    l.sort(key=lambda r: -r["cites"]); fs = []                      # 引用多的在前，每檔 400 筆，Agent 通常讀第一檔就夠
    for n in range(0, len(l), 400): fn = f"{t}-{n // 400 + 1}.json"; (A / fn).write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in l[n:n + 400]) + "\n]", "utf8"); fs.append(f"{BASE}api/{fn}")
    man[t] = dict(count=len(l), files=fs)
cnt = Counter(f["sec"] for f, *_ in flat); dc = Counter(p["d"] for p in P); jc = Counter(p["jn"] for p in P)
(A / "manifest.json").write_text(json.dumps(dict(updated=date.today().isoformat(), figures=N, papers=len(P), types=man, papers_by_discipline=dc, papers_by_method=Counter(m for p in P for m in p["me"]), papers_by_journal=dict(jc.most_common())), ensure_ascii=False, indent=1), "utf8")
(ROOT / "llms.txt").write_text(f"""# 社科論文圖庫 / Social Science Figure Gallery

> {N} figures from {len(P)} open-access (CC BY) social science papers in {len(JO)} journals, {min(p['y'] for p in P)}–{max(p['y'] for p in P)}. Updated {date.today().isoformat()}. Static JSON, no auth.

## How to use
1. Read {BASE}api/manifest.json for counts and the file list of each chart type.
2. Fetch {BASE}api/{{type}}-1.json first: up to 400 figures, most cited papers first. Continue with -2, -3 … only if you need more.
3. Filter by discipline / methods / colorblind_ok / caption text, then cite the DOI. All images need CC BY attribution.

## Types
concept: framework (theory, DAG), design (study design, flow, stimuli), formal (formal model, simulation)
results: """ + ", ".join(f"{t} ({n})" for t, n in cnt.most_common() if t not in ORDER[:3]) + f"""

## Enums
discipline: polisci, econ, soc, psych, comm, policy
methods: experiment, causal, survey, text, network, formal, meta, history

## Caveats
{how[1]} type_checked is true for figures labelled by looking at the image.
""", "utf8")
print(f"論文 {len(P)} 圖 {N} 期刊 {len(JO)} 逐張標註 {hand}｜data.js {len(js.encode())/1e6:.1f} MB", dict(skip)); print(cnt); print(dc); print(jc.most_common(40)); print("複製資料", sum(bool(p["r"]) for p in P), Counter(p["y"] for p in P), Counter(v["tier"] for v in JO.values()))

(DATA / "site-images.txt").write_text("".join(f"img/{i}.webp\n" for i in sorted({f[1] for f in json.loads((ROOT / "assets/data.js").read_text("utf8")[12:-1])["figs"]})), "utf8", newline="\n")   # 供 git add -f --pathspec-from-file
