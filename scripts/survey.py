"""盤點：各學科、各期刊 2015 年起 CC BY 且有 PMC 全文的論文數，以及 Cambridge 期刊的 CC BY 論文數。"""
import json, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
def g(f, by, page="*"):
    q = urllib.parse.urlencode({"filter": f, "group_by": by, "per-page": 200})
    for t in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("https://api.openalex.org/works?" + q, headers={"User-Agent": "SocialScienceFigureGallery/0.2"}), timeout=60))
        except Exception as e: err = e; time.sleep(3 * (t + 1))
    print("失敗", f, by, repr(err)); return {"meta": {"count": 0}, "group_by": []}
base = "from_publication_date:2015-01-01,best_oa_location.license:cc-by,type:article,"
jobs = {f"pmc{F}": (base + f"has_pmcid:true,primary_topic.field.id:{F}", "primary_location.source.id") for F in (33, 20, 32, 14)}
jobs |= {f"cup{F}": (base + f"primary_location.source.publisher_lineage:P4310311721,primary_topic.field.id:{F}", "primary_location.source.id") for F in (33, 20, 32, 14, 12)}
with ThreadPoolExecutor(3) as ex: res = dict(zip(jobs, ex.map(lambda k: g(*jobs[k]), jobs)))
json.dump(res, open("data/survey.json", "w", encoding="utf8"), ensure_ascii=False)
for k, r in res.items():
    print("\n##", k, r["meta"]["count"]); print("; ".join(f"{x['key_display_name']} {x['count']}" for x in r["group_by"][:75]))
