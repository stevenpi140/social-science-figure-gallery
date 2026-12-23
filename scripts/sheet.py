"""排出待標註圖的總覽。用法：sheet.py <輸出夾> <批名> <張數> random|hard|check"""
import json, sys; import numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
from model import *
out, name, n, mode = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]; out.mkdir(parents=True, exist_ok=True)
d, I, ids, pos, E, L = data(); R = np.random.default_rng(abs(hash(name)) % 1000 if False else sum(map(ord, name))); C = [i for i in ids if i not in L and i in I]
if mode == "hard":
    m = train(d, I, pos, E, L); q = m.prob(E[[pos[i] for i in C]], [I[i]["cap"] for i in C]); s = np.sort(q, 1); u = 1 - (s[:, -1] - s[:, -2]); C = [C[k] for k in R.choice(len(C), n, replace=False, p=u ** 3 / (u ** 3).sum())]
elif mode == "check":                                   # 從會收錄的自動分類圖隨機抽樣，供盲測
    p = json.load(open(D / "pred.json")); C = [i for i in C if p[i][1] >= .6 and p[i][0] != "-"]; C = [C[k] for k in R.choice(len(C), n, replace=False)]; json.dump({i: p[i] for i in C}, open(D / f"check-{name}.json", "w"))
else: C = [C[k] for k in R.choice(len(C), n, replace=False)]
json.dump(C, open(D / f"batch-{name}.json", "w")); F = ImageFont.truetype("arialbd.ttf", 22); c, r, W, H = 8, 7, 235, 200
def sheet(s):
    S = Image.new("RGB", (c * W, r * H), "white"); g = ImageDraw.Draw(S)
    for i, f in enumerate(C[s:s + c * r]):
        im = Image.open(D.parent / f"img/{f}.webp").convert("RGB"); im.thumbnail((W - 6, H - 26)); x, y = i % c * W, i // c * H; S.paste(im, (x + 3, y + 24)); g.rectangle((x, y, x + 46, y + 22), fill="#c00"); g.text((x + 3, y - 1), str(s + i), fill="white", font=F); g.rectangle((x, y, x + W, y + H), outline="#bbb")
    S.save(out / f"{name}-{s // (c * r):02d}.png")
with ThreadPoolExecutor(6) as ex: list(ex.map(sheet, range(0, n, c * r)))
print(n, "張")
