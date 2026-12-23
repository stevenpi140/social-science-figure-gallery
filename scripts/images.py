"""挑圖、下載、縮成網頁尺寸、量測配色，逐行追加 data/images.jsonl；可重跑續傳。原圖只在記憶體處理，不留快取。
每篇最多 3 張（大量刊登的綜合期刊 2 張），概念／設計圖最多 1 張，其餘取結果圖。"""
import io, json, re, sys, threading, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
import numpy as np
from PIL import Image
from candidates import DATA
from harvest_pmc import get
IMG = DATA.parent / "img"; WIDTH = 900
MEGA = {"PLOS ONE", "Scientific reports", "Frontiers in Sociology", "Ambio", "SSM - Population Health"}
DESIGN = re.compile(r"framework|schematic|overview|conceptual|theoretical|causal (graph|diagram|model)|\bDAG\b|directed acyclic|flow ?chart|flow diagram|design of|experimental design|study design|research design|procedure|workflow|pipeline|timeline of|vignette|treatment (text|wording|material|condition)|example of|game tree|conceptuali[sz]|illustration|stimul|path diagram", re.I)
def tint(c, o):
    for end in (255.0, 0.0):
        v, w = end - o, end - c; t = v @ w / max(v @ v, 1e-9)
        if 0.05 < t < 1 and np.linalg.norm(w - t * v) < 22: return True
    return False
def palette(im, k=5):
    """以分箱後「像素數 × 彩度」排序取主色，剔除反鋸齒造成的淡化色與 ClearType 彩色毛邊；灰階圖回傳灰階。"""
    A = np.asarray(im.convert("RGB")).astype(np.int16); same = np.abs(np.diff(A, axis=1)).max(2) < 22
    keep = np.zeros(A.shape[:2], bool); keep[:, 1:] |= same; keep[:, :-1] |= same
    a = A[keep].astype(int); a = a[:: max(1, len(a) // 500_000)]; sat = a.max(1) - a.min(1)
    col = a[(sat > 30) & (a.min(1) < 240)]; mono = len(col) < max(60, 0.0025 * len(a)); src = a[(a.min(1) < 243) & (a.max(1) > 38)] if mono else col
    if not len(src): return ["#333333", "#7f7f7f", "#bfbfbf"], True
    bins, inv, n = np.unique((src // 16) @ np.array([256, 16, 1]), return_inverse=True, return_counts=True)
    mean = np.stack([np.bincount(inv, src[:, i]) / n for i in range(3)], 1); score = n * (1 if mono else (mean.max(1) - mean.min(1)) / 255); out = []
    for need in (60, 42, 28):
        for i in np.argsort(-score)[:300]:
            if len(out) >= k: break
            if n[i] < max(4, 0.003 * len(src)): continue
            c = mean[i]
            if any(np.linalg.norm(c - o) <= need for o, _ in out) or (not mono and any(tint(c, o) and n[i] < 2.5 * m for o, m in out)): continue
            out.append((c, n[i]))
        if len(out) >= 3: break
    return ["#%02x%02x%02x" % tuple(int(round(v)) for v in c) for c, _ in out], bool(mono)
def process(f, b):
    im = Image.open(io.BytesIO(b)); w, h = im.size
    if w * h > 9e7: return dict(f, bad="huge")
    if w < 420 or h < 160 or not 0.35 < w / h < 5: return dict(f, bad="size")
    step = int(np.ceil((w * h / 4e6) ** 0.5))
    if im.mode not in ("RGB", "RGBA", "L"): im = im.convert("RGBA")
    if step > 1: im = im.resize((w // step, h // step), Image.NEAREST if w / step > 2400 else Image.BOX)
    if im.mode == "RGBA": im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
    im = im.convert("RGB"); pal, mono = palette(im); w, h = im.size
    if w > WIDTH: im = im.resize((WIDTH, round(h * WIDTH / w)), Image.LANCZOS)
    p = IMG / f"{f['id']}.webp"; p.parent.mkdir(exist_ok=True); im.save(p, quality=78, method=3)
    return dict(f, w=im.width, h=im.height, pal=pal, mono=mono)
def pick(P, H):
    out = []
    for doi, h in H.items():
        if doi not in P or not h["figs"]: continue
        p, F = P[doi], h["figs"]; cap = 2 if p["jn"] in MEGA else 3
        d = [f for f in F if DESIGN.search(f["cap"][:220])][:1]; r = [f for f in F if f not in d and not DESIGN.search(f["cap"][:220])]
        m = cap - len(d)
        if len(r) > m: r = [r[round(i * (len(r) - 1) / max(1, m - 1))] for i in range(m)] if m > 1 else r[:1]       # 前後分散取樣，不只取前幾張
        base = p["pmcid"] or re.sub(r"[^a-z0-9]", "", doi.split("/")[-1])[-18:]
        for f in d + r: out.append(dict(id=f"{base[-2:].lower()}/{base}-f{f['n']}", doi=doi, n=f["n"], cap=f["cap"], url=f["url"], design=f in d))
    return out
def rows(n): 
    f = DATA / n; out = []
    if f.exists():
        for l in open(f, encoding="utf8"):
            try: out.append(json.loads(l))
            except ValueError: pass
    return out
if __name__ == "__main__":
    P = {p["doi"]: p for n in ("candidates-cup.jsonl", "selected.jsonl") for p in rows(n)}
    t = time.time(); tot = bad = 0; err = []; cup = threading.Semaphore(4)
    def dl(f):
        if "cambridge" in f["url"]:
            with cup: return f, get(f["url"], 3, 40)
        return f, get(f["url"], 3, 40)
    done = {f["id"] for f in rows("images.jsonl")}
    todo = [f for f in pick(P, {h["doi"]: h for n in ("cup.jsonl", "pmc.jsonl") for h in rows(n)}) if f["id"] not in done]
    print("待處理", len(todo), flush=True)
    with ThreadPoolExecutor(16) as net, ProcessPoolExecutor(5) as cpu, open(DATA / "images.jsonl", "a", encoding="utf8") as o:
        for s in range(0, len(todo), 400):                      # 分批，避免未處理的原圖堆在記憶體
            fut = []
            for x in as_completed([net.submit(dl, f) for f in todo[s:s + 400]]):
                try: fut.append(cpu.submit(process, *x.result()))
                except Exception as e: err.append(repr(e)[:80])
            for x in as_completed(fut):
                try: r = x.result(); o.write(json.dumps(r, ensure_ascii=False) + "\n"); tot += 1; bad += "bad" in r
                except Exception as e: err.append(repr(e)[:80])
            o.flush(); print(s + 400, "/", len(todo), "完成", tot, "不合尺寸", bad, "失敗", len(err), err[-1:], f"{time.time()-t:.0f}s", flush=True)
