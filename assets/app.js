{
const { journals, curated, updated, chunk } = window.DATA, TX = window.TX, PNG = 'https://pmc-oa-opendata.s3.amazonaws.com/';
const papers = window.DATA.papers.map(([t, j, d, y, m, a, na, doi, pmc, c, r, me], i) => ({ i, t, j, d, y, m, a: a.split('|'), na, doi, pmc: pmc && 'PMC' + pmc, c, r, me: me ? me.split(',') : [] }));
const TY = Object.keys(TX.types), CONCEPT = ['framework', 'design', 'formal'], FAM = Object.keys(TX.fam);
const figs = window.DATA.figs.map(([id, file, p, n, ty, w, h, pal, fam, bits]) => ({ id, f: file, p, n, ty: TY[ty], s: ty < 3 ? 'concept' : 'results', w, h, pal: pal.match(/.{6}/g).map(x => '#' + x), fam: FAM[fam], cb: !!(bits & 1), gr: !!(bits & 2), seen: !!(bits & 4), cap: '', u: '' }));
// 畫法、版面特徵、主題、地區與字級（assets/x/meta.js，由 scripts/enrich.py 產生）
const XM = window.XM, u8 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), AT = 'hgbentvdpfskmcN', nums = s => s ? s.split(',').map(Number) : [];
{ const ft = XM.ft.split(';'), at = new Uint16Array(u8(XM.at).buffer), pt = u8(XM.pt), bits = u8(XM.bits), tp = XM.tp.split(';'), rg = XM.rg.split(';');
  papers.forEach((p, i) => { p.tp = nums(tp[i]).map(k => XM.topic[k]); p.rg = nums(rg[i]).map(k => XM.region[k]); });
  figs.forEach((f, i) => { f.tc = nums(ft[i]).map(k => XM.tech[k]); f.at = at[i]; f.pt = pt[i] / 10; f.den = bits[i] & 3; f.bg = bits[i] >> 2; }); }
const has = (f, k) => k === '1' ? !(f.at >> 12 & 1) : !!(f.at >> AT.indexOf(k) & 1);
const look = { big: f => f.pt >= 6, light: f => f.den === 0, dense: f => f.den === 2, wide: f => f.w / f.h >= 1.9, square: f => f.w / f.h >= .85 && f.w / f.h <= 1.25, tall: f => f.w / f.h < .85, plain: f => f.bg === 0, grey: f => f.bg === 1 };
const $ = s => document.querySelector(s), store = { get(k, d) { try { return JSON.parse(localStorage.getItem('ssfg-' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('ssfg-' + k, JSON.stringify(v)) } catch {} } };
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
let en = store.get('lang', 'zh') === 'en';
const L = (zh, e) => en ? e : zh, N = o => o[en ? 1 : 0];
const byId = new Map(figs.map(f => [f.id, f])), byFile = new Map(figs.map(f => [f.f, f]));
const ofPaper = papers.map(() => []);
const index = f => f.text = [f.P.t, f.cap, f.P.a.join(' '), f.J.n, f.P.doi, f.P.y, ...TX.types[f.ty].slice(0, 2), ...TX.disc[f.P.d], ...f.P.me.flatMap(m => TX.me[m]), ...f.tc.flatMap(k => TX.tech[k]), ...f.P.tp.map(k => TX.topic[k][0]), ...f.P.rg.map(k => TX.region[k][0])].join(' ').toLowerCase();
figs.forEach((f, i) => { f.P = papers[f.p]; f.i = i; f.J = journals[f.P.j]; ofPaper[f.p].push(f); index(f); });
// 圖說、完整作者與原圖網址分批放在 assets/detail/，開圖時先載該批，首屏之後再於背景補齊供全文搜尋
const got = {}, detail = n => got[n] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = `assets/detail/${String(n).padStart(2, '0')}.js`; s.onload = () => { const d = window.DETAIL[n]; delete window.DETAIL[n];
  d.a.forEach((a, k) => { const p = papers[n * chunk + k]; p.a = a; ofPaper[p.i].forEach((f, q) => { [f.cap, f.u] = d.f[k][q]; f.u = f.u.replace(/^~/, PNG); index(f); }); }); s.remove(); ok(); }; s.onerror = () => { delete got[n]; s.remove(); no(); }; document.head.append(s); });
const need = l => Promise.all([...new Set(l.map(f => f.p / chunk | 0))].map(detail));
let full = false; const loadAll = async () => { for (let n = 0; n * chunk < papers.length; n++) { try { await detail(n); } catch {} await new Promise(r => setTimeout(r, 30)); } full = true; hit = null; if (S.q) now ? stale = true : draw(); };

let saved = new Set(store.get('saved', []).filter(id => byId.has(id))), board = null;
const fresh = { sec: null, ty: null, tc: null, at: '', q: '', j: '', d: null, me: null, tp: '', rg: '', tier: null, y: null, lk: null, fam: null, r: false, cb: false, gr: false, saved: false };
const S = { ...fresh, sort: 'mix', view: store.get('view', 'masonry') };
const TEST = { tc: (f, v) => f.tc.includes(v), at: (f, v) => [...v].every(k => has(f, k)), tp: (f, v) => f.P.tp.includes(v), rg: (f, v) => f.P.rg.includes(v), lk: (f, v) => look[v](f), sec: (f, v) => f.s === v, ty: (f, v) => f.ty === v, j: (f, v) => f.P.j === v, d: (f, v) => f.P.d === v, me: (f, v) => f.P.me.includes(v), tier: (f, v) => f.J.tier === v, y: (f, v) => f.P.y === v, fam: (f, v) => f.fam === v,
  r: f => !!f.P.r, cb: f => f.cb, gr: f => f.gr, saved: f => saved.has(f.id), q: (f, v) => { if (hit?.q !== v) { const t = window.QUERY(v); hit = { q: v, t, s: new Set(figs.filter(x => t.test(x.text))) }; } return hit.s.has(f) || !!near?.has(f); } };
let hit = null, near = null, taste = null; const match = skip => { const on = Object.keys(TEST).filter(k => S[k] && !skip?.includes(k)); return figs.filter(f => (!board || board.has(f.id)) && on.every(k => TEST[k](f, S[k]))); };

// 預設排序：旗艦優先，並讓不同期刊與圖型交錯，避免同一篇連續出現
let seed = 7; const rnd = n => { let x = Math.imul(n + 1, 2654435761) ^ Math.imul(seed, 1597334677); x ^= x >>> 15; x = Math.imul(x, 2246822519); return ((x ^ x >>> 13) >>> 0) / 4294967296; };
const rank = {}; figs.forEach(f => { const k = f.p; f.nth = rank[k] = (rank[k] ?? -1) + 1; });
const SORT = { mix: ['交錯瀏覽', 'Mixed', f => f.nth * 1.1 + (f.J.tier === 'flagship' ? 0 : .3) + (f.fam === 'gray' ? .5 : 0) + rnd(f.i)], y: ['最新發表', 'Newest', f => -(f.P.y * 12 + (f.P.m || 0))], c: ['引用最多', 'Most cited', f => -f.P.c], j: ['依期刊', 'By journal', f => f.J.n], taste: ['合我口味', 'My taste', f => -(taste?.[f.i] ?? 0)] };
const order = l => { const g = near && S.q ? f => hit.s.has(f) ? SORT.mix[2](f) - 9 : -near.get(f) : board?.rank ? f => board.rank.get(f.id) : SORT[S.sort][2]; return l.map(f => [g(f), f]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1].i - b[1].i).map(x => x[1]); };

let list = [], shown = 0, cols = [], hs = [];
const tag = f => `${N(TX.types[f.ty])}${L('，', ', ')}${N(TX.disc[f.P.d])}`;
const date = p => p.y + (p.m ? '-' + String(p.m).padStart(2, '0') : '');
const who = p => p.na > 2 ? p.a[0] + ' et al.' : p.a.join(' & ');
const sw = (pal, big) => `<div class="sw${big ? ' big' : ''}">${pal.map(c => `<button data-hex="${c}" style="background:${c};color:${parseInt(c.slice(1, 3), 16) * .3 + parseInt(c.slice(3, 5), 16) * .59 + parseInt(c.slice(5), 16) * .11 > 140 ? '#000' : '#fff'}" aria-label="${L('複製', 'Copy')} ${c}" title="${c}">${big ? c : ''}</button>`).join('')}</div>`;
const star = f => `<button class="star" data-star="${f.id}" aria-pressed="${saved.has(f.id)}" aria-label="${L('收藏', 'Save')}">${saved.has(f.id) ? '★' : '☆'}</button>`;
// 一般網站直接讀 img/；打包版（assets/packs.js）改由 data-f 載入
const src = f => window.PACKS ? `data-f="${esc(f.f)}"` : `src="img/${esc(f.f)}.webp"`;
const pic = f => `<button class="pic" data-open="${f.id}" aria-label="${L('開啟', 'Open')} ${esc(f.P.t)} Fig. ${esc(f.n)}"><img ${src(f)} width="${f.w}" height="${f.h}" loading="lazy" decoding="async" alt="${esc(N(TX.types[f.ty]) + L('：', ': ') + f.P.t)}"></button>`;
const card = f => `<article>${pic(f)}<div class="quick"><button data-like="${f.id}">${L('找相似', 'Similar')}</button><button data-cmp="${f.id}">${L('比較', 'Compare')}</button></div><div class="info"><p class="src"><b>${esc(f.J.n)}</b><span>${date(f.P)}</span>${star(f)}</p>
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
const chip = (k, v, label, n, dot, on = S[k] === v) => `<button class="chip" data-k="${k}" data-v="${v}" aria-pressed="${on}" ${n || on ? '' : 'disabled'}>${dot ? `<i style="background:${dot}"></i>` : ''}${label}<small>${(n || 0).toLocaleString()}</small></button>`;
const line = (label, html, wide) => `<div class="row${wide ? ' w' : ''}"><span>${label}</span><div>${html}</div></div>`;
const row = (label, k, o, key, dots, wide) => { const n = tally(match([k]), key); return line(label, Object.entries(o).map(([v, x]) => chip(k, v, N(x), n[v], dots && x[2])).join(''), wide); };
const pick = (k, label, o, key) => { const n = tally(match([k]), key); return `<select data-pick="${k}" aria-label="${label}"><option value="">${label}</option>${Object.entries(o).filter(([v]) => n[v] || S[k] === v).sort((a, b) => (n[b[0]] || 0) - (n[a[0]] || 0)).map(([v, x]) => `<option value="${v}" ${S[k] === v ? 'selected' : ''}>${N(x)} (${n[v] || 0})</option>`).join('')}</select>`; };
let more = store.get('more', false);
function filters(all) {
  const tn = tally(match(['tc']), f => f.tc), tk = Object.keys(tn).sort((a, b) => tn[b] - tn[a]).slice(0, S.ty ? 12 : 8), yn = tally(match(['y']), f => f.P.y); if (S.tc && !tk.includes(S.tc)) tk.unshift(S.tc);
  const deep = `<div class="row w"><span></span><div><button class="chip" id="deep" aria-expanded="${more}">${more ? L('收起其他條件', 'Fewer filters') : L('版面、方法、主題、地區、年份、配色…', 'Layout, method, topic, region, year, colour…')}</button></div></div>`;
  $('#filters').innerHTML = line(L('畫法', 'Technique'), tk.map(k => chip('tc', k, N(TX.tech[k]), tn[k])).join('') + `<a class="all" href="#do-guide${S.ty ? '/' + S.ty : ''}">${L('看全部畫法', 'All techniques')}</a>`, true)
    + row(L('學科', 'Discipline'), 'd', TX.disc, f => f.P.d, false, true)
    + (more ? line(L('版面', 'Layout'), Object.entries(TX.at).map(([k, x]) => chip('at', k, N(x), all.reduce((n, f) => n + has(f, k), 0), null, S.at.includes(k))).join(''), true) + row(L('研究方法', 'Method'), 'me', TX.me, f => f.P.me, false, true)
      + line(L('論文主題', 'Topic'), pick('tp', L('所有主題', 'Any topic'), TX.topic, f => f.P.tp) + pick('rg', L('所有地區', 'Any region'), TX.region, f => f.P.rg)) + row(L('期刊類別', 'Journal'), 'tier', TX.tier, f => f.J.tier)
      + line(L('外觀', 'Look'), Object.entries(TX.look).map(([k, x]) => chip('lk', k, N(x), match(['lk']).reduce((n, f) => n + look[k](f), 0))).join('')) + row(L('主色', 'Main colour'), 'fam', TX.fam, f => f.fam, true)
      + line(L('年份', 'Year'), [...new Set(papers.map(p => p.y))].sort((a, b) => b - a).map(y => chip('y', y, y, yn[y])).join('')) + line(L('可用性', 'Usability'), ['r', 'cb', 'gr'].map(k => chip(k, true, N(TX.flag[k]), all.filter(f => TEST[k](f)).length)).join('')) : '') + deep;
}
const NAME = { sec: v => v === 'concept' ? L('概念與研究設計', 'Concepts and design') : L('實證結果', 'Empirical results'), ty: v => N(TX.types[v]), tc: v => N(TX.tech[v]), at: v => [...v].map(k => N(TX.at[k])).join(L('、', ', ')), j: v => journals[v].n, d: v => N(TX.disc[v]), me: v => N(TX.me[v]), tp: v => N(TX.topic[v]), rg: v => N(TX.region[v]), lk: v => N(TX.look[v]), tier: v => N(TX.tier[v]), y: v => v, fam: v => N(TX.fam[v]), q: v => `「${v}」`, r: () => N(TX.flag.r), cb: () => N(TX.flag.cb), gr: () => N(TX.flag.gr), saved: () => N(TX.flag.saved) };
// 篩選條件寫進網址，複製網址就能把同一批圖傳給別人
const state = () => { const p = new URLSearchParams(); for (const k in fresh) if (S[k] !== fresh[k] && k !== 'saved') p.set(k, S[k]); if (S.sort !== 'mix' && S.sort !== 'taste') p.set('sort', S.sort); return p.toString(); };
const here = () => location.pathname + location.search + (now ? '#do-' + now + (arg ? '/' + arg : '') : board?.ids ? '#set-' + board.ids : state() ? '#' + state() : '');
function draw() {
  const focus = document.activeElement?.dataset?.k && [document.activeElement.dataset.k, document.activeElement.dataset.v];
  const all = match(); list = order(all);
  const tn = tally(match(['ty', 'sec']), f => f.ty), sn = tally(match(['ty', 'sec']), f => f.s), concept = CONCEPT, sx = $('#types').scrollLeft;
  const group = (s, label, keys) => `<div class="tg"><button data-k="sec" data-v="${s}" aria-pressed="${S.sec === s && !S.ty}">${label}<b>${(sn[s] || 0).toLocaleString()}</b></button><div class="tiles">${keys.map(t => `<button data-k="ty" data-v="${t}" aria-pressed="${S.ty === t}"><svg viewBox="0 0 54 40" aria-hidden="true">${TX.types[t][2]}</svg>${N(TX.types[t])}<b>${(tn[t] || 0).toLocaleString()}</b></button>`).join('')}</div></div>`;
  $('#types').innerHTML = group('concept', L('概念與研究設計', 'Concepts and design'), concept) + group('results', L('實證結果', 'Empirical results'), Object.keys(TX.types).filter(t => !concept.includes(t))); $('#types').scrollLeft = sx;
  if (!$('#filters').hidden) filters(all);
  const jn = tally(match(['j']), f => f.P.j);
  $('#journal').innerHTML = `<option value="">${L('全部期刊', 'All journals')}</option>` + Object.entries(TX.disc).map(([d, x]) => [d, N(x)]).concat([['general', N(TX.tier.general)]]).map(([d, label]) => { const l = Object.entries(journals).filter(([k, j]) => j.d === d && (jn[k] || S.j === k)).sort((a, b) => a[1].n.localeCompare(b[1].n)); return l.length ? `<optgroup label="${label}">${l.map(([k, j]) => `<option value="${k}" ${S.j === k ? 'selected' : ''}>${esc(j.n)} (${jn[k] || 0})</option>`).join('')}</optgroup>` : ''; }).join('');
  const on = Object.keys(NAME).filter(k => S[k]);
  $('#active').innerHTML = (board ? `<button data-off="board">${esc(board.label || L('分享的圖板', 'Shared board'))} ×</button>` : '') + on.map(k => `<button data-off="${k}">${esc(NAME[k](S[k]))} ×</button>`).join('') + (on.length + !!board > 1 ? `<button data-off="all">${L('全部清除', 'Clear all')}</button>` : '') + (on.length ? `<button class="ln" data-act="link">${L('複製這組條件的連結', 'Copy link to this view')}</button>` : '');
  const np = new Set(list.map(f => f.p)).size;
  $('#count').textContent = L(`${list.length.toLocaleString()} 張圖，出自 ${np.toLocaleString()} 篇論文${S.q && !full ? '（圖說載入中，結果會再增加）' : ''}`, `${list.length.toLocaleString()} figures from ${np.toLocaleString()} papers${S.q && !full ? ' (captions still loading; more may appear)' : ''}`);
  $('#hint').innerHTML = S.q && hit ? (hit.t.note.length ? `<span>${L('也查了英文：', 'Also searched: ')}${hit.t.note.map(esc).join(L('、', ', '))}</span>` : '') + (hit.t.skip.length ? `<span>${L(`「${esc(hit.t.skip.join('、'))}」查不到對應的英文，已略過`, `Ignored: ${esc(hit.t.skip.join(', '))}`)}</span>` : '') + (near ? `<span>${L(`已加入 ${near.size} 張意思相近的圖，排在後面`, `${near.size} related figures added at the end`)}</span>` : `<button data-act="near">${L('加上意思相近的圖', 'Add related figures')}</button>`) : '';
  $('#more').textContent = L('篩選', 'Filters') + (on.length ? ` (${on.length})` : '');
  $('#empty').hidden = !!list.length; wall(); if (!now && !document.querySelector('dialog[open]')) history.replaceState(null, '', here());
  if (focus) document.querySelector(`[data-k="${focus[0]}"][data-v="${focus[1]}"]`)?.focus({ preventScroll: true });
}
const reset = () => { Object.assign(S, fresh); board = near = null; $('#q').value = ''; draw(); };
// 只看指定的一批圖；rank 為真時依給定順序排列
const show = (ids, label, rank) => { Object.assign(S, fresh); near = null; $('#q').value = ''; board = new Set(ids); board.label = label; if (rank) board.rank = new Map(ids.map((id, i) => [id, i])); leave(1); draw(); results(); };
const set = o => { Object.assign(S, fresh, o); board = near = null; $('#q').value = S.q; leave(1); draw(); results(); };

function statics() {
  document.documentElement.lang = en ? 'en' : 'zh-Hant-TW';
  document.querySelectorAll('[data-en]').forEach(e => { e.dataset.zh ??= e.textContent; e.textContent = en ? e.dataset.en : e.dataset.zh; });
  document.querySelectorAll('[data-en-ph]').forEach(e => { e.dataset.zhPh ??= e.placeholder; e.placeholder = en ? e.dataset.enPh : e.dataset.zhPh; });
  document.querySelectorAll('[data-en-al]').forEach(e => { e.dataset.zhAl ??= e.ariaLabel; e.ariaLabel = en ? e.dataset.enAl : e.dataset.zhAl; });
  $('#lang').textContent = en ? '中文' : 'English'; $('#lang').lang = en ? 'zh-Hant' : 'en';
  $('#lede').textContent = L(`畫圖之前，先看 APSR、BJPS、Nature Human Behaviour 等 ${Object.keys(journals).length} 種期刊怎麼畫。${papers.length.toLocaleString()} 篇開放取用論文、${figs.length.toLocaleString()} 張圖。`, `See how ${Object.keys(journals).length} journals, from the APSR and BJPS to Nature Human Behaviour, draw their figures. ${figs.length.toLocaleString()} figures from ${papers.length.toLocaleString()} open-access papers.`);
  $('#sort').innerHTML = Object.entries(SORT).filter(([k]) => k !== 'taste' || taste).map(([k, v]) => `<option value="${k}" ${S.sort === k ? 'selected' : ''}>${N(v)}</option>`).join('');
  $('#view').innerHTML = [['masonry', '瀑布', 'Masonry'], ['grid', '等高', 'Even'], ['compact', '圖牆', 'Wall']].map(v => `<button data-view="${v[0]}" aria-pressed="${S.view === v[0]}">${L(v[1], v[2])}</button>`).join('');
  $('#how').textContent = window.DATA.how[en ? 1 : 0] + L('畫法標籤依圖說規則與影像分類器判定，隨機抽查 64 張約 94% 正確；版面特徵由影像分類器判定，抽查 156 張約 92% 正確；主題與地區依關鍵字判定。', ' Technique labels come from caption rules and an image classifier (about 94% right in a check of 64), layout features from an image classifier (about 92% right in a check of 156), topics and regions from keywords.');
  $('#upd').textContent = L('資料更新：', 'Updated ') + updated; $('#saved-n').textContent = saved.size; tray();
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

// 比較盤：最多 6 張，跨頁保留
let cmp = store.get('cmp', []).filter(id => byId.has(id));
function tray() {
  $('#tray').hidden = !cmp.length || now === 'compare'; if (!cmp.length) return;
  $('#tray').innerHTML = cmp.map(id => `<button data-cmp="${id}" title="${L('移出比較', 'Remove')}" aria-label="${L('移出比較', 'Remove')} ${esc(byId.get(id).P.t)}"><img ${src(byId.get(id))} alt=""></button>`).join('') + `<button class="solid" data-room="compare">${L(`並排比較 ${cmp.length} 張`, `Compare ${cmp.length}`)}</button>`;
}
const addCmp = id => { const i = cmp.indexOf(id); if (i >= 0) cmp.splice(i, 1); else if (cmp.length >= 6) return toast(L('最多比較 6 張，先移出一張', 'Six at most; remove one first')); else { cmp.push(id); toast(L('已加入比較', 'Added to compare')); } store.set('cmp', cmp); tray(); };

// 工具（房間）：網址 #do-名稱/參數，程式在 assets/lab/，用到才載入
const ROOM = { tools: ['tools'], choose: ['kit', 'tech', 'plots', 'choose'], brief: ['kit', 'brief'], studio: ['kit', 'tech', 'parse', 'plots', 'codegen', 'studio'], check: ['kit', 'lens', 'check'], sea: ['kit', 'sea'], guide: ['kit', 'tech', 'parse', 'plots', 'codegen', 'guide'], compare: ['kit', 'compare'], board: ['kit', 'board'], journal: ['kit', 'journal'], taste: ['kit', 'taste'], colour: ['kit', 'plots', 'colour'], caption: ['kit', 'tech', 'caption'] };
const V = document.currentScript?.src.split('?')[1] || '', js = {}, use = (...l) => l.reduce((p, f) => p.then(() => js[f] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = `assets/lab/${f}.js?${V}`; s.onload = ok; s.onerror = () => { delete js[f]; s.remove(); no(new Error(f)); }; document.head.append(s); })), Promise.resolve());
let now = null, arg = '', wallY = 0;
async function enter(name, a = '') {
  if (!ROOM[name]) return leave(); const first = !now; if (first) wallY = scrollY; now = name; arg = a; document.body.dataset.room = name; const el = $('#room'); el.hidden = false; tray();
  if (!G.rooms[name]) el.innerHTML = `<p class="wait">${L('載入中…', 'Loading…')}</p>`;
  try { await use(...ROOM[name]); } catch { el.innerHTML = `<p class="wait">${L('載入失敗，請重新整理再試一次。', 'Could not load. Please refresh and try again.')}</p>`; return; }
  if (now !== name) return; const r = G.rooms[name]; r.off?.(); el.className = 'wrap r-' + name; const q = decodeURIComponent(a), of = x => N(typeof x === 'function' ? x(q) : x), up = r.up?.(q), lede = r.lede && (typeof r.lede === 'function' ? r.lede(q) && N(r.lede(q)) : N(r.lede));
  el.innerHTML = `<div class="rh"><a href="${up ? up[0] : '#'}" class="back">← ${up ? up[1] : L('回圖庫', 'Back to gallery')}</a><h2>${of(r.title)}</h2>${lede ? `<p>${lede}</p>` : ''}</div><div id="rb"></div>`;
  document.title = of(r.title) + L('｜社科論文圖庫', ' | Social Science Figure Gallery'); scrollTo(0, 0); try { await r.render($('#rb'), q); } catch (e) { if (now === name && arg === a) throw e; }   // 載入途中就離開的頁面不算錯
}
const results = () => scrollTo(0, $('header').offsetHeight);
const leave = stay => { if (!now) return; G.rooms[now]?.off?.(); now = null; arg = ''; delete document.body.dataset.room; $('#room').hidden = true; $('#room').innerHTML = ''; document.title = L('社科論文圖庫', 'Social Science Figure Gallery'); if (stale) { stale = false; statics(); draw(); } else tray(); if (!stay) scrollTo(0, wallY); };
const go = (name, a = '') => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); const h = '#do-' + name + (a ? '/' + encodeURIComponent(a) : ''); location.hash === h ? enter(name, a) : location.hash = h; };
let stale = false;

let cur = null, lens = 'none', kin = 'look';
// 換情境看圖：色盲與灰階用 SVG 濾鏡（index.html 的 #cvd），單欄大小依 CSS 公分換算
const LENS = { none: ['原樣', 'As is'], deutan: ['紅綠色盲', 'Red-green blind'], gray: ['黑白列印', 'Greyscale'], col: ['單欄大小', 'Column width'] };
const facts = f => { const pt = f.pt, same = figs.filter(x => x.ty === f.ty && x.pt), r = Math.round(same.filter(x => x.pt < pt).length / same.length * 100); return pt ? L(`縮到單欄（8.5 公分）時，圖中文字約 ${pt.toFixed(1)} pt，比 ${r}% 的同類圖大。${pt < 5 ? '這麼小的字印出來很難讀，要放雙欄或拆圖。' : pt < 6 ? '偏小，自己畫時建議至少 6 到 7 pt。' : '印出來讀得清楚。'}`, `At one column (8.5 cm) its text is about ${pt.toFixed(1)} pt, larger than ${r}% of figures of this type. ${pt < 5 ? 'That is hard to read in print; use two columns or split it.' : pt < 6 ? 'On the small side; aim for 6–7 pt in your own.' : 'Readable in print.'}`) : ''; };
async function open(id, push = true) {
  const f = cur = byId.get(id); if (!f.cap) try { await need([f]); } catch { toast(L('圖說載入失敗，請重新整理', 'Could not load the caption; please reload')); } if (cur !== f) return;
  const p = f.P, sib = ofPaper[f.p], k = list.indexOf(f), was = $('#lb').open, feats = Object.keys(TX.at).filter(x => x !== '1' && has(f, x));
  const via = p.pmc ? 'PMC' : 'Cambridge Core';
  $('#lb').innerHTML = `<div class="stage l-${lens}"><div class="lens" role="group" aria-label="${L('換個情境看', 'View as')}">${Object.entries(LENS).map(([x, n]) => `<button data-lens="${x}" aria-pressed="${lens === x}">${N(n)}</button>`).join('')}</div><img ${src(f)} alt="${esc(f.cap.slice(0, 200))}" width="${f.w}" height="${f.h}"></div><div class="meta">
<div class="ctl"><span>${k >= 0 ? `${k + 1} / ${list.length}` : ''}</span>${star(f)}<button data-go="-1" ${k > 0 ? '' : 'disabled'} aria-label="${L('上一張', 'Previous')}">←</button><button data-go="1" ${k >= 0 && k < list.length - 1 ? '' : 'disabled'} aria-label="${L('下一張', 'Next')}">→</button><button class="x" data-close aria-label="${L('關閉', 'Close')}">×</button></div>
<p class="mut">${esc(f.J.n)}${L('，', ', ')}${date(p)}</p><h2 id="lb-t">${esc(p.t)}</h2><p class="mut">${esc(p.a.join(', '))}${p.na > p.a.length ? ' et al.' : ''}</p>
<div class="acts"><a class="solid" href="https://doi.org/${esc(p.doi)}" target="_blank" rel="noopener">${L('讀論文', 'Read paper')}</a><a href="${esc(f.u)}" target="_blank" rel="noopener">${L('原圖', 'Original image')}</a>${p.r ? `<a href="${esc(p.r)}" target="_blank" rel="noopener">${L('複製資料', 'Replication data')}</a>` : ''}${p.pmc ? `<a href="https://pmc.ncbi.nlm.nih.gov/articles/${esc(p.pmc)}/" target="_blank" rel="noopener">PMC</a>` : ''}<button data-cmp="${f.id}">${L('加入比較', 'Compare')}</button></div>
<h3>Fig. ${esc(f.n)}</h3><p class="cap">${esc(f.cap)}</p>
<h3>${L('這張圖怎麼畫的', 'How it is drawn')}</h3><p class="mut">${tag(f)}${f.seen ? '' : L('（圖型為自動分類）', ' (chart type assigned automatically)')}${p.me.length ? L('，', ', ') + p.me.map(m => N(TX.me[m])).join(L('、', ', ')) : ''}</p>
<div class="how">${f.tc.map(t => `<a href="#do-guide/${t}">${N(TX.tech[t])}</a>`).join('')}${feats.map(x => `<button data-k="at" data-v="${x}" data-solo>${N(TX.at[x])}</button>`).join('')}</div><p class="mut" style="margin-top:8px">${facts(f)}</p>
<div class="acts">${/^(coef|margins|trend|compare|dist|scatter|share|matrix)$/.test(f.ty) ? `<button class="solid" data-room="studio" data-arg="as-${f.id}">${L('用我的資料畫一張類似的', 'Draw one like this with my data')}</button>` : f.tc.length ? `<button class="solid" data-room="guide" data-arg="${f.tc[0]}">${L('這種圖用什麼工具畫', 'Which tools draw this')}</button>` : ''}<button data-act="prompt">${L('複製 AI 繪圖提示詞', 'Copy AI prompt')}</button></div>
<h3>${L('接著看', 'Keep looking')}</h3><div class="seg kin" role="group">${[['look', '長得像', 'Looks alike'], ['topic', '同主題', 'Same topic'], ['pal', '同配色', 'Same colours'], ['paper', '同一篇', 'Same paper']].filter(x => x[0] !== 'paper' || sib.length > 1).map(x => `<button data-kin="${x[0]}" aria-pressed="${kin === x[0]}">${L(x[1], x[2])}</button>`).join('')}</div><div class="sibs" id="kin"></div>
<h3>${L('配色', 'Palette')}</h3>${sw(f.pal, true)}<p class="mut" style="margin-top:8px">${f.cb ? L('紅綠色盲下主色仍可分', 'Main colours stay distinct with red-green colour blindness') : L('紅綠色盲下有些主色相近，建議加線型或形狀', 'Some main colours look alike with red-green colour blindness; add line types or shapes')}${L('；', '; ')}${f.gr ? L('黑白列印也可分。', 'also distinct in greyscale.') : L('黑白列印不易區分。', 'hard to tell apart in greyscale.')}</p>
<div class="acts">${Object.keys(code).map(c => `<button data-code="${c}">${c}</button>`).join('')}<button data-room="colour" data-arg="${f.pal.map(c => c.slice(1)).join('-')}">${L('用這組顏色找圖', 'Find figures in these colours')}</button></div>
<h3>${L('畫這種圖要交代的事', 'What this kind of figure should tell readers')}</h3><ul>${TX.check[f.ty][en ? 1 : 0].map(x => `<li>${x}</li>`).join('')}</ul>
<h3>${L('引用與重製', 'Cite and adapt')}</h3><div class="acts"><button data-act="stamp">${L('下載附出處的圖', 'Download with credit line')}</button><button data-act="credit">${L('圖片出處', 'Attribution')}</button><button data-act="apa">APA</button><button data-act="bib">BibTeX</button></div>
<p class="mut" style="margin-top:14px">${L('授權 CC BY 4.0，來源', 'CC BY 4.0, via')} ${via}${L('。', '.')}</p></div>`;
  if (!was) $('#lb').showModal(); else $('#lb').querySelector('[data-close]').focus();
  $('#lb').scrollTop = 0; if (push) history.replaceState(null, '', '#fig-' + id); kins();
}
async function kins() {
  const f = cur, box = $('#kin'); if (!f || !box) return; if (kin === 'paper' && ofPaper[f.p].length < 2) kin = 'look';
  document.querySelectorAll('[data-kin]').forEach(b => b.ariaPressed = b.dataset.kin === kin); let l = ofPaper[f.p];
  if (kin !== 'paper') { try { await use('kit'); l = await G.kit.like(f, kin, 12); } catch { l = []; } } if (cur !== f || !box.isConnected) return;
  box.innerHTML = l.map(x => `<button data-open="${x.id}" aria-current="${x === f}" title="${esc(x.J.n)} ${x.P.y}" aria-label="${esc(x.P.t)} Fig. ${esc(x.n)}"><img ${src(x)} alt="" loading="lazy"></button>`).join('') + (kin !== 'paper' && l.length ? `<button class="allkin" data-act="kinall">${L('看更多', 'See more')}</button>` : '') || `<p class="mut">${L('找不到更多。', 'Nothing more found.')}</p>`;
}
const step = d => { const k = list.indexOf(cur) + d; if (cur && list[k]) open(list[k].id); };
$('#lb').addEventListener('close', () => { cur = null; if (/^#fig-/.test(location.hash)) history.replaceState(null, '', here()); });
$('#lb').addEventListener('keydown', e => { if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return; if (e.key === 'ArrowLeft') step(-1); if (e.key === 'ArrowRight') step(1); if (e.key === 's') { cur && flip(cur.id); } if (e.key === 'c') cur && addCmp(cur.id); });

const isPublic = () => /^https?:$/.test(location.protocol) && !/localhost|127\.0\.0\.1|claude/.test(location.hostname);
const ACT = {
  prompt: () => copy(prompt(cur), L('已複製提示詞', 'Prompt copied')), credit: () => copy(credit(cur)), apa: () => copy(apa(cur.P)), bib: () => copy(bib(cur.P)),
  link: () => copy(location.href.split('#')[0] + '#' + state(), L('已複製連結', 'Link copied')),
  stamp: async () => { const f = cur; await use('kit'); G.kit.stamp(f); },
  near: async b => { b.disabled = true; b.textContent = L('尋找中…', 'Searching…'); try { await use('kit'); near = await G.kit.related(S.q, hit.s, match(['q'])); } catch { near = null; toast(L('語意索引載入失敗', 'Could not load the index')); } draw(); },
  kinall: async () => { const f = cur, k = kin, l = await G.kit.like(f, k, 120); $('#lb').close(); show([f, ...l].map(x => x.id), L({ look: '長得像', topic: '同主題', pal: '同配色' }[k] + '：', { look: 'Looks like', topic: 'Same topic as', pal: 'Same colours as' }[k] + ' ') + `${f.J.n} ${f.P.y} Fig. ${f.n}`, true); },
};
const keep = () => { store.set('saved', [...saved]); $('#saved-n').textContent = saved.size; document.querySelectorAll('[data-star]').forEach(b => { const on = saved.has(b.dataset.star); b.ariaPressed = on; b.textContent = on ? '★' : '☆'; }); };
const flip = id => { saved.has(id) ? saved.delete(id) : saved.add(id); keep(); G.onsave?.(id); };

document.addEventListener('click', e => {
  const b = e.target.closest('button,.stage img'); if (!b) { if (e.target.tagName === 'DIALOG') e.target.close(); return; }
  const d = b.dataset;
  if (b.tagName === 'IMG') return b.parentNode.classList.toggle('z');
  if (d.k) { const v = d.k === 'y' ? +d.v : d.v === 'true' ? true : d.v; if ('solo' in d) { const ty = cur?.ty; $('#lb').close(); return set({ ty, at: v }); }
    if (d.k === 'at') { const o = v === '1' ? 'm' : v === 'm' ? '1' : ''; S.at = S.at.includes(v) ? S.at.replace(v, '') : S.at.replace(o, '') + v; } else S[d.k] = S[d.k] === v ? fresh[d.k] : v;
    if (d.k === 'sec') { S.ty = S.tc = null; } if (d.k === 'ty') { S.sec = S.tc = null; } near = null; draw(); }
  else if (d.off) d.off === 'all' ? reset() : (d.off === 'board' ? board = null : S[d.off] = fresh[d.off], d.off === 'q' && ($('#q').value = '', near = null), draw());
  else if (d.hex) copy(d.hex, L('已複製 ', 'Copied ') + d.hex);
  else if (d.star) flip(d.star);
  else if (d.cmp) addCmp(d.cmp);
  else if (d.like) { const f = byId.get(d.like); use('kit').then(() => G.kit.like(f, 'look', 120)).then(l => show([f, ...l].map(x => x.id), L('長得像：', 'Looks like ') + `${f.J.n} ${f.P.y} Fig. ${f.n}`, true)); }
  else if (d.open) open(d.open);
  else if (d.go) step(+d.go);
  else if (d.room) go(d.room, d.arg);
  else if (d.lens) { lens = d.lens; document.querySelectorAll('[data-lens]').forEach(x => x.ariaPressed = x.dataset.lens === lens); b.closest('.stage').className = 'stage l-' + lens; }
  else if (d.kin) { kin = d.kin; kins(); }
  else if ('close' in d) b.closest('dialog').close();
  else if (d.code) copy(code[d.code](d.pal ? { ...cur, ...G.pal(d.pal) } : cur), L(`已複製 ${d.code} 色碼`, `${d.code} palette copied`));
  else if (d.act) ACT[d.act](b);
  else if (d.view) { S.view = d.view; store.set('view', S.view); statics(); wall(); }
  else if (b.id === 'deep') { more = !more; store.set('more', more); filters(list); $('#deep').focus(); }
});
document.addEventListener('change', e => { const k = e.target.dataset?.pick; if (k) { S[k] = e.target.value; draw(); document.querySelector(`[data-pick="${k}"]`)?.focus({ preventScroll: true }); } });
let qt; $('#q').addEventListener('input', e => { clearTimeout(qt); qt = setTimeout(() => { S.q = e.target.value.trim(); near = null; draw(); }, 180); });
$('#journal').onchange = e => { S.j = e.target.value; draw(); };
$('#sort').onchange = e => { S.sort = e.target.value; draw(); };
$('#shuffle').onclick = () => { seed = Math.random() * 1e9 | 0; S.sort = 'mix'; $('#sort').value = 'mix'; if (board) board.rank = null; list = order(match()); wall(); };
const fold = o => { $('#filters').hidden = !o; $('#more').ariaExpanded = o; if (o) filters(match()); };
$('#more').onclick = () => { const o = $('#filters').hidden; fold(o); if (o && $('#filters').getBoundingClientRect().top < 0) $('#filters').scrollIntoView(); };
$('#reset2').onclick = reset;
$('#lang').onclick = () => { en = !en; store.set('lang', en ? 'en' : 'zh'); statics(); if (now) { stale = true; enter(now, arg); } else draw(); };
$('#theme').onclick = () => { const r = document.documentElement, dark = r.dataset.theme ? r.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme:dark)').matches; r.dataset.theme = dark ? 'light' : 'dark'; try { localStorage.setItem('ssfg-theme', r.dataset.theme) } catch {} G.rooms[now]?.theme?.(); };
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); return use('cmd').then(() => G.cmd()); }
  if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || e.target.isContentEditable || document.querySelector('dialog[open]') || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === '/' && !now) { e.preventDefault(); $('#q').focus(); }
  if (e.key === 'Escape' && now) location.hash = '';
});
let lw = innerWidth, rt; addEventListener('resize', () => { if (innerWidth !== lw && !now) { lw = innerWidth; clearTimeout(rt); rt = setTimeout(wall, 150); } });
addEventListener('claude:export', e => e.detail.setRows('#wall', figs.map(f => ({ 圖型: TX.types[f.ty][0], 論文: f.P.t, 期刊: f.J.n, 年份: f.P.y, 圖號: 'Fig. ' + f.n, 圖說: f.cap, 配色: f.pal.join(' '), DOI: 'https://doi.org/' + f.P.doi, 原圖: f.u, 複製資料: f.P.r || '', 收藏: saved.has(f.id) ? '是' : '' }))));

const G = window.G = { figs, papers, journals, ofPaper, byId, byFile, curated, TX, XM, AT, has, look, S, store, rooms: {}, chunk, esc, date, who, tag, cite, credit, apa, bib, names, prompt, code, rgb, sw, pic, card, src, star, copy, toast, need, match, order, tally, show, set, go, open, use, enter, flip, keep, addCmp, tray, isPublic, facts, L, N, V,
  get en() { return en; }, get saved() { return saved; }, get list() { return list; }, get cmp() { return cmp; }, set cmp(v) { cmp = v; store.set('cmp', cmp); tray(); }, get full() { return full; }, get taste() { return taste; }, set taste(v) { taste = v; if (!v && S.sort === 'taste') S.sort = 'mix'; stale = true; }, pal: s => ({ pal: s.split('-').map(x => '#' + x) }), setSaved(v) { saved = new Set(v); keep(); }, exit() { location.hash = ''; }, mark() { stale = true; } };

function route() {
  const h = location.hash.slice(1), m = h.match(/^do-([a-z]+)(?:\/(.*))?$/);
  if (m) { $('#lb').open && $('#lb').close(); return enter(m[1], m[2] || ''); }
  if (h.startsWith('fig-') && byId.has(h.slice(4))) return open(h.slice(4), false);
  if (h.startsWith('board-')) return go('board', h.slice(6));
  const was = now, filter = h.startsWith('set-') || h.includes('='); leave(filter);
  if (h.startsWith('set-')) { const ids = h.slice(4).split('-').filter(i => byId.has(i)); if (ids.length) { Object.assign(S, fresh); board = new Set(ids); board.ids = ids.join('-'); draw(); } }
  else if (h.includes('=')) { const p = new URLSearchParams(h); Object.assign(S, fresh); board = near = null; for (const [k, v] of p) if (k === 'sort' && SORT[v]) S.sort = v; else if (k in fresh) S[k] = k === 'y' ? +v : v === 'true' ? true : v; if (!TX.types[S.ty]) S.ty = null; $('#q').value = S.q; $('#sort').value = S.sort; draw(); }
  if (was && filter) results();
}
if (store.get('cm')) document.documentElement.style.setProperty('--cm', store.get('cm')); const h0 = location.hash; fold(innerWidth > 900); statics(); draw(); if (h0) history.replaceState(null, '', h0); seen.observe($('#sentinel')); route(); addEventListener('hashchange', route); setTimeout(loadAll, 1200);
}
