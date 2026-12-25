# 社科論文圖庫 Social Science Figure Gallery

給社會科學研究者的論文圖參考庫：依圖型、畫法、研究方法、學科、主題、地區、期刊與配色檢索已發表的圖，
並提供一組選圖工具，幫你決定自己的圖該怎麼畫。純靜態網站，不需建置工具，也沒有伺服器。

構想來自 [CNS Paper Figure Gallery](https://github.com/daydayup-xq/cns-paper-figure-gallery)（MIT）。
介面與程式重新撰寫，分類改為社會科學的圖型與方法。

**網站：<https://stevenpi140.github.io/social-science-figure-gallery/>**

目前收錄 221 種期刊、12,352 篇論文、27,373 張圖。

## 選圖工具

你貼上的資料和圖都在瀏覽器裡處理，不會上傳。

| 工具 | 做什麼 |
|---|---|
| 用一句話選圖 | 填完「想讓讀者看到什麼、手上是什麼資料」，列出適合的畫法與真實例子 |
| 從摘要找圖 | 貼上摘要，看主題最像的論文畫了哪些圖，排出 Fig. 1 到附錄 |
| 試畫台 | 貼上 Stata、R、statsmodels 的輸出、esttab／LaTeX 表格或 CSV，同一份資料畫成多種樣子，附 R、Stata、Python 程式碼；R 可直接在瀏覽器執行（[webR](https://docs.r-wasm.org/webr/latest/)） |
| 草圖健檢與以圖找圖 | 檢查字級、解析度、色盲與灰階；用圖或手繪草圖找長得像的已發表圖，也能從截圖反查出處 |
| 圖鑑 | 89 種畫法的用途、常見錯誤與套件，另有 8 組常見圖表改造前後 |
| 圖海 | 全部的圖依長相排成一面可縮放的牆 |
| 比較桌 | 並排、色盲、影印、投影、放進期刊版面、五秒測試 |
| 二選一找風格、配色、期刊畫風、圖說 | 學你的偏好；用顏色找圖並檢查分不分得開；看期刊慣用畫法；產生圖說與替代文字 |
| 圖板 | 收藏加筆記、用連結請共同作者投票，匯出 PowerPoint、Markdown、BibTeX、RIS |

## 使用

直接開上面的網址；也可以下載後在本機開 `index.html`，或在資料夾執行：

    python -m http.server 8765

網站由 GitHub Pages 從 `main` 分支根目錄提供，網站上限為 1 GB，目前約 800 MB。更新時：

    python -X utf8 scripts/build.py https://stevenpi140.github.io/social-science-figure-gallery/
    （圖有增減時，先重跑下面「選圖工具的資料」那一段）
    git add -A
    git add -f --pathspec-from-file=data/site-images.txt

`img/` 列在 `.gitignore`，因為本機還有未收錄的圖；`build.py` 會把網站用到的圖寫進 `data/site-images.txt`。

## 資料夾

| 位置 | 內容 |
|---|---|
| `assets/data.js` | 精簡索引，首頁載入 |
| `assets/detail/` | 圖說、作者、原圖網址，每 250 篇一檔，需要時才載入 |
| `assets/lab/` | 選圖工具，每個工具一個檔，用到才載入 |
| `assets/x/` | 選圖工具的資料：標籤、影像與主題向量、找圖模型、圖海磚塊 |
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

選圖工具的資料（圖的順序一變就要全部重跑，皆用 `.venv/Scripts/python`）：

    vectors.py → atlas_xy.py → atlas.py                       影像向量、t-SNE 座標、圖海磚塊
    semantic.py                                               主題向量與詞彙（從摘要找圖用）
    attrs.py ／ layouts.py ／ measure.py                      版面特徵、看圖判定的畫法、字級
    enrich.py                                                 整合成 assets/x/meta.js 與向量檔
    lens.py → sketches.py → lens_fit.py                       以圖找圖與手繪找圖的小型模型
    api.py                                                    把畫法、主題等欄位併入 api/ 與 llms.txt（需要 node）

## 資料說明

- 只收 CC BY 或 CC0 的文章。Cambridge 以文章頁標示為準，PMC 以資料集的授權欄位為準。
- 每篇最多 3 張圖（PLOS ONE 等大量刊登的期刊 2 張），第一版逐張標註的論文最多 4 張。
- 圖說提到「經許可轉載」、照片等字樣者排除；照片、純文字表格與螢幕截圖由標註或分類器排除。
- `data/labels.json` 是逐張看圖的標註，`data/pred.json` 是分類器的判定與信心；信心低於 0.6 的圖由 `sheet_low.py`、`addlow.py` 逐張看過再標（`data/low-labels.json`，已併入 `labels.json`）。
- 研究方法、主題與地區由標題與摘要的關鍵字判定。
- 畫法標籤來自圖說規則（`taxo.py`）與影像分類器（`layouts.py`），隨機抽查 64 張約 94% 正確；約一半的圖沒有畫法標籤。版面特徵由看圖標註 1,320 張訓練的分類器判定（`attrs.py`），抽查 156 張約 92% 正確，少見特徵會漏標。
- 以圖找圖：截圖反查原圖，500 張測試有 97% 排第一；找相似圖時，前 12 名約 58% 是同一種圖型。手繪找圖用程式模擬的草圖測試，前 12 名約 93% 同圖型，真人手繪會低一些。數字在 `data/lens-eval.json`。
- 試畫台的 38 種畫法，R（webR）、Stata 18、Python（matplotlib 3.11）的程式碼都用示範資料實際執行過。
- 複製資料連結只收論文中提到資料或程式可取得的段落；DOI 再與資料集標題、作者比對，`data/repl_drop.json` 列出已排除者。OSF、GitHub 的一般網址沒有比對標題。
- 色盲與灰階可分度，是用最多五個主色計算的估計值。
- 期刊涵蓋受 CC BY 出版比例影響，不是各學科的代表性樣本。

圖片著作權屬原作者，依 CC BY 4.0 使用，轉用時請標示出處。
