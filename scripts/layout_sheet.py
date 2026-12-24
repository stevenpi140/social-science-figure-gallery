"""抽樣排總覽，標註版型、單格或多格、有無不確定性。依分群分層抽樣，讓少見的長相也抽得到。用法：layout_sheet.py <輸出夾>"""
import json, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parent.parent; N = dict(framework=3, design=2, formal=2, coef=3, margins=3, trend=4, compare=3, dist=2, scatter=2, share=2, map=2, matrix=1, network=1, multi=1); c, r, W, H = 8, 7, 235, 186
def sheet(a):
    name, ids, out = a; S = Image.new("RGB", (c * W, r * H), "white"); g = ImageDraw.Draw(S); F = ImageFont.truetype("arialbd.ttf", 17)
    for i, k in enumerate(ids):
        x, y = i % c * W, i // c * H; im = Image.open(R / f"img/{k}.webp").convert("RGB"); im.thumbnail((W - 6, H - 6)); S.paste(im, (x + 3 + (W - 6 - im.width) // 2, y + 3 + (H - 6 - im.height) // 2)); g.rectangle((x, y, x + 24, y + 19), fill="#c00"); g.text((x + 2, y), str(i), fill="white", font=F); g.rectangle((x, y, x + W, y + H), outline="#999")
    S.save(Path(out) / f"{name}.png")
if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); ty = np.array([f[4] for f in D["figs"]]); fid = [f[1] for f in D["figs"]]; lab = np.load(R / "cache/x/km.npz")["_lab"]; rng = np.random.default_rng(11); B, J = {}, []
    for t, (name, n) in enumerate(N.items()):
        I = np.where(ty == t)[0]; q = np.bincount(lab[I]).astype(float); w = (1 / np.sqrt(q))[lab[I]]; S = rng.choice(I, 56 * n, replace=False, p=w / w.sum())
        for k in range(n): key = f"{name}-{k}"; B[key] = [fid[i] for i in S[k * 56:k * 56 + 56]]; J.append((key, B[key], str(out)))
    json.dump(B, open(R / "data/layout-batch.json", "w"))
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, J))
    print(len(J), "張總覽")
