"""建立候選論文清單（全部 CC BY）。輸出 data/candidates.jsonl
  special：社科專業期刊，經 Europe PMC 取得全部論文；general：綜合期刊，只收 OpenAlex 主題屬社會科學者；cup：Cambridge Core 期刊。"""
import html, json, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
DATA = Path(__file__).resolve().parent.parent / "data"
UA = {"User-Agent": "SocialScienceFigureGallery/0.2"}
SUB = {"3312": "soc", "3320": "polisci", "3315": "comm", "3317": "soc", "3303": "policy", "3321": "policy", "3305": "soc", "3304": "soc", "3316": "soc", "3318": "soc", "3308": "polisci",
       "2002": "econ", "2000": "econ", "2003": "econ", "1403": "econ", "1405": "econ", "1406": "econ", "1407": "econ", "1408": "econ", "3207": "psych"}
SKIP = re.compile(r"erratum|corrigend|correction|retract|front matter|back matter|book review|editorial|in memoriam|obituary", re.I)
def clean(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()
def js(u, n=5):
    for t in range(n):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception as e: err = e; time.sleep(3 * (t + 1))
    raise err
def epmc(d, name):
    out, cur = [], "*"
    while True:
        r = js("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode({"query": f'JOURNAL:"{name}" AND FIRST_PDATE:[2015-01-01 TO 2026-12-31] AND LICENSE:"cc by" AND IN_EPMC:y', "format": "json", "pageSize": 500, "resultType": "core", "cursorMark": cur}))
        for w in r["resultList"]["result"]:
            t = clean(w.get("title")).rstrip(".")
            if not w.get("pmcid") or not w.get("doi") or not w.get("authorList") or SKIP.search(t): continue
            y, m = w["firstPublicationDate"].split("-")[:2]
            out.append(dict(jn=name, src="pmc", pmcid=w["pmcid"], doi=w["doi"].lower(), title=t, year=int(y), month=int(m), disc=d, cites=w.get("citedByCount", 0), abstract=clean(w.get("abstractText"))[:1500],
                authors=[clean(f"{a.get('firstName','')} {a.get('lastName','')}") or clean(a.get("collectiveName", "")) for a in w["authorList"]["author"]][:40]))
        nxt = r.get("nextCursorMark")
        if len(r["resultList"]["result"]) < 500 or not nxt or nxt == cur: return out
        cur = nxt
SEL = "doi,title,publication_date,authorships,cited_by_count,abstract_inverted_index,ids,primary_topic,primary_location"
def openalex(flt, src, cap, sort="cited_by_count:desc", one_page=False):
    out, cur = [], "*"
    while cur and len(out) < cap:
        r = js("https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": flt, "per-page": 200, "cursor": cur, "sort": sort, "select": SEL}))
        for w in r["results"]:
            doi, t, pm = (w["doi"] or "").replace("https://doi.org/", "").lower(), clean(w["title"]), re.search(r"(\d+)/?$", w["ids"].get("pmcid") or "")
            if not doi or not t or SKIP.search(t) or not w["authorships"] or (src == "pmc" and not pm): continue
            sub = ((w["primary_topic"] or {}).get("subfield") or {}).get("id", "").split("/")[-1]
            words = sorted((i, k) for k, v in (w["abstract_inverted_index"] or {}).items() for i in v)
            y, m = w["publication_date"].split("-")[:2]
            out.append(dict(jn=w["primary_location"]["source"]["display_name"], src=src, pmcid=pm and "PMC" + pm.group(1), doi=doi, title=t, year=int(y), month=int(m), disc=SUB.get(sub, "soc"), cites=w["cited_by_count"], sub=sub,
                abstract=clean(" ".join(k for _, k in words))[:1500], authors=[a["author"]["display_name"] for a in w["authorships"]][:40]))
        cur = r["meta"].get("next_cursor") if r["results"] and not one_page else None
    return out[:cap]
def main():
    counts = json.load(open(DATA / "epmc-counts.json", encoding="utf8")); jobs = []
    NOT = {"Journal of Urban Health", "Sociology of Health & Illness", "Palgrave Communications", "Humanities and Social Sciences Communications"}
    seen = set()
    for d, n, k, *_ in counts:
        if k > 0 and n not in seen and n not in NOT: seen.add(n); jobs.append((f"epmc {n}", lambda d=d, n=n: epmc(d, n)))
    jobs.append(("epmc NHB2", lambda: epmc("psych", "Nature human behaviour")))
    core = "|".join(s for s in SUB if s != "3304"); base = "best_oa_location.license:cc-by,type:article,"
    src = json.load(open(DATA / "survey.json", encoding="utf8")); ids = {x["key_display_name"]: x["key"].split("/")[-1] for v in src.values() for x in v["group_by"]}
    for n, cap in {"Nature Communications": 900, "Proceedings of the National Academy of Sciences": 900, "Science Advances": 600, "Royal Society Open Science": 700, "PLoS ONE": 2600, "Scientific Reports": 900}.items():
        jobs.append((f"oa {n}", lambda n=n, cap=cap: openalex(base + f"from_publication_date:2018-01-01,has_pmcid:true,primary_location.source.id:{ids[n]},primary_topic.subfield.id:{core}", "pmc", cap)))
    out, t = {}, time.time()
    with ThreadPoolExecutor(8) as ex:
        for (k, _), r in zip(jobs, ex.map(lambda j: safe(j), jobs)):
            for p in r: out.setdefault(p["doi"], p)
    (DATA / "candidates.jsonl").write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in out.values()), "utf8")
    print("候選", len(out), f"{time.time()-t:.0f}s"); from collections import Counter
    print(Counter(p["jn"] for p in out.values()).most_common(30)); print(Counter(p["disc"] for p in out.values()))
def safe(j):
    try: return j[1]()
    except Exception as e: print("失敗", j[0], repr(e)[:100]); return []
if __name__ == "__main__": main()
