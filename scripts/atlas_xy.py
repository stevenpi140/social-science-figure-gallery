"""t-SNE 把全庫圖片排到平面上（相似的靠近，同圖型略為聚攏），輸出 cache/x/xy.npy"""
import json, time, numpy as np
from pathlib import Path
from sklearn.manifold import TSNE
R = Path(__file__).resolve().parent.parent; t = time.time()
P = np.load(R / "cache/x/vec.npz")["P"][:, :64]; P = P / np.linalg.norm(P, axis=1, keepdims=True); ty = np.array([f[4] for f in json.loads((R / "assets/data.js").read_text("utf8")[12:-1])["figs"]])
X = np.concatenate([P, .33 * np.eye(14, dtype=np.float32)[ty]], 1).astype(np.float32)
xy = TSNE(perplexity=35, init="pca", learning_rate="auto", max_iter=1000, n_jobs=8, random_state=3, verbose=1).fit_transform(X); np.save(R / "cache/x/xy.npy", xy); print(xy.shape, xy.min(0), xy.max(0), round(time.time() - t), "s")
