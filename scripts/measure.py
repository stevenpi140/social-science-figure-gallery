"""量每張圖的字級（占圖寬比例）、筆墨密度與留白，輸出 cache/x/measure.json：{id: [字高/圖寬, 密度, 文字元件數]}。
字高取「成行小元件」的大寫字高；字級換算：字高 / 圖寬 × 版面寬度 ÷ 0.7。"""
import json, sys, time, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; cv2.setNumThreads(1)
def lines(g):
    """回傳各文字行的（字高, 元件數）。深字淺底與淺字深底都找。"""
    out = []
    for inv in (0, 1):
        a = 255 - g if inv else g; bg = cv2.medianBlur(a, 31); m = ((bg.astype(np.int16) - a) > 45).astype(np.uint8)
        n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        if n < 4: continue
        x, y, w, h, s = st[1:].T; ok = (h >= 5) & (h <= 42) & (w >= 1) & (w <= 46) & (w <= 3.2 * h) & (s >= .16 * w * h) & (s >= 6); x, y, w, h = x[ok], y[ok], w[ok], h[ok]
        if len(x) < 4: continue
        b = y + h; o = np.lexsort((x, b // 3)); used = np.zeros(len(x), bool); idx = np.argsort(x)
        for i in idx:                                            # 由左至右串成一行：基線接近、間距小
            if used[i]: continue
            c = [i]; used[i] = True; last = i
            while True:
                H = max(h[k] for k in c); cand = np.where(~used & (x > x[last]) & (x <= x[last] + w[last] + .9 * H + 2) & (np.abs(b - b[c[0]]) <= max(2, .32 * H)) & (h <= 1.7 * H) & (h >= .35 * H))[0]
                if not len(cand): break
                last = cand[np.argmin(x[cand])]; used[last] = True; c.append(last)
            if len(c) >= 3: q = np.sort(h[c]); out.append((float(q[int(len(q) * .8)]), len(c)))
        if out and not inv and len(out) >= 3: break
    return out
def one(k):
    im = cv2.imdecode(np.fromfile(str(R / f"img/{k}.webp"), np.uint8), cv2.IMREAD_COLOR); H, W = im.shape[:2]; g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); l = lines(g); e = cv2.Canny(g, 60, 160); dens = float((e > 0).mean())
    if not l: return k, [0, round(dens, 4), 0]
    h = np.repeat([a for a, _ in l], [min(n, 12) for _, n in l]); return k, [round(float(np.percentile(h, 35)) / W, 5), round(dens, 4), int(sum(n for _, n in l))]
if __name__ == "__main__":
    ids = [f[1] for f in json.loads((R / "assets/data.js").read_text("utf8")[12:-1])["figs"]]; t = time.time()
    if len(sys.argv) > 1: ids = sys.argv[1:]; print([one(i) for i in ids]); sys.exit()
    with ProcessPoolExecutor(8) as ex: out = dict(ex.map(one, ids, chunksize=64))
    json.dump(out, open(R / "cache/x/measure.json", "w")); a = np.array(list(out.values())); pt = a[:, 0] * 8.5 * 28.35 / .7; print(len(out), round(time.time() - t), "s 單欄字級分位", np.percentile(pt[pt > 0], [5, 10, 25, 50, 75, 90, 95]).round(1), "量不到", (pt == 0).sum(), "密度分位", np.percentile(a[:, 1], [10, 33, 50, 67, 90]).round(3))
