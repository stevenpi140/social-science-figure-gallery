"""圖海：把全庫圖片依 t-SNE 位置塞進網格，輸出磚塊金字塔 assets/x/sea/{z}/{x}_{y}.webp、格位 assets/x/sea.bin（每格的圖序號，Uint16），並順便量底色存 cache/x/bg.json"""
import json, shutil, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parent.parent; GW, GH, CW, CH, T = 208, 132, 96, 72, 512
def cell(k):
    im = Image.open(R / f"img/{k}.webp").convert("RGB"); a = np.asarray(im.resize((120, max(8, round(120 * im.height / im.width))), Image.BOX)).reshape(-1, 3).astype(int)
    q = (a // 6) @ np.array([10000, 100, 1]); v, n = np.unique(q, return_counts=True); o = np.argsort(-n)[:3]; top = [(np.array([v[i] // 10000, v[i] // 100 % 100, v[i] % 100]) * 6 + 3, n[i] / len(a)) for i in o]; bg = 0
    for c, s in top:
        if s < .16 or c.min() >= 246: continue
        lo, hi = c.min(), c.max(); bg = 3 if hi < 90 else 2 if c[2] - c[0] >= 8 and lo > 205 else 1 if hi - lo < 10 and lo > 205 else 4; break
    im.thumbnail((CW - 4, CH - 4), Image.LANCZOS); c = Image.new("RGB", (CW, CH), "white"); c.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2)); return np.asarray(c), bg
def grid(xy, w, h):
    """遞迴二分：每次沿較長邊把點依座標切成兩半，保留鄰近關係；再以鄰格交換微調"""
    n = w * h; pts = np.concatenate([np.arange(len(xy)), np.full(n - len(xy), -1)]); P = np.concatenate([xy, np.repeat(np.array([[xy[:, 0].max() + 5, xy[:, 1].max() + 5]]), n - len(xy), 0)]); idx = np.arange(n); G = np.zeros((h, w), int)
    def rec(I, x0, y0, w, h):
        if w == 1 and h == 1: G[y0, x0] = I[0]; return
        if w * CW >= h * CH and w > 1: k = w // 2; o = I[np.argsort(P[I, 0], kind="stable")]; rec(o[:k * h], x0, y0, k, h); rec(o[k * h:], x0 + k, y0, w - k, h)
        else: k = h // 2; o = I[np.argsort(P[I, 1], kind="stable")]; rec(o[:k * w], x0, y0, w, k); rec(o[k * w:], x0, y0 + k, w, h - k)
    rec(idx, 0, 0, w, h); return G, P
def refine(G, V, rounds=40):
    """讓相鄰格子的特徵更像：隨機挑不相鄰的格對，交換後鄰居平均相似度提高就換"""
    h, w = G.shape; rng = np.random.default_rng(0); Z = np.concatenate([V, np.zeros((w * h - len(V), V.shape[1]), V.dtype)])
    def nb(F): S = np.zeros_like(F); C = np.zeros(F.shape[:2] + (1,)); 
    for r in range(rounds):
        F = Z[G]; S = np.zeros_like(F); S[1:] += F[:-1]; S[:-1] += F[1:]; S[:, 1:] += F[:, :-1]; S[:, :-1] += F[:, 1:]; d = int(rng.choice([1, 2, 3, 5, 8])); ax = r % 2; off = rng.integers(0, 2 * d)
        yy, xx = np.mgrid[0:h, 0:w]; c = xx if ax else yy; m = ((c + off) // d % 2 == 0) & (((xx + yy) % 2) == r // 2 % 2); y, x = np.where(m & ((xx + d < w) if ax else (yy + d < h))); y2, x2 = (y, x + d) if ax else (y + d, x)
        if d == 1 and False: continue
        g = (F[y, x] * S[y2, x2]).sum(1) + (F[y2, x2] * S[y, x]).sum(1) - (F[y, x] * S[y, x]).sum(1) - (F[y2, x2] * S[y2, x2]).sum(1); s = g > (2 if d == 1 else 0); a, b = G[y[s], x[s]].copy(), G[y2[s], x2[s]].copy(); G[y[s], x[s]], G[y2[s], x2[s]] = b, a
    return G
if __name__ == "__main__":
    t = time.time(); D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); ids = [f[1] for f in D["figs"]]; xy = np.load(R / "cache/x/xy.npy"); V = np.load(R / "cache/x/vec.npz")["P"][:, :48]; V = V / np.linalg.norm(V, axis=1, keepdims=True); assert len(ids) <= GW * GH
    rk = np.stack([np.argsort(np.argsort(xy[:, 0])) / len(xy) * .5 + (xy[:, 0] - xy[:, 0].min()) / np.ptp(xy[:, 0]) * .5, np.argsort(np.argsort(xy[:, 1])) / len(xy) * .5 + (xy[:, 1] - xy[:, 1].min()) / np.ptp(xy[:, 1]) * .5], 1); G, _ = grid(rk, GW, GH)
    def score(G): Z = np.concatenate([V, np.zeros((GW * GH - len(V), V.shape[1]))]); F = Z[G]; return (F[1:] * F[:-1]).sum(2).mean(), (F[:, 1:] * F[:, :-1]).sum(2).mean()
    print("鄰格相似", score(G)); G = refine(G, V, 200); print("微調後", score(G), round(time.time() - t))
    with ProcessPoolExecutor(8) as ex: out = list(ex.map(cell, ids, chunksize=64))
    json.dump([b for _, b in out], open(R / "cache/x/bg.json", "w")); print("底色", np.bincount([b for _, b in out]), round(time.time() - t))
    S = R / "assets/x/sea"; shutil.rmtree(S, ignore_errors=True); (R / "assets/x").mkdir(exist_ok=True); W, H = GW * CW, GH * CH; big = np.full((H, W, 3), 255, np.uint8)
    for y in range(GH):
        for x in range(GW):
            if G[y, x] < len(ids): big[y * CH:y * CH + CH, x * CW:x * CW + CW] = out[G[y, x]][0]
    np.where(G < len(ids), G, 65535).astype("<u2").tofile(R / "assets/x/sea.bin"); im = Image.fromarray(big); z = 6; tot = 0
    while True:
        d = S / str(z); d.mkdir(parents=True)
        for y in range(0, im.height, T):
            for x in range(0, im.width, T): p = d / f"{x // T}_{y // T}.webp"; im.crop((x, y, min(x + T, im.width), min(y + T, im.height))).save(p, quality=42 if z == 6 else 55, method=4); tot += p.stat().st_size
        print(z, im.size, round(tot / 1e6, 1), "MB", round(time.time() - t)); 
        if im.width <= T: break
        im = im.resize((im.width // 2, im.height // 2), Image.BOX); z -= 1
