"""從 data/low-labels.json 隨機抽樣放大重看。用法：recheck.py <輸出夾> <張數> <種子>"""
import json, sys, random, textwrap; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parent.parent; out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); n = int(sys.argv[2]); ids = random.Random(int(sys.argv[3])).sample(json.load(open(R / "data/low.json")), n); json.dump(ids, open(R / "data/recheck.json", "w"))
q = set(ids); cap = {d["id"]: d["cap"] for d in map(json.loads, open(R / "data/images.jsonl", encoding="utf8")) if d["id"] in q}; F = ImageFont.truetype("arialbd.ttf", 20); f = ImageFont.truetype("arial.ttf", 13); c, r, W, H = 6, 4, 320, 330
for s in range(0, n, c * r):
    S = Image.new("RGB", (c * W, r * H), "white"); g = ImageDraw.Draw(S)
    for i, k in enumerate(ids[s:s + c * r]):
        x, y = i % c * W, i // c * H; im = Image.open(R / f"img/{k}.webp").convert("RGB"); im.thumbnail((W - 6, H - 72)); S.paste(im, (x + 3, y + 68)); g.text((x + 4, y + 2), str(i), fill="#c00", font=F)
        for j, l in enumerate(textwrap.wrap(cap[k], 46)[:4]): g.text((x + (32 if j == 0 else 4), y + 3 + j * 15), l[:42 if j == 0 else 46], fill="black", font=f)
        g.rectangle((x, y, x + W, y + H), outline="#999")
    S.save(out / f"{s // 24}.png")
