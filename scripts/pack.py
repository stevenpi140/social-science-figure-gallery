"""製作單一連結可瀏覽的線上版：圖片縮小後每 75 張合成一個 JSON，由 assets/packs.js 依需要載入。用法：pack.py <輸出資料夾>
預設排序的前 360 張集中在最前面幾包，其餘依圖型與學科分組，讓首屏與單一圖型瀏覽都只需載入少數幾包。"""
import base64, io, json, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent; N, W, Q = 75, 480, 58; M = 0xFFFFFFFF
def enc(n):
    im = Image.open(ROOT / f"img/{n}.webp").convert("RGB"); im.thumbnail((W, 760), Image.LANCZOS); b = io.BytesIO(); im.save(b, "WEBP", quality=Q, method=4); return base64.b64encode(b.getvalue()).decode()
def rnd(n, seed=7):                                              # 與 app.js 的預設排序相同
    x = ((n + 1) * 2654435761 & M) ^ (seed * 1597334677 & M); x ^= x >> 15; x = x * 2246822519 & M; return (x ^ x >> 13) / 4294967296
if __name__ == "__main__":
    out = Path(sys.argv[1]); shutil.rmtree(out, ignore_errors=True); (out / "packs").mkdir(parents=True)
    for f in ("index.html", "llms.txt", "api/manifest.json", *[p.relative_to(ROOT).as_posix() for p in (ROOT / "assets").rglob("*") if p.is_file()]): (out / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / f, out / f)
    D = json.loads((ROOT / "assets/data.js").read_text("utf8")[12:-1]); nth, key = {}, []
    for i, (sid, f, p, n, ty, w, h, pal, fam, bits) in enumerate(D["figs"]):
        k = nth[p] = nth.get(p, -1) + 1; key.append(((k * 1.1 + (0 if D["journals"][D["papers"][p][1]]["tier"] == "flagship" else .3) + (.5 if fam == 5 else 0) + rnd(i)), (ty, D["papers"][p][2]), f))
    key.sort(); front = key[:360]; cur = {c["f"] for c in D["curated"]}; names = [f for _, _, f in front] + [f for _, _, f in sorted(key[360:], key=lambda x: (x[2] not in cur, x[1], x[0]))]
    with ProcessPoolExecutor(5) as ex: data = list(ex.map(enc, names, chunksize=64))
    for s in range(0, len(names), N): (out / f"packs/{s // N:03d}.json").write_text(json.dumps(dict(zip(names[s:s + N], data[s:s + N]))), "utf8")
    at = {n: i // N for i, n in enumerate(names)}
    (out / "assets/packs.js").write_text("window.PACKS=" + json.dumps([at[f[1]] for f in D["figs"]], separators=(",", ":")) + """;
{
const at = {}; window.DATA.figs.forEach((f, i) => at[f[1]] = PACKS[i]);
const packs = {}, urls = {};
const pack = n => packs[n] ??= fetch(`packs/${String(n).padStart(3, '0')}.json`).then(r => r.json()).catch(e => { delete packs[n]; throw e; });
const show = async img => { const f = img.dataset.f; try { urls[f] ??= URL.createObjectURL(new Blob([Uint8Array.from(atob((await pack(at[f]))[f]), c => c.charCodeAt(0))], { type: 'image/webp' })); img.src = urls[f]; } catch { img.alt = '圖片載入失敗，請重新整理'; } };
const near = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { near.unobserve(e.target); show(e.target); } }), { rootMargin: '500px' });
new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => n.querySelectorAll?.('img[data-f]').forEach(i => near.observe(i))))).observe(document.documentElement, { childList: true, subtree: true });
}
""", "utf8")
    h = (out / "index.html").read_text("utf8"); assert '<script src="assets/app.js' in h; (out / "index.html").write_text(h.replace('<script src="assets/app.js', '<script src="assets/packs.js"></script>\n<script src="assets/app.js'), "utf8")
    fs = [p for p in out.rglob("*") if p.is_file()]; print(len(names), "張", (len(names) - 1) // N + 1, "包", len(fs), "檔", round(sum(p.stat().st_size for p in fs) / 1e6), "MB", "每包", round(sum(map(len, data)) / 1e3 / ((len(names) - 1) // N + 1)), "KB")
