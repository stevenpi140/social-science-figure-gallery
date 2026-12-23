{
const { journals, curated, updated, chunk } = window.DATA, TX = window.TX, PNG = 'https://pmc-oa-opendata.s3.amazonaws.com/';
const papers = window.DATA.papers.map(([t, j, d, y, m, a, na, doi, pmc, c, r, me], i) => ({ i, t, j, d, y, m, a: a.split('|'), na, doi, pmc: pmc && 'PMC' + pmc, c, r, me: me ? me.split(',') : [] }));
const TY = Object.keys(TX.types), CONCEPT = ['framework', 'design', 'formal'], FAM = Object.keys(TX.fam);
const figs = window.DATA.figs.map(([id, file, p, n, ty, w, h, pal, fam, bits]) => ({ id, f: file, p, n, ty: TY[ty], s: ty < 3 ? 'concept' : 'results', w, h, pal: pal.match(/.{6}/g).map(x => '#' + x), fam: FAM[fam], cb: !!(bits & 1), gr: !!(bits & 2), seen: !!(bits & 4), cap: '', u: '' }));
const $ = s => document.querySelector(s), store = { get(k, d) { try { return JSON.parse(localStorage.getItem('ssfg-' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('ssfg-' + k, JSON.stringify(v)) } catch {} } };
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
let en = store.get('lang', 'zh') === 'en';
const L = (zh, e) => en ? e : zh, N = o => o[en ? 1 : 0];
const byId = new Map(figs.map(f => [f.id, f])), byFile = new Map(figs.map(f => [f.f, f]));
const ofPaper = papers.map(() => []);
const index = f => f.text = [f.P.t, f.cap, f.P.a.join(' '), f.J.n, f.P.doi, f.P.y, ...TX.types[f.ty].slice(0, 2), ...TX.disc[f.P.d], ...f.P.me.flatMap(m => TX.me[m])].join(' ').toLowerCase();
figs.forEach((f, i) => { f.P = papers[f.p]; f.i = i; f.J = journals[f.P.j]; ofPaper[f.p].push(f); index(f); });
// 圖說、完整作者與原圖網址分批放在 assets/detail/，開圖時先載該批，首屏之後再於背景補齊供全文搜尋
const got = {}, detail = n => got[n] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = `assets/detail/${String(n).padStart(2, '0')}.js`; s.onload = () => { const d = window.DETAIL[n]; delete window.DETAIL[n];
  d.a.forEach((a, k) => { const p = papers[n * chunk + k]; p.a = a; ofPaper[p.i].forEach((f, q) => { [f.cap, f.u] = d.f[k][q]; f.u = f.u.replace(/^~/, PNG); index(f); }); }); s.remove(); ok(); }; s.onerror = () => { delete got[n]; s.remove(); no(); }; document.head.append(s); });
const need = l => Promise.all([...new Set(l.map(f => f.p / chunk | 0))].map(detail));
let full = false; const loadAll = async () => { for (let n = 0; n * chunk < papers.length; n++) { try { await detail(n); } catch {} await new Promise(r => setTimeout(r, 30)); } full = true; hit = null; if (S.q) draw(); };

let saved = new Set(store.get('saved', []).filter(id => byId.has(id))), board = null;
const S = { sec: null, ty: null, q: '', j: '', d: null, me: null, tier: null, y: null, fam: null, r: false, cb: false, gr: false, saved: false, sort: 'mix', view: store.get('view', 'masonry') };
const fresh = { sec: null, ty: null, q: '', j: '', d: null, me: null, tier: null, y: null, fam: null, r: false, cb: false, gr: false, saved: false };
const TEST = { sec: (f, v) => f.s === v, ty: (f, v) => f.ty === v, j: (f, v) => f.P.j === v, d: (f, v) => f.P.d === v, me: (f, v) => f.P.me.includes(v), tier: (f, v) => f.J.tier === v, y: (f, v) => f.P.y === v, fam: (f, v) => f.fam === v,
  r: f => !!f.P.r, cb: f => f.cb, gr: f => f.gr, saved: f => saved.has(f.id), q: (f, v) => { if (hit?.q !== v) { const w = v.toLowerCase().split(/\s+/); hit = { q: v, s: new Set(figs.filter(x => w.every(y => x.text.includes(y)))) }; } return hit.s.has(f); } };
let hit = null; const match = skip => { const on = Object.keys(TEST).filter(k => S[k] && !skip?.includes(k)); return figs.filter(f => (!board || board.has(f.id)) && on.every(k => TEST[k](f, S[k]))); };

// 預設排序：旗艦優先，並讓不同期刊與圖型交錯，避免同一篇連續出現
let seed = 7; const rnd = n => { let x = Math.imul(n + 1, 2654435761) ^ Math.imul(seed, 1597334677); x ^= x >>> 15; x = Math.imul(x, 2246822519); return ((x ^ x >>> 13) >>> 0) / 4294967296; };
const rank = {}; figs.forEach(f => { const k = f.p; f.nth = rank[k] = (rank[k] ?? -1) + 1; });
const SORT = { mix: ['交錯瀏覽', 'Mixed', f => f.nth * 1.1 + (f.J.tier === 'flagship' ? 0 : .3) + (f.fam === 'gray' ? .5 : 0) + rnd(f.i)], y: ['最新發表', 'Newest', f => -(f.P.y * 12 + (f.P.m || 0))], c: ['引用最多', 'Most cited', f => -f.P.c], j: ['依期刊', 'By journal', f => f.J.n] };
const order = l => { const g = SORT[S.sort][2]; return l.map(f => [g(f), f]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1].i - b[1].i).map(x => x[1]); };

let list = [], shown = 0, cols = [], hs = [];
const tag = f => `${N(TX.types[f.ty])}${L('，', ', ')}${N(TX.disc[f.P.d])}`;
const date = p => p.y + (p.m ? '-' + String(p.m).padStart(2, '0') : '');
const who = p => p.na > 2 ? p.a[0] + ' et al.' : p.a.join(' & ');
const sw = (pal, big) => `<div class="sw${big ? ' big' : ''}">${pal.map(c => `<button data-hex="${c}" style="background:${c};color:${parseInt(c.slice(1, 3), 16) * .3 + parseInt(c.slice(3, 5), 16) * .59 + parseInt(c.slice(5), 16) * .11 > 140 ? '#000' : '#fff'}" aria-label="${L('複製', 'Copy')} ${c}" title="${c}">${big ? c : ''}</button>`).join('')}</div>`;
const star = f => `<button class="star" data-star="${f.id}" aria-pressed="${saved.has(f.id)}" aria-label="${L('收藏', 'Save')}">${saved.has(f.id) ? '★' : '☆'}</button>`;
// 一般網站直接讀 img/；打包版（assets/packs.js）改由 data-f 載入
const src = f => window.PACKS ? `data-f="${esc(f.f)}"` : `src="img/${esc(f.f)}.webp"`;
const pic = f => `<button class="pic" data-open="${f.id}" aria-label="${L('開啟', 'Open')} ${esc(f.P.t)} Fig. ${esc(f.n)}"><img ${src(f)} width="${f.w}" height="${f.h}" loading="lazy" decoding="async" alt="${esc(N(TX.types[f.ty]) + L('：', ': ') + f.P.t)}"></button>`;
const card = f => `<article>${pic(f)}<div class="info"><p class="src"><b>${esc(f.J.n)}</b><span>${date(f.P)}</span>${star(f)}</p>
<h3><button data-open="${f.id}" tabindex="-1">${esc(f.P.t)}</button></h3><p class="tags">${esc(who(f.P))}${L('，', ', ')}Fig. ${esc(f.n)}<br>${tag(f)}${f.P.r ? L('，附複製資料', ', replication data') : ''}</p>${sw(f.pal)}</div></article>`;

function wall() {
  const w = $('#wall').clientWidth, min = S.view === 'compact' ? 170 : 300, n = Math.max(S.view === 'compact' ? 2 : 1, Math.floor((w + 16) / (min + 16)));
  $('#wall').className = 'v-' + S.view; $('#wall').innerHTML = '<div></div>'.repeat(n);
  cols = [...$('#wall').children]; hs = cols.map(() => 0); shown = 0; grow();
}
function grow() {
  const cw = cols[0].clientWidth, buf = cols.map(() => '');
  for (const f of list.slice(shown, shown + (S.view === 'compact' ? 60 : 30))) {
    const c = hs.indexOf(Math.min(...hs)); buf[c] += card(f);
    hs[c] += S.view === 'grid' ? 440 : cw * f.h / f.w + (S.view === 'compact' ? 8 : 200); shown++;
  }
  cols.forEach((c, i) => buf[i] && c.insertAdjacentHTML('beforeend', buf[i]));
}
const seen = new IntersectionObserver(e => { if (e[0].isIntersecting && shown < list.length) { grow(); seen.unobserve($('#sentinel')); seen.observe($('#sentinel')); } }, { rootMargin: '900px' });

const tally = (l, k) => { const n = {}; l.forEach(f => [].concat(k(f)).forEach(v => n[v] = (n[v] || 0) + 1)); return n; };
const chip = (k, v, label, n, dot) => `<button class="chip" data-k="${k}" data-v="${v}" aria-pressed="${S[k] === v}" ${n || S[k] === v ? '' : 'disabled'}>${dot ? `<i style="background:${dot}"></i>` : ''}${label}<small>${(n || 0).toLocaleString()}</small></button>`;
const row = (label, k, o, key, dots, wide) => { const n = tally(match([k]), key); return `<div class="row${wide ? ' w' : ''}"><span>${label}</span><div>${Object.entries(o).map(([v, x]) => chip(k, v, N(x), n[v], dots && x[2])).join('')}</div></div>`; };
function draw() {
  const focus = document.activeElement?.dataset?.k && [document.activeElement.dataset.k, document.activeElement.dataset.v];
  list = order(match());
  const tn = tally(match(['ty', 'sec']), f => f.ty), sn = tally(match(['ty', 'sec']), f => f.s), concept = CONCEPT, sx = $('#types').scrollLeft;
  const group = (s, label, keys) => `<div class="tg"><button data-k="sec" data-v="${s}" aria-pressed="${S.sec === s && !S.ty}">${label}<b>${(sn[s] || 0).toLocaleString()}</b></button><div class="tiles">${keys.map(t => `<button data-k="ty" data-v="${t}" aria-pressed="${S.ty === t}"><svg viewBox="0 0 54 40" aria-hidden="true">${TX.types[t][2]}</svg>${N(TX.types[t])}<b>${(tn[t] || 0).toLocaleString()}</b></button>`).join('')}</div></div>`;
  $('#types').innerHTML = group('concept', L('概念與研究設計', 'Concepts and design'), concept) + group('results', L('實證結果', 'Empirical results'), Object.keys(TX.types).filter(t => !concept.includes(t))); $('#types').scrollLeft = sx;
  const yn = tally(match(['y']), f => f.P.y), all = match(), jn = tally(match(['j']), f => f.P.j);
  $('#filters').innerHTML = row(L('學科', 'Discipline'), 'd', TX.disc, f => f.P.d, false, true) + row(L('研究方法', 'Method'), 'me', TX.me, f => f.P.me, false, true) + row(L('期刊類別', 'Journal'), 'tier', TX.tier, f => f.J.tier)
    + `<div class="row"><span>${L('年份', 'Year')}</span><div>${[...new Set(papers.map(p => p.y))].sort((a, b) => b - a).map(y => chip('y', y, y, yn[y])).join('')}</div></div>`
    + row(L('主色', 'Main colour'), 'fam', TX.fam, f => f.fam, true)
    + `<div class="row"><span>${L('可用性', 'Usability')}</span><div>${['r', 'cb', 'gr'].map(k => chip(k, true, N(TX.flag[k]), all.filter(f => TEST[k](f)).length)).join('')}</div></div>`;
  $('#journal').innerHTML = `<option value="">${L('全部期刊', 'All journals')}</option>` + Object.entries(TX.disc).map(([d, x]) => [d, N(x)]).concat([['general', N(TX.tier.general)]]).map(([d, label]) => { const l = Object.entries(journals).filter(([k, j]) => j.d === d && (jn[k] || S.j === k)).sort((a, b) => a[1].n.localeCompare(b[1].n)); return l.length ? `<optgroup label="${label}">${l.map(([k, j]) => `<option value="${k}" ${S.j === k ? 'selected' : ''}>${esc(j.n)} (${jn[k] || 0})</option>`).join('')}</optgroup>` : ''; }).join('');
  const nm = { sec: v => v === 'concept' ? L('概念與研究設計', 'Concepts and design') : L('實證結果', 'Empirical results'), ty: v => N(TX.types[v]), j: v => journals[v].n, d: v => N(TX.disc[v]), me: v => N(TX.me[v]), tier: v => N(TX.tier[v]), y: v => v, fam: v => N(TX.fam[v]), q: v => `「${v}」`, r: () => N(TX.flag.r), cb: () => N(TX.flag.cb), gr: () => N(TX.flag.gr), saved: () => N(TX.flag.saved) };
  const on = Object.keys(nm).filter(k => S[k]);
  $('#active').innerHTML = (board ? `<button data-off="board">${L('分享的圖板', 'Shared board')} ×</button>` : '') + on.map(k => `<button data-off="${k}">${esc(nm[k](S[k]))} ×</button>`).join('') + (on.length + !!board > 1 ? `<button data-off="all">${L('全部清除', 'Clear all')}</button>` : '');
  const np = new Set(list.map(f => f.p)).size;
  $('#count').textContent = L(`${list.length.toLocaleString()} 張圖，出自 ${np.toLocaleString()} 篇論文${S.q && !full ? '（圖說載入中，結果會再增加）' : ''}`, `${list.length.toLocaleString()} figures from ${np.toLocaleString()} papers${S.q && !full ? ' (captions still loading; more may appear)' : ''}`);
  $('#more').textContent = L('篩選', 'Filters') + (on.length ? ` (${on.length})` : '');
  $('#empty').hidden = !!list.length; wall();
  if (focus) document.querySelector(`[data-k="${focus[0]}"][data-v="${focus[1]}"]`)?.focus({ preventScroll: true });
}
const reset = () => { Object.assign(S, fresh); board = null; $('#q').value = ''; if (/^#set-/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search); draw(); };

function statics() {
  document.documentElement.lang = en ? 'en' : 'zh-Hant-TW';
  document.querySelectorAll('[data-en]').forEach(e => { e.dataset.zh ??= e.textContent; e.textContent = en ? e.dataset.en : e.dataset.zh; });
  document.querySelectorAll('[data-en-ph]').forEach(e => { e.dataset.zhPh ??= e.placeholder; e.placeholder = en ? e.dataset.enPh : e.dataset.zhPh; });
  $('#lang').textContent = en ? '中文' : 'English'; $('#lang').lang = en ? 'zh-Hant' : 'en';
  const ys = papers.map(p => p.y);
  $('#lede').textContent = L(`畫圖之前，先看 APSR、BJPS、Nature Human Behaviour 等 ${Object.keys(journals).length} 種期刊怎麼畫。${papers.length.toLocaleString()} 篇開放取用論文、${figs.length.toLocaleString()} 張圖，選一種圖型開始。`, `See how ${Object.keys(journals).length} journals, from the APSR and BJPS to Nature Human Behaviour, draw their figures. ${figs.length.toLocaleString()} figures from ${papers.length.toLocaleString()} open-access papers. Start with a chart type.`);
  $('#sort').innerHTML = Object.entries(SORT).map(([k, v]) => `<option value="${k}" ${S.sort === k ? 'selected' : ''}>${N(v)}</option>`).join('');
  $('#view').innerHTML = [['masonry', '瀑布', 'Masonry'], ['grid', '等高', 'Even'], ['compact', '圖牆', 'Wall']].map(v => `<button data-view="${v[0]}" aria-pressed="${S.view === v[0]}">${L(v[1], v[2])}</button>`).join('');
  $('#how').textContent = window.DATA.how[en ? 1 : 0];
  $('#upd').textContent = L('資料更新：', 'Updated ') + updated; $('#saved-n').textContent = saved.size;
}

let tt; const toast = m => { const t = $('#toast'), d = document.querySelector('dialog[open]'); (d || document.body).append(t); t.textContent = m; t.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => t.classList.remove('on'), 1800); };
const copy = async (s, m) => { try { await navigator.clipboard.writeText(s); toast(m || L('已複製', 'Copied')); } catch { const a = document.createElement('textarea'); a.value = s; (document.querySelector('dialog[open]') || document.body).append(a); a.select(); const ok = document.execCommand('copy'); a.remove(); toast(ok ? m || L('已複製', 'Copied') : L('瀏覽器不允許複製', 'Copy was blocked')); } };
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(' ');
const cite = f => `${f.J.n} ${f.P.y}, Fig. ${f.n}, https://doi.org/${f.P.doi}`;
const code = {
  R: f => `# ${cite(f)}\nlibrary(ggplot2)\npal <- c(${f.pal.map(c => `"${c}"`).join(', ')})\n# + scale_colour_manual(values = pal) + scale_fill_manual(values = pal)`,
  Stata: f => `* ${cite(f)}\n${f.pal.map((c, i) => `local c${i + 1} "${rgb(c)}"`).join('\n')}\n* twoway (scatter y x, mcolor("\`c1'")) (lfit y x, lcolor("\`c2'"))`,
  Python: f => `# ${cite(f)}\nimport matplotlib.pyplot as plt\npal = [${f.pal.map(c => `"${c}"`).join(', ')}]\nplt.rcParams["axes.prop_cycle"] = plt.cycler(color=pal)`,
  CSS: f => `/* ${cite(f)} */\n:root {\n${f.pal.map((c, i) => `  --c${i + 1}: ${c};`).join('\n')}\n}`,
};
const names = p => p.a.map(n => { const w = n.trim().split(/\s+/); return [w.pop(), w]; });
const apa = p => { const a = names(p).map(([l, g]) => l + (g.length ? ', ' + g.map(x => x[0] + '.').join(' ') : '')), s = p.na > p.a.length ? a.join(', ') + ', et al.' : a.length > 1 ? a.slice(0, -1).join(', ') + ', & ' + a.at(-1) : a[0]; return `${s} (${p.y}). ${p.t}. ${journals[p.j].n}. https://doi.org/${p.doi}`; };
const bib = p => `@article{${names(p)[0][0].normalize('NFD').replace(/[^A-Za-z]/g, '')}${p.y},\n  title = {${p.t}},\n  author = {${names(p).map(([l, g]) => g.length ? l + ', ' + g.join(' ') : l).join(' and ')}${p.na > p.a.length ? ' and others' : ''}},\n  journal = {${journals[p.j].n}},\n  year = {${p.y}},\n  doi = {${p.doi}}\n}`;
const credit = f => L(`圖片來源：${who(f.P)}（${f.P.y}），〈${f.P.t}〉，${f.J.n}，Fig. ${f.n}，https://doi.org/${f.P.doi}。授權：CC BY 4.0。`, `Source: ${who(f.P)} (${f.P.y}), “${f.P.t}”, ${f.J.n}, Fig. ${f.n}, https://doi.org/${f.P.doi}. Licensed under CC BY 4.0.`);
const prompt = f => L(`請用 R（ggplot2）幫我的資料畫一張「${N(TX.types[f.ty])}」，版面參考下面這張已發表的圖，不要照抄它的數據或文字。\n\n參考圖：${f.P.t}，${f.J.n}（${f.P.y}），Fig. ${f.n}\nDOI：https://doi.org/${f.P.doi}\n原圖：${f.u}\n圖說：${f.cap}\n配色：${f.pal.join('、')}\n\n這類圖要做到：\n${TX.check[f.ty][0].map(x => '- ' + x).join('\n')}\n- 紅綠色盲與黑白列印都要能分辨，必要時加上線型或形狀\n- 白底、無多餘格線，字級適合期刊單欄寬度（約 8.5 公分）\n\n先問我資料欄位、模型與要強調的比較，再寫程式碼。`,
  `Draw a “${N(TX.types[f.ty])}” figure for my own data in R (ggplot2). Take the layout from the published figure below; do not copy its data or text.\n\nReference: ${f.P.t}, ${f.J.n} (${f.P.y}), Fig. ${f.n}\nDOI: https://doi.org/${f.P.doi}\nImage: ${f.u}\nCaption: ${f.cap}\nPalette: ${f.pal.join(', ')}\n\nRequirements:\n${TX.check[f.ty][1].map(x => '- ' + x).join('\n')}\n- Readable with red-green colour blindness and in greyscale; add line types or shapes if needed\n- White ground, no spare gridlines, type sized for a single journal column (about 8.5 cm)\n\nAsk me about my variables, model and key comparison before writing code.`);

let cur = null;
async function open(id, push = true) {
  const f = cur = byId.get(id); if (!f.cap) try { await need([f]); } catch { toast(L('圖說載入失敗，請重新整理', 'Could not load the caption; please reload')); } if (cur !== f) return;
  const p = f.P, sib = ofPaper[f.p], k = list.indexOf(f), was = $('#lb').open;
  const via = p.pmc ? 'PMC' : 'Cambridge Core';
  $('#lb').innerHTML = `<div class="stage"><img ${src(f)} alt="${esc(f.cap.slice(0, 200))}" width="${f.w}" height="${f.h}" style="height:auto"></div><div class="meta">
<div class="ctl"><span>${k >= 0 ? `${k + 1} / ${list.length}` : ''}</span>${star(f)}<button data-go="-1" ${k > 0 ? '' : 'disabled'} aria-label="${L('上一張', 'Previous')}">←</button><button data-go="1" ${k >= 0 && k < list.length - 1 ? '' : 'disabled'} aria-label="${L('下一張', 'Next')}">→</button><button class="x" data-close aria-label="${L('關閉', 'Close')}">×</button></div>
<p class="mut">${esc(f.J.n)}${L('，', ', ')}${date(p)}</p><h2 id="lb-t">${esc(p.t)}</h2><p class="mut">${esc(p.a.join(', '))}${p.na > p.a.length ? ' et al.' : ''}</p>
<p class="mut">${tag(f)}${f.seen ? '' : L('（圖型為自動分類）', ' (chart type assigned automatically)')}${p.me.length ? L('，', ', ') + p.me.map(m => N(TX.me[m])).join(L('、', ', ')) : ''}</p>
<div class="acts"><a class="solid" href="https://doi.org/${esc(p.doi)}" target="_blank" rel="noopener">${L('讀論文', 'Read paper')}</a><a href="${esc(f.u)}" target="_blank" rel="noopener">${L('原圖', 'Original image')}</a>${p.r ? `<a href="${esc(p.r)}" target="_blank" rel="noopener">${L('複製資料', 'Replication data')}</a>` : ''}${p.pmc ? `<a href="https://pmc.ncbi.nlm.nih.gov/articles/${esc(p.pmc)}/" target="_blank" rel="noopener">PMC</a>` : ''}</div>
<h3>Fig. ${esc(f.n)}</h3><p class="cap">${esc(f.cap)}</p>
${sib.length > 1 ? `<h3>${L('同一篇的其他圖', 'More from this paper')}</h3><div class="sibs">${sib.map(x => `<button data-open="${x.id}" aria-current="${x === f}" aria-label="Fig. ${esc(x.n)}"><img ${src(x)} alt="" loading="lazy"></button>`).join('')}</div>` : ''}
<h3>${L('配色', 'Palette')}</h3>${sw(f.pal, true)}<p class="mut" style="margin-top:8px">${f.cb ? L('紅綠色盲下主色仍可分', 'Main colours stay distinct with red-green colour blindness') : L('紅綠色盲下有些主色相近，建議加線型或形狀', 'Some main colours look alike with red-green colour blindness; add line types or shapes')}${L('；', '; ')}${f.gr ? L('黑白列印也可分。', 'also distinct in greyscale.') : L('黑白列印不易區分。', 'hard to tell apart in greyscale.')}</p>
<div class="acts">${Object.keys(code).map(c => `<button data-code="${c}">${c}</button>`).join('')}</div>
<h3>${L('畫這種圖要交代的事', 'What this kind of figure should tell readers')}</h3><ul>${TX.check[f.ty][en ? 1 : 0].map(x => `<li>${x}</li>`).join('')}</ul>
<h3>${L('引用與重製', 'Cite and adapt')}</h3><div class="acts"><button data-act="prompt">${L('複製 AI 繪圖提示詞', 'Copy AI prompt')}</button><button data-act="credit">${L('圖片出處', 'Attribution')}</button><button data-act="apa">APA</button><button data-act="bib">BibTeX</button></div>
<p class="mut" style="margin-top:14px">${L('授權 CC BY 4.0，來源', 'CC BY 4.0, via')} ${via}${L('。', '.')}</p></div>`;
  if (!was) $('#lb').showModal(); else $('#lb').querySelector('[data-close]').focus();
  $('#lb').scrollTop = 0; if (push) history.replaceState(null, '', '#fig-' + id);
}
const go = d => { const k = list.indexOf(cur) + d; if (cur && list[k]) open(list[k].id); };
$('#lb').addEventListener('close', () => { cur = null; if (/^#fig-/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search); });
$('#lb').addEventListener('keydown', e => { if (e.key === 'ArrowLeft') go(-1); if (e.key === 'ArrowRight') go(1); });

const head = (id, t) => `<div class="dh"><h2 id="${id}">${t}</h2><button class="x" data-close aria-label="${L('關閉', 'Close')}">×</button></div>`;
const isPublic = () => /^https?:$/.test(location.protocol) && !/localhost|127\.0\.0\.1|claude/.test(location.hostname);
const agentText = () => `${L('請讀', 'Read')} ${new URL('llms.txt', location.href.split('#')[0])}${L('，從這個社會科學圖庫幫我找 5 張適合參考的圖。我的圖要呈現的是：＿＿＿。每張列出 DOI、圖號、為什麼適合，以及可用的色碼。', ' and find five figures in this social science gallery that I can use as references. My figure needs to show: ___. For each, give the DOI, figure number, why it fits, and its colours.')}`;
function palettes() {
  $('#pal').innerHTML = head('pal-t', L('精選配色與 Agent', 'Palettes and agents')) + `<div class="pad"><p>${L('從圖庫挑出的配色，依用途整理。色碼量自圖檔，點色塊可複製單色。', 'Palettes picked from the gallery and sorted by use. Colours are measured from the image; click a swatch to copy it.')}</p></div>
<div class="pg" style="padding-top:0">${curated.filter(c => byFile.has(c.f)).map(c => { const f = { ...byFile.get(c.f), pal: c.pal || byFile.get(c.f).pal }; return `<article>${pic(f)}<div class="info"><h3>${L(c.zh, c.en)}</h3><p class="tags">${L(c.nzh, c.nen)}</p><p class="tags">${esc(f.J.n)} ${f.P.y}</p>${sw(f.pal)}<div class="acts">${Object.keys(code).map(k => `<button data-code="${k}" data-cur="${esc(c.f)}">${k}</button>`).join('')}</div></div></article>`; }).join('')}</div>
<div class="agent" style="margin-bottom:24px"><h3>${L('讓 AI Agent 幫你找圖', 'Let an AI agent search for you')}</h3><p>${isPublic() ? L('把這段提示詞貼給能上網的 AI，它會讀取圖庫的 JSON 索引。', 'Paste this prompt into any AI that can browse. It will read the gallery’s JSON index.') : L('Agent 需要公開網址才讀得到索引。把這個資料夾部署到 GitHub Pages 之類的公開網站後，這段提示詞就能用。', 'Agents need a public address to read the index. Publish this folder on a host such as GitHub Pages and this prompt will work.')}</p><div class="acts"><button class="solid" data-act="agent">${L('複製 Agent 提示詞', 'Copy agent prompt')}</button><a href="llms.txt">llms.txt</a><a href="api/manifest.json">manifest.json</a></div></div>`;
  if (!$('#pal').open) $('#pal').showModal();
}
async function savedBoard() {
  const l = [...saved].map(id => byId.get(id));
  $('#sav').innerHTML = head('sav-t', L(`收藏（${l.length}）`, `Saved (${l.length})`)) + (l.length ? `<div class="pad"><p>${L('收藏只存在這個瀏覽器。要換裝置或給別人看，請複製分享連結。', 'Saved figures stay in this browser. Copy the link to open them elsewhere or share them.')}</p><div class="acts"><button class="solid" data-act="share">${L('複製分享連結', 'Copy share link')}</button><button data-act="pack">${L('複製 AI 參考包', 'Copy AI reference pack')}</button><button data-act="bibs">${L('全部 BibTeX', 'All BibTeX')}</button><button data-act="only">${L('在圖牆只看收藏', 'Show only saved')}</button><button data-act="clear">${L('清空', 'Clear')}</button></div></div><div class="pg">${l.map(f => card(f)).join('')}</div>`
    : `<div class="pad" style="padding-bottom:28px"><p>${L('還沒有收藏。在圖卡上按 ☆，就會出現在這裡。', 'Nothing saved yet. Press ☆ on a figure and it will appear here.')}</p></div>`);
  if (!$('#sav').open) $('#sav').showModal();
}
const ACT = {
  prompt: () => copy(prompt(cur), L('已複製提示詞', 'Prompt copied')), credit: () => copy(credit(cur)), apa: () => copy(apa(cur.P)), bib: () => copy(bib(cur.P)), agent: () => copy(agentText()),
  share: () => copy(location.href.split('#')[0] + '#set-' + [...saved].join('-'), L('已複製連結', 'Link copied')),
  pack: async () => { await need([...saved].map(id => byId.get(id))); copy([...saved].map((id, i) => { const f = byId.get(id); return `${i + 1}. ${N(TX.types[f.ty])} | ${cite(f)}\n   ${f.P.t}\n   ${L('配色', 'Palette')}: ${f.pal.join(', ')}\n   ${L('原圖', 'Image')}: ${f.u}\n   ${L('圖說', 'Caption')}: ${f.cap.slice(0, 240)}`; }).join('\n\n')); },
  bibs: async () => { await need([...saved].map(id => byId.get(id))); copy([...new Set([...saved].map(id => byId.get(id).P))].map(bib).join('\n\n')); },
  only: () => { $('#sav').close(); Object.assign(S, fresh, { saved: true }); $('#q').value = ''; draw(); scrollTo(0, 0); },
  clear: e => { if (e.dataset.sure) { saved.clear(); keep(); savedBoard(); } else { e.dataset.sure = 1; e.textContent = L('再按一次確定清空', 'Press again to clear'); } },
};
const keep = () => { store.set('saved', [...saved]); $('#saved-n').textContent = saved.size; document.querySelectorAll('[data-star]').forEach(b => { const on = saved.has(b.dataset.star); b.ariaPressed = on; b.textContent = on ? '★' : '☆'; }); };

document.addEventListener('click', e => {
  const b = e.target.closest('button,.stage img'); if (!b) { if (e.target.tagName === 'DIALOG') e.target.close(); return; }
  const d = b.dataset;
  if (b.tagName === 'IMG') return b.parentNode.classList.toggle('z');
  if (d.k) { const v = d.k === 'y' ? +d.v : d.v === 'true' ? true : d.v, off = S[d.k] === v; S[d.k] = off ? fresh[d.k] : v; if (d.k === 'sec') S.ty = null; if (d.k === 'ty') S.sec = null; draw(); }
  else if (d.off) d.off === 'all' ? reset() : (d.off === 'board' ? board = null : S[d.off] = fresh[d.off], d.off === 'q' && ($('#q').value = ''), draw());
  else if (d.hex) copy(d.hex, L('已複製 ', 'Copied ') + d.hex);
  else if (d.star) { saved.has(d.star) ? saved.delete(d.star) : saved.add(d.star); keep(); }
  else if (d.open) { ['#pal', '#sav'].forEach(x => $(x).open && $(x).close()); open(d.open); }
  else if (d.go) go(+d.go);
  else if ('close' in d) b.closest('dialog').close();
  else if (d.code) { const c = d.cur && curated.find(x => x.f === d.cur), f = c ? { ...byFile.get(c.f), pal: c.pal || byFile.get(c.f).pal } : cur; copy(code[d.code](f), L(`已複製 ${d.code} 色碼`, `${d.code} palette copied`)); }
  else if (d.act) ACT[d.act](b);
  else if (d.view) { S.view = d.view; store.set('view', S.view); statics(); wall(); }
});
let qt; $('#q').addEventListener('input', e => { clearTimeout(qt); qt = setTimeout(() => { S.q = e.target.value.trim(); draw(); }, 180); });
$('#journal').onchange = e => { S.j = e.target.value; draw(); };
$('#sort').onchange = e => { S.sort = e.target.value; draw(); };
$('#shuffle').onclick = () => { seed = Math.random() * 1e9 | 0; S.sort = 'mix'; $('#sort').value = 'mix'; list = order(match()); wall(); };
const fold = o => { $('#filters').hidden = !o; $('#more').ariaExpanded = o; };
$('#more').onclick = () => { const o = $('#filters').hidden; fold(o); if (o && $('#filters').getBoundingClientRect().top < 0) $('#filters').scrollIntoView(); };
$('#reset2').onclick = reset; $('#open-pal').onclick = palettes; $('#open-saved').onclick = savedBoard;
$('#lang').onclick = () => { en = !en; store.set('lang', en ? 'en' : 'zh'); statics(); draw(); };
$('#theme').onclick = () => { const r = document.documentElement, dark = r.dataset.theme ? r.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme:dark)').matches; r.dataset.theme = dark ? 'light' : 'dark'; try { localStorage.setItem('ssfg-theme', r.dataset.theme) } catch {} };
document.addEventListener('keydown', e => { if (e.key === '/' && !/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) && !document.querySelector('dialog[open]')) { e.preventDefault(); $('#q').focus(); } });
let lw = innerWidth, rt; addEventListener('resize', () => { if (innerWidth !== lw) { lw = innerWidth; clearTimeout(rt); rt = setTimeout(wall, 150); } });
addEventListener('claude:export', e => e.detail.setRows('#wall', figs.map(f => ({ 圖型: TX.types[f.ty][0], 論文: f.P.t, 期刊: f.J.n, 年份: f.P.y, 圖號: 'Fig. ' + f.n, 圖說: f.cap, 配色: f.pal.join(' '), DOI: 'https://doi.org/' + f.P.doi, 原圖: f.u, 複製資料: f.P.r || '', 收藏: saved.has(f.id) ? '是' : '' }))));
function route() {
  const h = location.hash.slice(1);
  if (h.startsWith('set-')) { const ids = h.slice(4).split('-').filter(i => byId.has(i)); if (ids.length) { board = new Set(ids); Object.assign(S, fresh); draw(); } }
  else if (h.startsWith('fig-') && byId.has(h.slice(4))) open(h.slice(4), false);
}
fold(innerWidth > 900); statics(); draw(); seen.observe($('#sentinel')); route(); addEventListener('hashchange', route); setTimeout(loadAll, 1200);
}
