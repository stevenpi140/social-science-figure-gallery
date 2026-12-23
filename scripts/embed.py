"""用 SigLIP 影像模型替每張圖算特徵向量（在本機 GPU 執行），存 data/emb.npz；可續傳。圖等比縮放後補白成正方形。另取左右／上下裁切各一，保留細節。"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, onnxruntime as ort
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
S = ort.InferenceSession(str(ROOT / "models/siglip-vision.onnx"), providers=["DmlExecutionProvider", "CPUExecutionProvider"]); OUT = [o.name for o in S.get_outputs()]
def sq(im):
    w, h = im.size; k = 224 / max(w, h); im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS); c = Image.new("RGB", (224, 224), "white"); c.paste(im, ((224 - im.width) // 2, (224 - im.height) // 2)); return np.asarray(c, np.float32).transpose(2, 0, 1) / 127.5 - 1
def prep(p):
    im = Image.open(p).convert("RGB"); w, h = im.size
    a, b = ((0, 0, w * 55 // 100, h), (w * 45 // 100, 0, w, h)) if w >= h else ((0, 0, w, h * 55 // 100), (0, h * 45 // 100, w, h))
    return np.stack([sq(im), sq(im.crop(a)), sq(im.crop(b))])
def embed(paths, bs=16):
    out = []
    with ThreadPoolExecutor(6) as ex:
        for i in range(0, len(paths), bs):
            x = np.concatenate(list(ex.map(prep, paths[i:i + bs]))); o = S.run(None, {S.get_inputs()[0].name: x}); v = o[OUT.index("pooler_output")] if "pooler_output" in OUT else o[-1]
            v = v / np.linalg.norm(v, axis=1, keepdims=True); v = v.reshape(-1, 3, v.shape[-1]); out.append(np.concatenate([v[:, 0], v[:, 1:].mean(1)], 1).astype(np.float16))
    return np.concatenate(out)
def rows(f): return [json.loads(l) for l in open(ROOT / f"data/{f}", encoding="utf8")]
if __name__ == "__main__":
    f = ROOT / "data/emb.npz"; have = np.load(f, allow_pickle=False) if f.exists() else None; ids, E = (list(have["ids"]), [have["E"]]) if have is not None else ([], [])
    done = set(ids); t = time.time(); todo = [r["id"] for r in rows("images.jsonl") if "bad" not in r and r["id"] not in done]
    lim = float(sys.argv[1]) if len(sys.argv) > 1 else 100
    for i in range(0, len(todo), 512):
        if time.time() - t > lim: break
        c = todo[i:i + 512]; E.append(embed([ROOT / f"img/{x}.webp" for x in c])); ids += c
    np.savez(f, ids=np.array(ids), E=np.concatenate(E)); print(len(ids), "剩", len(todo) - (len(ids) - len(done)), f"{time.time()-t:.0f}s")
