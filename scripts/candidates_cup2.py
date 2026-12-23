"""以 Crossref 補齊 Cambridge 主要期刊的 CC BY 論文，併入 data/candidates-cup.jsonl（不需金鑰）。"""
import json, sys, urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from candidates import DATA, SKIP, clean, js
J = [l.split("|") for l in """American Political Science Review|0003-0554|polisci
British Journal of Political Science|0007-1234|polisci
International Organization|0020-8183|polisci
World Politics|0043-8871|polisci
Political Science Research and Methods|2049-8470|polisci
Perspectives on Politics|1537-5927|polisci
European Journal of Political Research|0304-4130|polisci
PS: Political Science & Politics|1049-0965|polisci
Canadian Journal of Political Science|0008-4239|polisci
Latin American Research Review|0023-8791|polisci
Review of International Studies|0260-2105|polisci
European Journal of International Security|2057-5637|polisci
Nationalities Papers|0090-5992|polisci
European Political Science|1680-4333|polisci
Journal of Social Policy|0047-2794|policy
Social Policy and Society|1474-7464|policy
Behavioural Public Policy|2398-063X|policy
Data & Policy|2632-3249|policy
Global Sustainability|2059-4798|policy
VOLUNTAS: International Journal of Voluntary and Nonprofit Organizations|0957-8765|policy
European Journal of Risk Regulation|1867-299X|policy
Experimental Economics|1386-4157|econ
Journal of Institutional Economics|1744-1374|econ
Journal of Financial and Quantitative Analysis|0022-1090|econ
Journal of Agricultural and Applied Economics|1074-0708|econ
Agricultural and Resource Economics Review|1068-2805|econ
Journal of the Economic Science Association|2199-6776|econ
Ageing and Society|0144-686X|soc
Judgment and Decision Making|1930-2975|psych""".split("\n")]
def one(a):
    n, issn, d = a; out = []
    for off in (0, 1000):
        try: r = js(f"https://api.crossref.org/journals/{issn}/works?" + urllib.parse.urlencode({"filter": "from-pub-date:2017-01-01,type:journal-article,has-license:true", "rows": 1000, "offset": off, "sort": "published", "order": "desc", "select": "DOI,title,published,author,license,is-referenced-by-count,abstract"}), 3)["message"]["items"]
        except Exception as e: print("失敗", n, off, repr(e)[:70]); break
        for w in r:
            t = clean((w.get("title") or [""])[0])
            if not t or SKIP.search(t) or not w.get("author") or not any("/licenses/by/" in l["URL"] for l in w.get("license", [])): continue
            y = (w["published"]["date-parts"][0] + [None])[:2]
            out.append(dict(jn=n, src="cup", pmcid=None, doi=w["DOI"].lower(), title=t, year=y[0], month=y[1], disc=d, cites=w.get("is-referenced-by-count", 0), abstract=clean(w.get("abstract"))[:1500], authors=[clean(f"{x.get('given','')} {x.get('family','')}") or x.get("name", "") for x in w["author"]][:40]))
        if len(r) < 1000: break
    print(n, len(out), flush=True); return out
f = DATA / "candidates-cup.jsonl"; have = {p["doi"]: p for p in map(json.loads, open(f, encoding="utf8"))}
with ThreadPoolExecutor(3) as ex:
    for l in ex.map(one, J):
        for p in l: have.setdefault(p["doi"], p)
        f.write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in have.values()) + "\n", "utf8"); print(len(have))
