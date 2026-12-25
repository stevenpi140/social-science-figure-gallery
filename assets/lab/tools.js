// 所有工具的總覽，附給 AI Agent 的提示詞
{
const { L } = G;
const T = () => [
  [L('還不知道畫什麼', 'Not sure what to draw'), [
    ['choose', L('用一句話選圖', 'Pick a chart by finishing a sentence'), L('填完「我想讓讀者看到＿，資料是＿」，列出適合的畫法、真實範例和該避開的畫法。', 'Say what readers should see and what data you have; get suitable forms, real examples and what to avoid.')],
    ['brief', L('從摘要找圖', 'Start from an abstract'), L('貼上論文摘要，看主題最像的論文畫了哪些圖，排出你的 Fig. 1 到 Fig. 5。', 'Paste your abstract to see what similar papers drew, and sketch out your Figures 1 to 5.')],
    ['taste', L('二選一找風格', 'Pick by taste'), L('連續選十幾次「哪張比較像你要的」，找出你偏好的樣子，圖牆就能照你的口味排序。', 'Choose between pairs a dozen times; the gallery then sorts by your taste.')],
    ['guide', L('圖鑑', 'Chart guide'), L('89 種社會科學常見畫法：適合回答什麼、容易出什麼錯、用哪個套件。', '89 techniques used in social science: what each answers, common mistakes, which package.')],
    ['sea', L('圖海', 'Map of all figures'), L('全部的圖排成一面牆，長得像的放在一起，放大就能逛。', 'Every figure on one zoomable wall, look-alikes side by side.')]]],
  [L('手上有資料或圖', 'You have data or a figure'), [
    ['studio', L('試畫台', 'Drawing studio'), L('貼上 Stata、R 的估計結果或一份 CSV，同一份資料立刻畫成好幾種樣子，附 R、Stata、Python 程式碼。', 'Paste Stata or R output, or a CSV; see the same data drawn many ways, with R, Stata and Python code.')],
    ['check', L('草圖健檢與以圖找圖', 'Check a draft, search by image'), L('放一張圖或手繪草圖：檢查字級、色盲、灰階，找長得像的已發表圖，也能從截圖反查出處。', 'Drop a figure or draw a sketch: check type size, colour-blind and greyscale safety, find look-alikes or trace a screenshot.')],
    ['compare', L('比較桌', 'Comparison table'), L('把幾張圖並排，換成色盲、影印、投影、期刊版面的樣子看，或做五秒測試。', 'Put figures side by side and view them colour-blind, photocopied, projected or on a journal page, or run a five-second test.')],
    ['colour', L('配色', 'Colours'), L('用顏色找圖、檢查一組顏色能不能分辨、套到圖上預覽，也有各國政黨色。', 'Search by colour, test whether a palette can be told apart, preview it on a figure; party colours included.')],
    ['caption', L('圖說', 'Captions'), L('填空產生中英文圖說和替代文字，檢查缺了什麼，並看寫得完整的真實圖說。', 'Fill in the blanks for a caption and alt text, check what is missing, and see complete real ones.')]]],
  [L('準備投稿或討論', 'Submitting or discussing'), [
    ['journal', L('期刊畫風', 'Journal profile'), L('看一本期刊常用的圖型、字級、灰階比例和畫法，也能兩本對照。', 'Chart types, type size, greyscale share and techniques of a journal, or two compared.')],
    ['board', L('圖板', 'Board'), L('收藏的圖加筆記、排順序，用連結請共同作者投票，匯出 PowerPoint、Markdown、BibTeX。', 'Annotate and order saved figures, let co-authors vote by link, export to PowerPoint, Markdown or BibTeX.')]]],
];
const agent = () => `${L('請讀', 'Read')} ${new URL('llms.txt', location.href.split('#')[0])}${L('，從這個社會科學圖庫幫我找 5 張適合參考的圖。我的圖要呈現的是：＿＿＿。每張列出 DOI、圖號、為什麼適合，以及可用的色碼。', ' and find five figures in this social science gallery that I can use as references. My figure needs to show: ___. For each, give the DOI, figure number, why it fits, and its colours.')}`;
G.rooms.tools = { title: ['所有工具', 'All tools'], lede: ['都在瀏覽器裡執行，你貼上的資料和圖不會上傳。按 Ctrl+K 可以隨時叫出工具或跳到某種圖。', 'Everything runs in your browser; data and images you add are not uploaded. Press Ctrl+K anywhere to jump to a tool or chart type.'],
  render(el) {
    el.innerHTML = T().map(([h, l]) => `<section class="tl"><h3>${h}</h3><ul>${l.map(([k, n, d]) => `<li><a href="#do-${k}">${n}</a><p>${d}</p></li>`).join('')}</ul></section>`).join('')
      + `<section class="tl"><h3>${L('讓 AI Agent 幫你找', 'Let an AI agent search')}</h3><div><p>${G.isPublic() ? L('把提示詞貼給能上網的 AI，它會讀圖庫的 JSON 索引。', 'Paste the prompt into an AI that can browse; it reads the gallery’s JSON index.') : L('Agent 需要公開網址才讀得到索引。', 'Agents need a public address to read the index.')}</p><div class="acts"><button class="solid" id="ag">${L('複製提示詞', 'Copy prompt')}</button><a href="llms.txt">llms.txt</a><a href="api/manifest.json">manifest.json</a></div></div></section>`;
    el.querySelector('#ag').onclick = () => G.copy(agent());
  } };
}
