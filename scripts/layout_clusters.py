"""各圖型依影像特徵分群，排出總覽供命名。用法：layout_clusters.py <輸出夾>；分群結果存 cache/x/km.npz"""
import json, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from sklearn.cluster import KMeans
R = Path(__file__).resolve().parent.parent
K = dict(framework=14, design=12, formal=10, coef=14, margins=12, trend=14, compare=14, dist=12, scatter=10, share=10, map=10, matrix=8, network=8, multi=8)
TY = list(K); C, W, H = 13, 142, 100
def sheet(a):
    name, rows, out = a; S = Image.new("RGB", (C * W + 40, len(rows) * H), "white"); g = ImageDraw.Draw(S); F = ImageFont.truetype("arialbd.ttf", 20); f = ImageFont.truetype("arial.ttf", 12)
    for r, (n, ids) in enumerate(rows):
        g.text((4, r * H + 8), str(r), fill="#c00", font=F); g.text((4, r * H + 34), str(n), fill="black", font=f); g.line((0, r * H, C * W + 40, r * H), fill="#c00")
        for c, k in enumerate(ids):
            im = Image.open(R / f"img/{k}.webp").convert("RGB"); im.thumbnail((W - 6, H - 6)); S.paste(im, (40 + c * W + (W - im.width) // 2, r * H + (H - im.height) // 2))
        g.line((40 + 8 * W, r * H, 40 + 8 * W, r * H + H), fill="#36c", width=2)
    S.save(Path(out) / f"{name}.png")
if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); P = np.load(R / "cache/x/vec.npz")["P"][:, :128]; P = P / np.linalg.norm(P, axis=1, keepdims=True); ty = np.array([x[4] for x in D["figs"]]); pa = np.array([x[2] for x in D["figs"]]); fid = [x[1] for x in D["figs"]]
    lab = np.full(len(P), -1); dist = np.zeros(len(P)); cen = {}; jobs = []; rng = np.random.default_rng(1)
    for t, name in enumerate(TY):
        I = np.where(ty == t)[0]; km = KMeans(K[name], n_init=4, random_state=0).fit(P[I]); lab[I] = km.labels_; d = np.linalg.norm(P[I] - km.cluster_centers_[km.labels_], axis=1); dist[I] = d; cen[name] = km.cluster_centers_; rows = []
        for c in range(K[name]):
            J = I[km.labels_ == c]; J = J[np.argsort(dist[J])]; seen, near = set(), []
            for j in J:
                if pa[j] not in seen: near.append(j); seen.add(pa[j])
                if len(near) == 8: break
            far = [j for j in J[len(J) // 2: int(len(J) * .95)] if j not in near]; far = list(rng.choice(far, min(5, len(far)), replace=False)) if far else []
            rows.append((len(J), [fid[j] for j in near + far]))
        jobs.append((name, rows, str(out)))
    np.savez(R / "cache/x/km.npz", _lab=lab, _dist=dist, **cen)
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, jobs))
    print("ok")
