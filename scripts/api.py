"""把畫法、版面、主題、地區、字級併入 api/*.json，另寫 api/techniques.json，並更新 manifest.json 與 llms.txt。
在 build.py、enrich.py 之後執行；可重跑。畫法名稱與說明取自 assets/lab/words.js、tech.js（需要 node）。"""
import json, re, subprocess
from collections import Counter, defaultdict
from pathlib import Path
R = Path(__file__).resolve().parent.parent; A = R / "api"; D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); T = json.load(open(R / "cache/x/tags.json", encoding="utf8")); XM = json.loads((R / "assets/x/meta.js").read_text("utf8")[10:-1]); MS = json.load(open(R / "cache/x/measure.json"))
W = json.loads(subprocess.run(["node", "-e", "global.window={};global.G={};require('./assets/text.js');require('./assets/lab/words.js');require('./assets/lab/tech.js');process.stdout.write(JSON.stringify({tech:TX.tech,topic:TX.topic,region:TX.region,guide:G.tech}))".replace("TX.", "window.TX.")], cwd=R, capture_output=True, text=True, encoding="utf8", check=True).stdout)
LAY = dict(h="horizontal", g="grouped", b="confidence_band", e="error_bars", n="values_printed", t="direct_labels", v="event_line", d="shows_distribution", p="raw_points", f="fitted_line", s="sorted", m="multi_panel"); AT = "hgbentvdpfskmcN"
nums = lambda s: [int(x) for x in s.split(",")] if s else []; tp, rg = [[nums(x) for x in XM[k].split(";")] for k in ("tp", "rg")]; tag = {}
for i, f in enumerate(D["figs"]):
    a = T["A"][i]; pt = MS[f[1]][0] * 8.5 * 28.35 / .7; tag[f[0]] = dict(techniques=[T["techs"][k] for k in T["F"][i]], layout=[LAY[c] for b, c in enumerate(AT) if c in LAY and a >> b & 1], topics=[XM["topic"][k] for k in tp[f[2]]], regions=[XM["region"][k] for k in rg[f[2]]], caption_states_interval=bool(a >> 13 & 1), caption_states_n=bool(a >> 14 & 1), text_pt_at_8_5cm=round(pt, 1) or None)
man = json.load(open(A / "manifest.json", encoding="utf8")); B = man["types"]["coef"]["files"][0].split("api/")[0]; best = defaultdict(list); n = 0
for t, x in man["types"].items():
    for u in x["files"]:
        p = A / u.rsplit("/", 1)[1]; l = json.load(open(p, encoding="utf8"))
        for r in l: r.update(tag[r["id"]]); n += 1; [best[k].append((r["cites"] or 0, r, t)) for k in r["techniques"]]
        p.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in l) + "\n]", "utf8")
out = {}
for k, (zh, en) in W["tech"].items():
    g = W["guide"][k]; l = sorted(best.get(k, []), key=lambda x: (-x[1]["type_checked"], -x[0])); seen, ex = set(), []
    for c, r, t in l:
        if r["doi"] in seen: continue
        seen.add(r["doi"]); ex.append(dict(id=r["id"], type=t, figure=r["figure"], title=r["title"], journal=r["journal"], year=r["year"], page=r["page"], image=r["image"], doi=r["doi"]))
        if len(ex) == 25: break
    if l: out[k] = dict(name=dict(zh=zh, en=en), count=len(l), answers=dict(zh=g[0], en=g[1]), caution=dict(zh=g[2], en=g[3]), tools={a: b for a, b in zip(("R", "Stata", "Python"), g[4:7]) if b}, guide=f"{B}#do-guide/{k}", gallery=f"{B}#tc={k}", examples=ex)
(A / "techniques.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf8")
man["techniques"] = {k: v["count"] for k, v in sorted(out.items(), key=lambda x: -x[1]["count"])}; man["topics"] = dict(Counter(k for p in tp for k in (XM["topic"][j] for j in p)).most_common()); man["regions"] = dict(Counter(k for p in rg for k in (XM["region"][j] for j in p)).most_common()); man["technique_file"] = B + "api/techniques.json"
(A / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), "utf8")
s = (R / "llms.txt").read_text("utf8"); s = re.sub(r"\n## (Techniques|Links you can give the user)\n.*?(?=\n## |\Z)", "", s, flags=re.S); a = s.index("## Enums"); s = s[:a] + f"""## Techniques
{B}api/techniques.json lists {len(out)} techniques (event study, conjoint, Likert, ...) with what each one answers, a caution, R / Stata / Python tools and up to 25 example figures. Start there when the user names a method or a kind of result.
Each figure record also has: techniques, layout (horizontal, grouped, multi_panel, error_bars, confidence_band, direct_labels, raw_points, ...), topics, regions, caption_states_interval, caption_states_n and text_pt_at_8_5cm (estimated type size when printed one column wide).

## Links you can give the user
Filters go in the address: {B}#tc=eventstudy&d=polisci&rg=europe shows event studies in European political science. Keys: ty (type), tc (technique), d (discipline), me (method), tp (topic), rg (region), y (year), q (search words). Topic and region keys are in manifest.json.
Tools for the user's own work: {B}#do-studio (paste estimates or a CSV and see it drawn many ways, with code), #do-check (check a draft figure), #do-brief (plan figures from an abstract), #do-guide (chart guide).

""" + s[a:]
s = re.sub(r"( Techniques, layout features.*?)?\Z", "", s.rstrip(), count=1, flags=re.S); s = s.split(" Techniques come from")[0] + " Techniques come from caption rules plus an image classifier (about 94% right in a check of 64), layout features from an image classifier (about 92% right in a check of 156), topics and regions from keywords.\n"
(R / "llms.txt").write_text(s, "utf8"); print(n, "張；", len(out), "種畫法；", sum(p.stat().st_size for p in A.glob("*.json")) // 1000, "KB")
