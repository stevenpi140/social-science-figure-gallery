"""用 DataCite 核對 Dataverse／Zenodo／OSF DOI 的資料集標題、作者是否與論文相符；不符或查無者寫入 data/repl_drop.json"""
import json, re, urllib.parse; from concurrent.futures import ThreadPoolExecutor
from candidates import DATA, clean, js; from images import rows
P = {p["doi"]: p for f in ("candidates-cup.jsonl", "selected.jsonl") for p in rows(f)}
L = {h["doi"]: h["repl"] for f in ("cup.jsonl", "pmc.jsonl") for h in rows(f) if h.get("repl") and h["figs"] and h["doi"] in P}; D = {d: u[16:].lower() for d, u in L.items() if u.startswith("https://doi.org/10.")}
C = json.load(open(DATA / "datacite.json", encoding="utf8")) if (DATA / "datacite.json").exists() else {}
def q(c):
    try: r = js("https://api.datacite.org/dois?" + urllib.parse.urlencode({"query": "doi:(" + " OR ".join(f'"{x}"' for x in c) + ")", "page[size]": 100, "fields[dois]": "doi,titles,creators"}), 3)["data"]
    except Exception as e: print("失敗", repr(e)[:80]); return {}
    o = {x: None for x in c}; o.update({x["attributes"]["doi"].lower(): [x["attributes"]["titles"][0]["title"] if x["attributes"]["titles"] else "", [a.get("name", "") for a in x["attributes"]["creators"]][:30]] for x in r}); return o
todo = sorted({x for x in D.values() if x not in C})
with ThreadPoolExecutor(4) as ex: [C.update(r) for r in ex.map(q, [todo[i:i + 40] for i in range(0, len(todo), 40)])]
json.dump(C, open(DATA / "datacite.json", "w", encoding="utf8"), ensure_ascii=False)
W = lambda s: set(re.findall(r"[a-z]{4,}", s.lower())) - {"data", "replication", "from", "with", "that", "this", "code", "material", "materials"}
last = lambda n: re.split(r"[\s,]+", clean(n).lower())
drop, miss = {}, 0
for d, x in D.items():
    c = C.get(x)
    if x in C and c is None: drop[d] = "查無"; continue
    if not c: miss += 1; continue
    a, b = W(P[d]["title"]), W(c[0]); sim = len(a & b) / max(1, min(len(a), len(b))); au = {n.split()[-1].lower() for n in P[d]["authors"] if n.split()}; same = any(w in au for n in c[1] for w in last(n))
    if sim < .35 and not same: drop[d] = c[0][:90]
json.dump(sorted(drop), open(DATA / "repl_drop.json", "w")); from collections import Counter
print("連結", len(L), "可核對 DOI", len(D), "未查到狀態", miss, "移除", len(drop), Counter(v == "查無" for v in drop.values()), Counter(re.sub(r"https://(doi.org/10\.\d+|[^/]+).*", r"\1", u) for u in L.values()))
for d, v in list(drop.items())[:14]: print("  ", P[d]["title"][:70], "→", v)
