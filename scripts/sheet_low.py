"""把信心不足的圖（data/low.json）全部排成總覽，附圖說開頭，不顯示分類器的猜測。用法：sheet_low.py <輸出夾>"""
import json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parent.parent; c, r, W, H = 8, 7, 235, 214
def sheet(a):
    s, items, out = a; S = Image.new("RGB", (c * W, r * H), "white"); g = ImageDraw.Draw(S); F = ImageFont.truetype("arialbd.ttf", 17); f = ImageFont.truetype("arial.ttf", 12)
    for i, (k, cap) in enumerate(items):
        x, y = i % c * W, i // c * H; im = Image.open(R / f"img/{k}.webp").convert("RGB"); im.thumbnail((W - 6, H - 38)); S.paste(im, (x + 3 + (W - 6 - im.width) // 2, y + 34))
        g.rectangle((x, y, x + 24, y + 19), fill="#c00"); g.text((x + 2, y), str(i), fill="white", font=F)
        for n, l in enumerate((cap[:36], cap[36:76])): g.text((x + (27 if n == 0 else 3), y + 2 + n * 15), l, fill="black", font=f)
        g.rectangle((x, y, x + W, y + H), outline="#999")
    S.save(Path(out) / f"{s:03d}.png")
if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); ids = json.load(open(R / "data/low.json")); q = set(ids)
    cap = {d["id"]: re.sub(r"^\W*(fig(ure|\.)?|graph|chart)\s*\.?\s*[\dA-Z.]*\W*", "", re.sub(r"\s+", " ", d["cap"]), flags=re.I) for d in map(json.loads, open(R / "data/images.jsonl", encoding="utf8")) if d["id"] in q}
    J = [(n // 56, [(k, cap[k]) for k in ids[n:n + 56]], str(out)) for n in range(0, len(ids), 56)]
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, J))
    print(len(J), "張總覽", len(ids), "張圖")
