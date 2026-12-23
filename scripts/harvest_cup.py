"""單線程、低頻率讀取 Cambridge Core 的 CC BY 文章頁，逐行追加 data/cup.jsonl，可中斷續傳。各期刊輪流，量化期刊優先。"""
import html, itertools, json, re, sys, time, urllib.error
from candidates import DATA, clean
from harvest_pmc import BAD, get, repl
GAP = 1.2
FIRST = ["American Political Science Review", "British Journal of Political Science", "International Organization", "World Politics", "Political Analysis", "Political Science Research and Methods", "European Journal of Political Research", "Journal of Experimental Political Science", "Perspectives on Politics", "European Political Science Review",
  "Journal of Public Policy", "Journal of Social Policy", "Behavioural Public Policy", "Experimental Economics", "The Journal of Economic History", "Journal of Institutional Economics", "Judgment and Decision Making", "Journal of the Economic Science Association", "State Politics & Policy Quarterly", "Politics & Gender", "PS: Political Science & Politics",
  "Government and Opposition", "Data & Policy", "Canadian Journal of Political Science", "Journal of Demographic Economics", "Journal of Benefit-Cost Analysis", "Social Science History"]
def one(p):
    h = get("https://doi.org/" + p["doi"], 1, 40).decode("utf8", "replace")
    if not re.search(r"creativecommons\.org/(licenses/by/|publicdomain/zero)", h): return dict(doi=p["doi"], figs=[], why="lic")
    figs = {}
    for m in re.finditer(r'<div class="fig-ada"[^>]*id="[^"]+".*?</section>', h, re.S):
        b = m.group(0); i = re.search(r'data-original-image="([^"]+)"', b); l = re.search(r'<span class="label">(.*?)</span>', b, re.S); c = re.search(r'<div class="caption">(.*?)</div>', b, re.S)
        if not i or not l or not c: continue
        lab = clean(l.group(1)).rstrip(".:"); k = re.match(r"fig(?:ure)?\.?\s*(\d+[a-z]?)$", lab, re.I)
        note = clean(" ".join(re.findall(r'<p class="[^"]*">(.*?)</p>', b[c.end():], re.S))); cap = (clean(c.group(1))[len(clean(l.group(1))):].strip() + " " + note).strip()
        if k and cap and not BAD.search(cap): figs.setdefault(k.group(1).lower(), dict(n=k.group(1).lower(), cap=cap[:1200], url=html.unescape("https://static.cambridge.org" + i.group(1))))
    return dict(doi=p["doi"], figs=list(figs.values()), repl=repl(h))
if __name__ == "__main__":
    f = DATA / "cup.jsonl"; done = {json.loads(l)["doi"] for l in open(f, encoding="utf8")} if f.exists() else set()
    G = {}
    for c in map(json.loads, open(DATA / "candidates-cup.jsonl", encoding="utf8")):
        if c["doi"] not in done: G.setdefault(c["jn"], []).append(c)
    rr = lambda ks: [c for row in itertools.zip_longest(*(G[k] for k in ks)) for c in row if c]
    only = FIRST if "--first" in sys.argv else list(G); core = [k for k in FIRST[:12] + ["Behavioural Public Policy", "Journal of Social Policy", "Experimental Economics", "Judgment and Decision Making"] if k in G]
    todo = rr(core) + rr([k for k in FIRST if k in G and k not in core]) + rr([k for k in only if k in G and k not in FIRST]); t = time.time(); n = k = w = 0
    with open(f, "a", encoding="utf8") as o:
        for i, p in enumerate(todo, 1):
            t0 = time.time()
            for _ in range(4):
                try: r = one(p); break
                except urllib.error.HTTPError as e:
                    if e.code != 429: r = dict(doi=p["doi"], figs=[], why=e.code); break
                    w += 1; print("429，暫停 90 秒", flush=True); time.sleep(90)
                except Exception as e: r = None; break
            else: print("持續 429，停止"); break
            if r: o.write(json.dumps(r, ensure_ascii=False) + "\n"); o.flush(); n += bool(r["figs"]); k += len(r["figs"])
            if i % 50 == 0: print(i, "/", len(todo), "有圖論文", n, "圖", k, f"{time.time()-t:.0f}s", flush=True)
            time.sleep(max(.4, GAP - (time.time() - t0)))
    print("完成", n, k)
