"""從 PMC 開放資料集（S3）取每篇論文的圖說、圖檔網址與複製資料連結。逐行追加 data/pmc.jsonl，可中斷續傳。只收 CC BY / CC0。"""
import gzip, html, json, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from candidates import DATA, UA, clean
S3 = "https://pmc-oa-opendata.s3.amazonaws.com"
BAD = re.compile(r"permission|©|copyright|courtesy|getty|reproduced from|photograph|screenshot|reprinted|\bphotos?\b", re.I)
REPL = re.compile(r"(?:https?://)?(?:dx\.)?(?:doi\.org/)?(10\.7910/DVN/[A-Z0-9]{5,8}|10\.17605/OSF\.IO/[A-Z0-9]{5}|10\.5281/zenodo\.\d+)|https?://(osf\.io/[a-z0-9]{5})\b|https?://(github\.com/[\w.-]+/[\w.-]+)", re.I)
CTX = re.compile(r"replicat|reproduc|(data|code|materials?|scripts?)[^.]{0,80}(availab|accessib|deposit|found|download|access)|availab[^.]{0,60}(data|code|material)|open (practices|data|materials)", re.I)
def get(u, n=3, timeout=30):
    for t in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=timeout) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or t == n - 1: raise
        except Exception:
            if t == n - 1: raise
        time.sleep(1 + 2 * t)
def repl(text):
    best = None
    for m in REPL.finditer(text):
        if not CTX.search(clean(re.sub(r"<[^>]*$", "", text[max(0, m.start() - 1200):m.start()]))[-320:]): continue
        i, h = next((i, g) for i, g in enumerate(m.groups()) if g)
        rank = 0 if "/DVN/" in h.upper() else 1 if i < 2 else 2
        if best is None or rank < best[0]: best = (rank, ("https://doi.org/", "https://", "https://")[i] + h.rstrip("."))
    return best and best[1]
def one(p):
    pre = f"{S3}/{p['pmcid']}.1/"; meta = json.loads(get(f"{pre}{p['pmcid']}.1.json"))
    if meta["license_code"] not in ("CC BY", "CC0") or meta.get("is_retracted"): return dict(doi=p["doi"], figs=[], why="lic")
    keys = {}
    for u in meta["media_urls"]:
        n = u.split("?")[0].split("/")[-1]
        if re.search(r"\.(jpe?g|png|gif)$", n, re.I): keys.setdefault(n.rsplit(".", 1)[0], n)
    if not keys: return dict(doi=p["doi"], figs=[], why="nofig")
    raw = get(f"{pre}{p['pmcid']}.1.xml").decode("utf8", "replace"); root = ET.fromstring(re.sub(r"<!DOCTYPE[^>]*>", "", raw))
    X = "{http://www.w3.org/1999/xlink}href"; body = next((e for e in root.iter() if e.tag.split("}")[-1] == "body"), None); figs = {}
    for f in (body.iter() if body is not None else []):
        if f.tag.split("}")[-1] != "fig": continue
        kid = lambda t: next((c for c in f.iter() if c.tag.split("}")[-1] == t), None)
        g, l, c = kid("graphic"), kid("label"), kid("caption")
        if g is None or l is None: continue
        n = g.get(X, "").split("/")[-1]; n = n.rsplit(".", 1)[0] if re.search(r"\.(jpe?g|png|gif|tiff?|eps)$", n, re.I) else n
        lab, cap = clean("".join(l.itertext())).rstrip(".:"), clean(" ".join(c.itertext())) if c is not None else ""
        k = re.match(r"fig(?:ure)?\.?\s*(\d+[a-z]?)$", lab, re.I)
        if n not in keys or not k or not cap or BAD.search(cap): continue
        figs.setdefault(k.group(1).lower(), dict(n=k.group(1).lower(), cap=cap[:1200], url=pre + urllib.parse.quote(keys[n])))
    return dict(doi=p["doi"], figs=list(figs.values()), repl=repl(raw))
if __name__ == "__main__":
    f = DATA / "pmc.jsonl"; done = {json.loads(l)["doi"] for l in open(f, encoding="utf8")} if f.exists() else set()
    todo = [p for p in map(json.loads, open(DATA / "selected.jsonl", encoding="utf8")) if p["doi"] not in done]
    t, n, k, e = time.time(), 0, 0, []
    with ThreadPoolExecutor(24) as ex, open(f, "a", encoding="utf8") as o:
        futs = {ex.submit(one, p): p for p in todo}
        for i, x in enumerate(as_completed(futs), 1):
            try: r = x.result(); o.write(json.dumps(r, ensure_ascii=False) + "\n"); n += bool(r["figs"]); k += len(r["figs"])
            except Exception as err: e.append((futs[x]["doi"], repr(err)[:70]))
            if i % 1000 == 0: o.flush(); print(i, "/", len(todo), "有圖論文", n, "圖", k, "失敗", len(e), f"{time.time()-t:.0f}s", flush=True)
    print("完成", len(todo), "有圖論文", n, "圖", k, "失敗", len(e), e[:4], f"{time.time()-t:.0f}s")
