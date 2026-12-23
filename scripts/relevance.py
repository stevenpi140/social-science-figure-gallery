"""以文字分類器判斷論文是否屬於社會科學，並指定學科。正例為社科專業期刊，反例為生醫／自然科學期刊。輸出 data/selected.jsonl"""
import json, re, urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
from candidates import DATA, clean, js
MIX = {"PNAS Nexus", "Ambio", "Communications Psychology", "Cognitive Research: Principles and Implications", "Nature Human Behaviour", "Nature human behaviour", "Humanities & Social Sciences Communications", "Environmental Research Letters", "Climatic Change", "Sustainability Science",
       "Applied Network Science", "Scientometrics", "SSM - Population Health", "Frontiers in Sociology", "European Journal of Ageing", "EPJ Data Science", "Evolutionary Human Sciences", "PLOS ONE", "Scientific reports", "Nature Communications", "Science Advances", "Science advances",
       "Proceedings of the National Academy of Sciences of the United States of America", "Royal Society open science", "Psychological Science", "International Journal of Psychology", "Social Studies of Science", "Minerva", "Computers in Human Behavior", "Journal of Business Ethics", "Higher Education", "Food Policy", "Cities", "Quality & Quantity"}
HEALTH = re.compile(r"clinical|patient|disease|cancer|diabet|hyperten|obes|breastfe|HIV|malaria|tubercul|vaccin|matern|contracept|pregnan|nurs(e|ing)|hospital|mortality|smok|tobacco|alcohol|dement|depress|suicid|surg|sleep|nutrition|stunting|malnutrition|health ?care|medical|medicine|physical activity|autis|breast|epidemiolog|prevalence|frail|bereavement|concussion|gambling|brain|neural|genom", re.I)
f = DATA / "negatives.json"
if not f.exists():
    J = ["eLife", "BMC biology", "The Journal of neuroscience", "Cell reports", "BMC cancer", "Ecology and evolution", "Brain sciences", "Water", "Frontiers in neuroscience", "BMC infectious diseases", "Global change biology", "Science of the total environment", "Sensors", "Animals", "Trials", "BMC psychiatry", "Attention, perception & psychophysics", "Nutrients"]
    def neg(j): return [clean(w.get("title")) + " " + clean(w.get("abstractText"))[:1500] for w in js("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode({"query": f'JOURNAL:"{j}" AND FIRST_PDATE:[2018-01-01 TO 2026-12-31] AND IN_EPMC:y', "format": "json", "pageSize": 350, "resultType": "core"}))["resultList"]["result"]]
    with ThreadPoolExecutor(9) as ex: N = [t for l in ex.map(neg, J) for t in l]
    f.write_text(json.dumps(N, ensure_ascii=False), "utf8")
N = json.loads(f.read_text("utf8"))
C = [json.loads(l) for l in open(DATA / "candidates.jsonl", encoding="utf8")]; C = [c for c in C if len(c["abstract"]) > 120]
K = [json.loads(l) for l in open(DATA / "candidates-cup.jsonl", encoding="utf8")]; K = [c for c in K if len(c["abstract"]) > 120]
T = [c["title"] + " " + c["abstract"] for c in C]; sp = [i for i, c in enumerate(C) if c["jn"] not in MIX]
V = TfidfVectorizer(sublinear_tf=True, min_df=3, ngram_range=(1, 2), max_features=120000, stop_words="english")
TK = [c["title"] + " " + c["abstract"] for c in K]
X = V.fit_transform([T[i] for i in sp] + TK + N); y = np.r_[np.ones(len(sp) + len(K)), np.zeros(len(N))]
m = LogisticRegression(C=8, class_weight="balanced", max_iter=400); cv = cross_val_predict(m, X, y, cv=4)
print("正例", len(sp) + len(K), "反例", len(N), "交叉驗證：召回", round((cv[y == 1] == 1).mean(), 3), "誤收", round((cv[y == 0] == 1).mean(), 3))
A = V.transform(T); s = m.fit(X, y).predict_proba(A)[:, 1]
d = LogisticRegression(C=8, class_weight="balanced", max_iter=400).fit(X[: len(sp) + len(K)], [C[i]["disc"] for i in sp] + [c["disc"] for c in K]); D = d.predict(A)
out = []
for i, c in enumerate(C):
    c["soc"] = round(float(s[i]), 3)
    if c["jn"] in MIX: c["disc"] = str(D[i])
    if c["jn"] not in MIX or (s[i] >= .8 and not HEALTH.search(c["title"])): out.append(c)
(DATA / "selected.jsonl").write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in out), "utf8")
print("入選", len(out), Counter(c["disc"] for c in out)); print(Counter(c["jn"] for c in out if c["jn"] in MIX))
import random; random.seed(3); g = [c for c in C if c["jn"] in MIX]
for lo, hi in ((.8, .87), (.87, .94), (.94, 1.01)):
    b = [c for c in g if lo <= c["soc"] < hi]; print(f"\n## {lo}-{hi} n={len(b)}"); [print("  ", c["soc"], c["disc"], c["title"][:105]) for c in random.sample(b, 9)]
