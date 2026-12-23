"""Cambridge Core 期刊的 CC BY 候選論文（量化為主的政治、政策、經濟、社會與心理期刊）。輸出 data/candidates-cup.jsonl"""
import json, urllib.parse, time
from concurrent.futures import ThreadPoolExecutor
from candidates import DATA, js, openalex
J = """polisci|American Political Science Review;British Journal of Political Science;International Organization;World Politics;Political Analysis;Political Science Research and Methods;Perspectives on Politics;European Journal of Political Research;Journal of Experimental Political Science;PS: Political Science & Politics;European Political Science Review;Canadian Journal of Political Science;Government and Opposition;Politics & Gender;The Journal of Race Ethnicity and Politics;Latin American Politics and Society;Latin American Research Review;The China Quarterly;International Theory;Italian Political Science Review/Rivista Italiana di Scienza Politica;Politics and Religion;State Politics & Policy Quarterly;European Political Science;Review of International Studies;European Journal of International Security;Law & Society Review;Business and Politics;World Trade Review;Nationalities Papers;Politics and the Life Sciences
policy|Journal of Public Policy;Journal of Social Policy;Social Policy and Society;Behavioural Public Policy;Data & Policy;Journal of Benefit-Cost Analysis;Global Sustainability;VOLUNTAS: International Journal of Voluntary and Nonprofit Organizations;European Journal of Risk Regulation;Health Economics, Policy and Law
econ|Experimental Economics;The Journal of Economic History;Journal of Institutional Economics;Journal of the Economic Science Association;Journal of Financial and Quantitative Analysis;Macroeconomic Dynamics;Journal of Agricultural and Applied Economics;Agricultural and Resource Economics Review;Environment and Development Economics;National Institute Economic Review;Journal of Pensions Economics and Finance;Journal of Demographic Economics;Journal of Wine Economics;Financial History Review;Econometric Theory;The Economic and Labour Relations Review
soc|Ageing and Society;Social Science History;European Journal of Sociology;Network Science;Journal of Biosocial Science;Continuity and Change
psych|Judgment and Decision Making;Evolutionary Human Sciences;Industrial and Organizational Psychology;Management and Organization Review;Journal of Management & Organization"""
want = {n.lower(): d for l in J.split("\n") for d, ns in [l.split("|")] for n in ns.split(";")}
def find(n):
    r = js("https://api.openalex.org/sources?" + urllib.parse.urlencode({"search": n.split(":")[0].split("/")[0].replace(",", " "), "filter": "host_organization_lineage:P4310311721", "per-page": 25, "select": "id,display_name"}))["results"]
    norm = lambda s: "".join(c for c in s.lower().replace("and", "").replace("&", "") if c.isalnum())
    return next((x["id"].split("/")[-1] for x in r if norm(x["display_name"]) in (norm(n), norm("the " + n)) or norm("the " + x["display_name"]) == norm(n)), None)
def one(n):
    try:
        i = find(n)
        if not i: print("找不到", n); return []
        return [dict(p, disc=want[n], pmcid=None) for p in openalex(f"primary_location.source.id:{i},from_publication_date:2015-01-01,best_oa_location.license:cc-by,type:article", "cup", 700, "publication_date:desc") if p["doi"].startswith("10.1017/") or p["doi"].startswith("10.1111/")]
    except Exception as e: print("失敗", n, repr(e)[:100]); return []
with ThreadPoolExecutor(3) as ex: res = [p for l in ex.map(one, want) for p in l]
out = {p["doi"]: p for p in res}
(DATA / "candidates-cup.jsonl").write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in out.values()), "utf8")
from collections import Counter; c = Counter(p["jn"] for p in out.values()); print(len(out), c)
