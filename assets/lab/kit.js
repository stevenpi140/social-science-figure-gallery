// 各工具共用：向量索引、相似與語意搜尋、檔案輸出、影像與壓縮檔小工具
{
const { figs, papers, byId, TX, L, N, esc } = G, ROOT = 'assets/x/', cache = {};
const bin = (f, T = Int8Array) => cache[f] ??= fetch(ROOT + f + '?' + G.V).then(r => { if (!r.ok) throw new Error(f); return r.arrayBuffer(); }).then(b => new T(b)).catch(e => { delete cache[f]; throw e; });
const json = f => cache[f] ??= fetch(ROOT + f + '?' + G.V).then(r => { if (!r.ok) throw new Error(f); return r.json(); }).catch(e => { delete cache[f]; throw e; });
const D = 64, dot = (A, i, q, n = D) => { let s = 0; const o = i * n; for (let k = 0; k < n; k++) s += A[o + k] * q[k]; return s; };
const unit = v => { let s = 0; for (const x of v) s += x * x; s = Math.sqrt(s) || 1; return Float32Array.from(v, x => x / s); };
const top = (l, n, g) => { const a = l.map(x => [g(x), x]); a.sort((p, q) => q[0] - p[0]); return a.slice(0, n).map(x => x[1]); };
// 同一篇論文只留一張，讓結果多樣
const spread = (l, n, max = 1) => { const c = {}, o = []; for (const f of l) { if ((c[f.p] = (c[f.p] || 0) + 1) > max) continue; o.push(f); if (o.length >= n) break; } return o; };

// 顏色
const lin = v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4, hex2 = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const lab = rgb => { const [r, g, b] = rgb.map(lin), f = t => t > .008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116, x = f((.4124 * r + .3576 * g + .1805 * b) / .9505), y = f(.2126 * r + .7152 * g + .0722 * b), z = f((.0193 * r + .1192 * g + .9505 * b) / 1.089); return [116 * y - 16, 500 * (x - y), 200 * (y - z)]; };
const CVD = { protan: [[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]], deutan: [[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.01182, .04294, .968881]] };
const gam = v => { v = Math.min(1, Math.max(0, v)); return v <= .0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - .055; };
const sim = (rgb, k) => { const l = rgb.map(lin); return CVD[k].map(r => gam(r[0] * l[0] + r[1] * l[1] + r[2] * l[2])); };
const unlab = ([L, a, b]) => { const y = (L + 16) / 116, f = t => t ** 3 > .008856 ? t ** 3 : (t - 16 / 116) / 7.787, X = f(a / 500 + y) * .9505, Y = f(y), Z = f(y - b / 200) * 1.089; return [3.2406 * X - 1.5372 * Y - .4986 * Z, -.9689 * X + 1.8758 * Y + .0415 * Z, .0557 * X - .204 * Y + 1.057 * Z].map(gam); };
const dE = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), toHex = c => '#' + c.map(v => Math.round(Math.min(1, Math.max(0, v)) * 255).toString(16).padStart(2, '0')).join('');
function audit(pal) {                                            // 任兩色在紅綠色盲與灰階下的最小差距
  const c = pal.map(hex2); let cb = 999, gr = 999, bad = null, badg = null;
  for (let i = 0; i < c.length; i++) for (let j = 0; j < i; j++) { for (const k in CVD) { const d = dE(lab(sim(c[i], k)), lab(sim(c[j], k))); if (d < cb) { cb = d; bad = [pal[j], pal[i]]; } } const g = Math.abs(lab(c[i])[0] - lab(c[j])[0]); if (g < gr) { gr = g; badg = [pal[j], pal[i]]; } }
  return { cb, gr, okCb: cb >= 15, okGr: gr >= 10, bad, badg };
}
let palLab; const labs = () => palLab ??= figs.map(f => f.pal.map(h => lab(hex2(h))));
// 兩組配色的距離：每個指定色到對方最近色的平均，多出來的顏色酌量扣分
const palDist = (q, i) => { const P = labs()[i]; let s = 0; for (const a of q) { let m = 1e9; for (const b of P) m = Math.min(m, dE(a, b)); s += Math.min(m, 60); } return s / q.length + Math.abs(P.length - q.length) * 1.5; };

const kit = G.kit = {
  bin, json, dot, unit, top, spread, lab, unlab, hex2, toHex, sim, dE, audit, palDist, labs,
  vec: () => bin('vec.bin'), topv: () => bin('top.bin'),
  async like(f, how = 'look', n = 12) {
    if (how === 'pal') { const q = labs()[f.i], col = f.fam !== 'gray'; return spread(top(figs.filter(x => x.p !== f.p && (x.fam !== 'gray') === col && x.pal.length > 1), n * 4, x => -palDist(q, x.i) - (x.ty === f.ty ? 0 : 3)), n); }
    if (how === 'topic') { const T = await kit.topv(), q = T.subarray(f.p * D, f.p * D + D), s = papers.map((p, i) => dot(T, i, q)), o = top(papers.filter(p => p.i !== f.p), n * 3, p => s[p.i]); return o.map(p => G.ofPaper[p.i].find(x => x.ty === f.ty) || G.ofPaper[p.i].find(x => x.s === 'results') || G.ofPaper[p.i][0]).slice(0, n); }
    const V = await kit.vec(), q = V.subarray(f.i * D, f.i * D + D); return spread(top(figs.filter(x => x.p !== f.p), n * 4, x => dot(V, x.i, q) + (x.ty === f.ty ? 2500 : 0)), n);
  },
  // 文字 → 主題向量（詞彙與權重由 scripts/semantic.py 訓練）；中文先經詞典換成英文
  async embed(text) {
    const [J, W] = await Promise.all([json('voc.json'), bin('voc.bin')]); J.ix ??= new Map(J.w.split('|').map((w, i) => [w, i])); J.sc ??= new Uint16Array(Uint8Array.from(atob(J.s), c => c.charCodeAt(0)).buffer);
    const q = QUERY(text), en = [text.replace(/[㐀-鿿]+/g, ' '), ...q.en].join(' . '), w = words(en), v = new Float32Array(D), used = []; const g = [...w, ...w.slice(1).map((x, i) => w[i] + ' ' + x)], c = {}; g.forEach(x => c[x] = (c[x] || 0) + 1);
    const add = (i, k) => { const s = J.sc[i] / 65535 * k; for (let d = 0; d < D; d++) v[d] += W[i * D + d] * s; };
    for (const x in c) { if (J.ix.has(x)) { add(J.ix.get(x), 1 + Math.log(c[x])); used.push(x); } else if (q.en.includes(x) && x.length > 3) { let n = 0; for (const [y, i] of J.ix) if (y.startsWith(x) && !y.includes(' ')) { add(i, .6); used.push(y); if (++n > 4) break; } } }
    return { v: unit(v), used, ok: used.length > 0 };
  },
  async near(text, n = 80) { const [{ v, used, ok }, T] = await Promise.all([kit.embed(text), kit.topv()]); if (!ok) return { papers: [], score: [], used }; const s = Float32Array.from(papers, (p, i) => dot(T, i, v) / 160); const o = top(papers, n, p => s[p.i]); return { papers: o, score: s, used }; },
  async related(q, exact, pool) { const { papers: P, score } = await kit.near(q, 160), ok = new Set(P.filter(p => score[p.i] > .55).map(p => p.i)); return new Map(pool.filter(f => ok.has(f.p) && !exact.has(f)).map(f => [f, score[f.p]])); },

  save(name, data, type) { const b = data instanceof Blob ? data : new Blob([data], { type: type || 'text/plain;charset=utf-8' }), a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4e3); },
  img: src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; }),
  file: f => `img/${f.f}.webp`,
  canvas(w, h, bg = '#fff') { const c = document.createElement('canvas'); c.width = Math.round(w); c.height = Math.round(h); const x = c.getContext('2d', { willReadFrequently: true }); if (bg) { x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height); } return [c, x]; },
  blob: (c, type = 'image/png', q) => new Promise(ok => c.toBlob(ok, type, q)),
  wrap(x, text, w) { const out = []; let l = ''; for (const t of text.match(/[㐀-鿿，。、（）：；]|[^\s㐀-鿿，。、（）：；]+\s*/g) || []) { if (x.measureText(l + t).width > w && l) { out.push(l.trimEnd()); l = ''; } l += t; } if (l) out.push(l.trimEnd()); return out; },
  async stamp(f) {                                                // 圖片下方加上出處，下載成 PNG
    await G.need([f]); const im = await kit.img(kit.file(f)), k = 1200 / im.width, W = 1200, H = Math.round(im.height * k), [, m] = kit.canvas(10, 10), font = '20px Archivo,"Noto Sans TC",sans-serif'; m.font = font; const lines = kit.wrap(m, G.credit(f), W - 48), [c, x] = kit.canvas(W, H + 34 + lines.length * 28); x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, W, H); x.fillStyle = '#333'; x.font = font; lines.forEach((l, i) => x.fillText(l, 24, H + 36 + i * 28)); kit.save(`${f.P.j}-${f.P.y}-fig${f.n}.png`, await kit.blob(c));
  },
  crc(b) { kit.tab ??= Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n; }); let c = ~0; for (const x of b) c = kit.tab[(c ^ x) & 255] ^ c >>> 8; return ~c >>> 0; },
  zip(files) {                                                   // 不壓縮的 ZIP；files: [[路徑, 字串或 Uint8Array]]
    const e = new TextEncoder(), parts = [], dir = []; let at = 0; const le = (...a) => { const o = []; for (const [v, n] of a) for (let i = 0; i < n; i++) o.push(v / 256 ** i & 255); return Uint8Array.from(o); };
    for (const [name, data] of files) { const n = e.encode(name), b = typeof data === 'string' ? e.encode(data) : data, c = kit.crc(b), h = [[20, 2], [2048, 2], [0, 2], [0, 2], [23265, 2], [c, 4], [b.length, 4], [b.length, 4], [n.length, 2], [0, 2]], l = le([0x04034b50, 4], ...h); parts.push(l, n, b); dir.push(le([0x02014b50, 4], [20, 2], ...h, [0, 2], [0, 2], [0, 2], [0, 4], [at, 4]), n); at += l.length + n.length + b.length; }
    const size = dir.reduce((s, x) => s + x.length, 0); return new Blob([...parts, ...dir, le([0x06054b50, 4], [0, 2], [0, 2], [files.length, 2], [files.length, 2], [size, 4], [at, 4], [0, 2])], { type: 'application/zip' });
  },
  // 小型圖卡列，各工具共用
  strip: (l, o = {}) => `<div class="strip${o.big ? ' big' : ''}">${l.map(f => `<figure><button data-open="${f.id}" aria-label="${esc(f.P.t)} Fig. ${esc(f.n)}"><img ${G.src(f)} alt="" loading="lazy" width="${f.w}" height="${f.h}"></button><figcaption><span>${esc(f.J.n)} ${f.P.y}</span>${G.star(f)}</figcaption></figure>`).join('')}</div>`,
  debounce: (f, ms = 200) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => f(...a), ms); }; },
  pct: (l, v) => l.length ? Math.round(l.filter(x => x < v).length / l.length * 100) : 0,
  med: l => { const a = [...l].sort((p, q) => p - q); return a.length ? a[a.length >> 1] : 0; },
};
// 與 scripts/semantic.py 相同的切詞
const STOP = new Set(`a about above after again against all also although am among an and any are as at be because been before being below between both but by can cannot could did do does doing down during each either et al few for from further had has have having he her here hers him his how however i if in into is it its itself just less let ll may me might more most much must my no nor not note notes now of off on once one only or other our ours out over own per rather re s same she should since so some such than that the their theirs them then there these they this those through thus to too two under until up upon us very was we well were what when where whether which while who whom why will with within without would yet you your abstract article paper study studies figure figures fig show shows shown showing using used use uses based results result find finds found finding findings research analysis analyses data also examine examines investigate explore explores present presents provide provides suggest suggests however including include across three four five first second new different large small high low higher lower important various several many current given source sources author authors reference see panel panels left right plot plots line lines colour color represents represent indicate indicates respectively website journal copyright springer elsevier http https www doi org`.split(' '));
const stem = w => w.length > 4 && w.endsWith('ies') ? w.slice(0, -3) + 'y' : w.length > 4 && w.endsWith('sses') ? w.slice(0, -2) : w.length > 3 && w.endsWith('s') && !/(ss|us|is)$/.test(w) ? w.slice(0, -1) : w;
const words = t => (t.toLowerCase().match(/[a-z][a-z0-9]+(?:-[a-z0-9]+)*/g) || []).filter(w => !STOP.has(w) && w.length > 1).map(stem);
kit.words = words;
}
