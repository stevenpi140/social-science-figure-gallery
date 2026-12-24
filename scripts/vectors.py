"""把 SigLIP 特徵降維、量化成瀏覽器能載入的大小。輸出 cache/x/vec.npz（完整 PCA）供後續腳本使用。"""
import json, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parent.parent
def load():
    D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); a, b = np.load(R / "data/emb.npz"), np.load(R / "data/seed.npz")
    ix = {k: (0, i) for i, k in enumerate(a["ids"])}; ix.update({"v1/" + k.split("/")[-1]: (1, i) for i, k in enumerate(b["ids"])}); A, B = a["E"], b["E"]; ids = [f[1] for f in D["figs"]]
    miss = [i for i in ids if i not in ix]; assert not miss, miss[:5]
    E = np.stack([(A, B)[ix[i][0]][ix[i][1]] for i in ids]).astype(np.float32); return D, ids, E
if __name__ == "__main__":
    import time; t = time.time(); D, ids, E = load(); print(E.shape, time.time() - t)
    H = E[:, :768], E[:, 768:]; H = [h / np.linalg.norm(h, axis=1, keepdims=True) for h in H]; X = np.concatenate([H[0], .6 * H[1]], 1); X -= X.mean(0); 
    C = X.T @ X / len(X); w, V = np.linalg.eigh(C); V = V[:, ::-1]; w = w[::-1]; P = X @ V[:, :256]; print("解釋量", [(k, round(float(w[:k].sum() / w.sum()), 3)) for k in (32, 48, 64, 96, 128, 256)])
    np.savez(R / "cache/x/vec.npz", P=P.astype(np.float32), w=w[:256], mean=E.mean(0), V=V[:, :256].astype(np.float32)); 
    ty = np.array([f[4] for f in D["figs"]]); pa = np.array([f[2] for f in D["figs"]]); rng = np.random.default_rng(0); Q = rng.choice(len(X), 1500, replace=False)
    n = lambda Z: Z / np.linalg.norm(Z, axis=1, keepdims=True)
    def top(Z, k=20):
        S = Z[Q] @ Z.T
        for a, q in enumerate(Q): S[a, pa == pa[q]] = -9
        return np.argpartition(-S, k, 1)[:, :k]
    ref = top(n(X)); f = lambda T: np.mean([len(set(a) & set(b)) / 20 for a, b in zip(ref, T)]), 
    print("完整向量 鄰居同圖型", np.mean(ty[ref] == ty[Q][:, None]))
    for d in (32, 48, 64, 96, 128):
        for pw in (0, .25):
            Z = n(P[:, :d] / (w[:d] ** pw)); q8 = np.clip(np.round(Z / np.abs(Z).max(1, keepdims=True) * 127), -127, 127); T = top(n(q8)); print(d, pw, "與完整前20重疊", round(np.mean([len(set(a) & set(b)) / 20 for a, b in zip(ref, T)]), 3), "同圖型", round(float(np.mean(ty[T] == ty[Q][:, None])), 3))
