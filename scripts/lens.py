"""以圖找圖用的特徵：方向梯度、墨量、色彩、長直線。lens_fit.py 用它訓練小型網路，瀏覽器內就能算，使用者的圖不必上傳。
訓練時每張圖另做一份「草圖化」版本（去文字、去色、筆畫加粗），讓手繪草圖也找得到。輸出 cache/x/lens.npz。特徵算法與 assets/lab/lens.js 必須一致。"""
import json, sys, time, numpy as np, cv2, warnings; warnings.filterwarnings("ignore")
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; cv2.setNumThreads(1); S = 160
def letter(im, s=S):
    """等比縮放置中、補白；im 為 RGB float"""
    h, w = im.shape[:2]; k = s / max(h, w); nw, nh = max(1, round(w * k)), max(1, round(h * k)); r = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA); o = np.full((s, s, 3), 255, np.float32); x, y = (s - nw) // 2, (s - nh) // 2; o[y:y + nh, x:x + nw] = r; return o, w / h
def feat(im,ar):
    g=(im@np.array([.299,.587,.114],np.float32))/255; ink=np.maximum(1-g,0); gx=np.zeros_like(g); gy=np.zeros_like(g); gx[:,1:-1]=g[:,2:]-g[:,:-2]; gy[1:-1]=g[2:]-g[:-2]; m=np.hypot(gx,gy); a=np.mod(np.arctan2(gy,gx),np.pi)/np.pi*8; b0=np.floor(a).astype(int)%8; w=a-np.floor(a); out=[]
    for C in (16,5):
        H=np.zeros((C,C,8),np.float32); c=np.minimum((np.arange(S)*C)//S,C-1); yy,xx=np.meshgrid(c,c,indexing='ij'); np.add.at(H,(yy,xx,b0),m*(1-w)); np.add.at(H,(yy,xx,(b0+1)%8),m*w); out.append(np.sqrt(H/(S/C)**2*4).ravel())
    out.append(np.sqrt(ink.reshape(20,8,20,8).mean((1,3))).ravel()); mx,mn=im.max(2),im.min(2); sat=(mx-mn)/255; out.append(np.sqrt(sat.reshape(8,20,8,20).mean((1,3))).ravel()); d=np.maximum(mx-mn,1e-6); r,gg,b=im[...,0],im[...,1],im[...,2]
    hue=np.where(mx==r,((gg-b)/d)%6,np.where(mx==gg,(b-r)/d+2,(r-gg)/d+4)); hh=np.zeros(12,np.float32); np.add.at(hh,np.floor(hue.ravel()*2).astype(int)%12,sat.ravel()); out.append(np.sqrt(hh/(S*S)*8))
    out.append(np.sqrt(ink.mean(0).reshape(40,4).mean(1))); out.append(np.sqrt(ink.mean(1).reshape(40,4).mean(1)))
    # 長直線：各列、各行最長連續墨段（座標軸、格線、長條）
    k=(ink>.25)
    def runs(M):
        best=np.zeros(M.shape[0]); cur=np.zeros(M.shape[0]); n=np.zeros(M.shape[0]); prev=np.zeros(M.shape[0],bool)
        for j in range(M.shape[1]): c=M[:,j]; cur=np.where(c,cur+1,0); best=np.maximum(best,cur); n+=c&~prev; prev=c
        return best/M.shape[1],n/20
    for M in (k,k.T): a_,n_=runs(M); out+= [a_.reshape(40,4).max(1).astype(np.float32), n_.reshape(40,4).mean(1).astype(np.float32)]
    out.append(np.array([np.log(ar),float(ink.mean())*4,float(sat.mean())*4],np.float32)); return np.concatenate(out).astype(np.float32)
def sketch(im, seed):
    """去掉文字般的小元件，留下線條與色塊輪廓，加粗成手繪感"""
    r = np.random.default_rng(seed); h, w = im.shape[:2]; k = 256 / max(h, w); a = cv2.resize(im, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA); g = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY); e = ((255 - g.astype(int)) > 40).astype(np.uint8); fill = cv2.erode(e, np.ones((5, 5), np.uint8)); e[fill > 0] = 0
    n, l, st, _ = cv2.connectedComponentsWithStats(e, connectivity=8); keep = np.zeros(n, np.uint8)
    for i in range(1, n): x, y, ww, hh, s = st[i]; keep[i] = max(ww, hh) >= 13 or (max(ww, hh) >= 5 and s >= .55 * ww * hh and min(ww, hh) >= 4)
    m = keep[l]; t = int(r.integers(1, 3)); m = cv2.dilate(m, np.ones((t + 1, t + 1), np.uint8)); o = np.where(m[..., None] > 0, 20, 255).astype(np.float32); return np.repeat(o, 3, 2) if o.shape[2] == 1 else o
def one(a):
    n, k = a; im = cv2.cvtColor(cv2.imdecode(np.fromfile(str(R / f"img/{k}.webp"), np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float32); A, ar = letter(im); s = sketch(im, n); B, _ = letter(s); return feat(A, ar), feat(B, ar)
if __name__ == "__main__":
    t = time.time(); D = json.loads((R / "assets/data.js").read_text("utf8")[12:-1]); ids = [f[1] for f in D["figs"]]
    with ProcessPoolExecutor(6) as ex: o = list(ex.map(one, enumerate(ids), chunksize=64))
    np.savez(R / "cache/x/lens.npz", A=np.array([a for a, _ in o]), B=np.array([b for _, b in o])); print("特徵", o[0][0].shape, round(time.time() - t))
