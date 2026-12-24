"""抽樣排總覽，標註版面特徵（可複選）。用法：attr_sheet.py <輸出夾> <批名> <種子> 型=張數 ...；每份 40 張"""
import json, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parent.parent; TY = ["framework", "design", "formal", "coef", "margins", "trend", "compare", "dist", "scatter", "share", "map", "matrix", "network", "multi"]; c, r, W, H = 8, 5, 235, 236
def sheet(a):
    name, ids, out = a; S = Image.new("RGB", (c * W, r * H), "white"); g = ImageDraw.Draw(S); F = ImageFont.truetype("arialbd.ttf", 17)
    for i, k in enumerate(ids):
        x, y = i % c * W, i // c * H; im = Image.open(R / f"img/{k}.webp").convert("RGB"); im.thumbnail((W - 6, H - 6)); S.paste(im, (x + 3 + (W - 6 - im.width) // 2, y + 3 + (H - 6 - im.height) // 2)); g.rectangle((x, y, x + 24, y + 19), fill="#c00"); g.text((x + 2, y), str(i), fill="white", font=F); g.rectangle((x, y, x + W, y + H), outline="#999")
    S.save(Path(out) / f"{name}.png")
if __name__ == "__main__":
    out, tag, seed = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]); out.mkdir(parents=True, exist_ok=True); D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); ty = np.array([f[4] for f in D["figs"]]); fid = [f[1] for f in D["figs"]]; f = R / "data/attr-batch.json"; B = json.load(open(f)) if f.exists() else {}
    done = set(json.load(open(R / "data/layout-labels.json"))) | {i for v in B.values() for i in v}; lab = np.load(R / "cache/x/km.npz")["_lab"]; rng = np.random.default_rng(seed); J = []
    for a in sys.argv[4:]:
        t, n = a.split("="); I = np.array([i for i in np.where(ty == TY.index(t))[0] if fid[i] not in done]); q = np.bincount(lab[I]).astype(float); w = (1 / np.sqrt(np.maximum(q, 1)))[lab[I]]; S = rng.choice(I, int(n), replace=False, p=w / w.sum())
        for k in range(0, int(n), 40): key = f"{tag}-{t}-{k // 40}"; B[key] = [fid[i] for i in S[k:k + 40]]; J.append((key, B[key], str(out)))
    json.dump(B, open(f, "w"))
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, J))
    print(len(J), "張總覽")
