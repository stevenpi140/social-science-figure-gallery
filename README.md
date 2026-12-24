# 社科論文圖庫 Social Science Figure Gallery

給社會科學研究者的論文圖參考庫：依圖型、研究方法、學科、期刊、年份與配色檢索已發表的圖，
看圖說與出處，複製 R／Stata／Python／CSS 色碼，並連到論文與複製資料。純靜態網站，不需建置工具。

構想來自 [CNS Paper Figure Gallery](https://github.com/daydayup-xq/cns-paper-figure-gallery)（MIT）。
介面與程式重新撰寫，分類改為社會科學的圖型與方法。

**網站：<https://stevenpi140.github.io/social-science-figure-gallery/>**

目前收錄 221 種期刊、12,352 篇論文、27,373 張圖。

## 使用

直接開上面的網址；也可以下載後在本機開 `index.html`，或在資料夾執行：

    python -m http.server 8765

網站由 GitHub Pages 從 `main` 分支根目錄提供，網站上限為 1 GB，目前約 550 MB。更新時：

    python -X utf8 scripts/build.py https://stevenpi140.github.io/social-science-figure-gallery/
    git add -A
    git add -f --pathspec-from-file=data/site-images.txt

`img/` 列在 `.gitignore`，因為本機還有未收錄的圖；`build.py` 會把網站用到的圖寫進 `data/site-images.txt`。

## 資料夾

| 位置 | 內容 |
|---|---|
| `assets/data.js` | 精簡索引，首頁載入 |
| `assets/detail/` | 圖說、作者、原圖網址，每 250 篇一檔，需要時才載入 |
| `img/` | 網頁尺寸的圖（寬 900 以內） |
| `api/`、`llms.txt` | 給 AI Agent 讀的索引 |
| `data/` | 標註與檢查結果；抓取的大型原始檔（`*.jsonl`、`*.npz`）不在 repo 裡，可用腳本重建 |
| `models/`、`.venv/` | 圖型分類用的 SigLIP 影像模型與執行環境，只有更新資料時用到，不在 repo 裡 |

## 更新資料

依序執行，每一步都可重跑續傳。標 * 的用 `.venv/Scripts/python`，其餘用 Python 3.10 以上（需 Pillow、NumPy、scikit-learn）。

    count_epmc.py → candidates.py → candidates_general.py    PMC 候選論文
    candidates_cup.py → candidates_cup2.py                    Cambridge 候選論文
    relevance.py                                              判斷是否為社會科學、指定學科
    harvest_pmc.py ／ harvest_cup.py                          取圖說與圖檔網址（Cambridge 為單線程低速）
    images.py                                                 下載、縮圖、量測配色
    embed.py * → sheet.py * → addlab.py                       算影像特徵、排總覽、寫入逐張標註
    predict.py *                                              其餘圖自動判定圖型
    check_dataverse.py                                        核對複製資料 DOI 的標題與作者
    build.py                                                  產生網站資料

## 資料說明

- 只收 CC BY 或 CC0 的文章。Cambridge 以文章頁標示為準，PMC 以資料集的授權欄位為準。
- 每篇最多 3 張圖（PLOS ONE 等大量刊登的期刊 2 張），第一版逐張標註的論文最多 4 張。
- 圖說提到「經許可轉載」、照片等字樣者排除；照片、純文字表格與螢幕截圖由標註或分類器排除。
- `data/labels.json` 是逐張看圖的標註，`data/pred.json` 是分類器的判定與信心；信心低於 0.6 的圖由 `sheet_low.py`、`addlow.py` 逐張看過再標（`data/low-labels.json`，已併入 `labels.json`）。
- 研究方法由標題與摘要的關鍵字判定。
- 複製資料連結只收論文中提到資料或程式可取得的段落；DOI 再與資料集標題、作者比對，`data/repl_drop.json` 列出已排除者。OSF、GitHub 的一般網址沒有比對標題。
- 色盲與灰階可分度，是用最多五個主色計算的估計值。
- 期刊涵蓋受 CC BY 出版比例影響，不是各學科的代表性樣本。

圖片著作權屬原作者，依 CC BY 4.0 使用，轉用時請標示出處。
