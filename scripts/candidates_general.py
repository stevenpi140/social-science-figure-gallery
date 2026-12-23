"""綜合期刊的社科論文：PLOS ONE 用官方主題分類，其他用 Europe PMC 的標題／摘要詞彙。併入 data/candidates.jsonl"""
import json, re, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from candidates import DATA, SKIP, clean, js
EP = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
def conv(w, jn, d):
    t = clean(w.get("title")).rstrip(".")
    if not w.get("pmcid") or not w.get("doi") or not w.get("authorList") or SKIP.search(t): return None
    y, m = w["firstPublicationDate"].split("-")[:2]
    return dict(jn=jn, src="pmc", pmcid=w["pmcid"], doi=w["doi"].lower(), title=t, year=int(y), month=int(m), disc=d, cites=w.get("citedByCount", 0), abstract=clean(w.get("abstractText"))[:1500],
        authors=[clean(f"{a.get('firstName','')} {a.get('lastName','')}") or clean(a.get("collectiveName", "")) for a in w["authorList"]["author"]][:40])
def search(q, jn, d, cap, sort="CITED desc"):
    out, cur = [], "*"
    while len(out) < cap:
        r = js(EP + urllib.parse.urlencode({"query": q, "format": "json", "pageSize": 500, "resultType": "core", "cursorMark": cur, "sort": sort})); L = r["resultList"]["result"]
        out += [p for p in (conv(w, jn, d) for w in L) if p]; nxt = r.get("nextCursorMark")
        if len(L) < 500 or not nxt or nxt == cur: break
        cur = nxt
    return out[:cap]
TERMS = {
 "polisci": ["voters", "elections", "partisan", "political polarization", "democracy", "political parties", "political ideology", "voting behavior", "armed conflict", "populism", "legislators", "public opinion", "government policy", "immigration attitudes"],
 "econ": ["economic inequality", "labor market", "economic growth", "wages", "income inequality", "poverty", "public goods game", "economic games", "cash transfer", "GDP", "household income", "unemployment", "housing prices", "trade"],
 "soc": ["social mobility", "segregation", "gender gap", "racial disparities", "social networks", "demographic", "fertility rates", "migration", "marriage", "crime", "policing", "educational attainment", "gender inequality", "urban population", "gender bias", "scientific careers", "neighborhoods"],
 "psych": ["social norms", "cooperation", "prosocial", "moral judgment", "trust", "stereotypes", "prejudice", "conspiracy", "cultural evolution", "intergroup", "nudges", "well-being"],
 "comm": ["misinformation", "social media", "Twitter", "news media", "online communities", "science communication", "fake news", "large language models", "collective attention"]}
GEN = {"Nature Communications": 900, "Proceedings of the National Academy of Sciences of the United States of America": 900, "Science advances": 700, "Royal Society open science": 800, "Scientific reports": 900}
def main():
    jobs = []
    for jn, cap in GEN.items():
        for d, ts in TERMS.items():
            for i in range(0, len(ts), 7):
                kw = " OR ".join(f'TITLE:"{t}"' for t in ts[i:i + 7])
                jobs.append((jn, d, f'JOURNAL:"{jn}" AND LICENSE:"cc by" AND IN_EPMC:y AND FIRST_PDATE:[2018-01-01 TO 2026-12-31] AND ({kw})', 300))
    plos = {}
    def psub(a):
        s, d, start = a
        q = urllib.parse.urlencode({"q": f'subject:"{s}" AND publication_date:[2018-01-01T00:00:00Z TO *] AND article_type:"Research Article" AND doc_type:full AND journal:"PLOS ONE"', "rows": 500, "start": start, "wt": "json", "fl": "id", "sort": "alm_scopusCiteCount desc"})
        return [(x["id"].lower(), d) for x in js("https://api.plos.org/search?" + q)["response"]["docs"]]
    PS = [(s, d, st) for s, d, n in (("Political science", "polisci", 3), ("Economics", "econ", 2), ("Sociology", "soc", 3), ("Communications", "comm", 1), ("Demography", "soc", 1), ("Social psychology", "psych", 1)) for st in range(0, n * 500, 500)]
    with ThreadPoolExecutor(4) as ex:
        for l in ex.map(lambda a: safe(psub, a), PS):
            for i, d in l: plos.setdefault(i, d)
    L = list(plos); print("PLOS", len(L), flush=True)
    def pb(c):
        r = js(EP + urllib.parse.urlencode({"query": "(" + " OR ".join(f'DOI:"{x}"' for x in c) + ") AND IN_EPMC:y", "format": "json", "pageSize": 100, "resultType": "core"}))["resultList"]["result"]
        return [p for p in (conv(w, "PLOS ONE", plos.get((w.get("doi") or "").lower(), "soc")) for w in r) if p]
    with ThreadPoolExecutor(10) as ex:
        A = [p for l in ex.map(lambda j: safe(lambda x: search(x[2], x[0], x[1], x[3]), j), jobs) for p in l]; print("綜合", len(A), flush=True)
        B = [p for l in ex.map(lambda c: safe(pb, c), [L[i:i + 50] for i in range(0, len(L), 50)]) for p in l]; print("PLOS 有全文", len(B), flush=True)
    have = {p["doi"]: p for p in map(json.loads, open(DATA / "candidates.jsonl", encoding="utf8"))}
    for p in A + B: have.setdefault(p["doi"], p)
    (DATA / "candidates.jsonl").write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in have.values()), "utf8")
    from collections import Counter; print(len(have), Counter(p["jn"] for p in A + B), Counter(p["disc"] for p in have.values()))
def safe(f, a):
    try: return f(a)
    except Exception as e: print("失敗", str(a)[:90], repr(e)[:90]); return []
if __name__ == "__main__": main()
