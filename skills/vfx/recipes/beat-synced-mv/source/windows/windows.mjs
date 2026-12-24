// 第 7 段悬浮窗口的十二种屏幕内容。只由「拍」算出来：t = 离第 24 小节第 1 拍有几拍。
import { makeBeat, rnd, clamp, lerp, ss, ease, hit } from '../beat.mjs';
const TL = await (await fetch('../timeline.json')).json(), SET = TL.设置;
const W = 640, H = 400, TAU = Math.PI * 2;
const cv = document.getElementById('c');
let g = cv.getContext('2d', { alpha: false, willReadFrequently: true });
const SANS = 'Inter, "Noto Sans SC", sans-serif', MONO = '"JetBrains Mono", "DejaVu Sans Mono", monospace';
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d', { willReadFrequently: true })]; };
const fr = x => x - Math.floor(x), step = (t, k = 3) => Math.floor(t) + ease.out(clamp(fr(t) * k));   // 每拍快速走一格再停住
const pulse = (t, d = 4) => Math.exp(-fr(t) * d);
const LG = (x0, y0, x1, y1, ...s) => { const q = g.createLinearGradient(x0, y0, x1, y1); s.forEach((c, i) => q.addColorStop(i / (s.length - 1), c)); return q; };
const RG = (x, y, r, ...s) => { const q = g.createRadialGradient(x, y, 0, x, y, r); s.forEach((c, i) => q.addColorStop(i / (s.length - 1), c)); return q; };
const R = (x, y, w, h, r, f, st, lw = 1) => { g.beginPath(); g.roundRect(x, y, Math.max(0, w), Math.max(0, h), r); if (f) { g.fillStyle = f; g.fill(); } if (st) { g.strokeStyle = st; g.lineWidth = lw; g.stroke(); } };
const C = (x, y, r, f, st, lw = 1) => { g.beginPath(); g.arc(x, y, Math.max(0, r), 0, TAU); if (f) { g.fillStyle = f; g.fill(); } if (st) { g.strokeStyle = st; g.lineWidth = lw; g.stroke(); } };
const T = (s, x, y, z, c, w = 500, al = 'left', f = SANS) => { g.font = `${w} ${z}px ${f}`; g.textAlign = al; g.textBaseline = 'middle'; g.fillStyle = c; g.fillText(s, x, y); };
const bg = f => { g.fillStyle = f; g.fillRect(0, 0, W, H); };
const orb = (x, y, r, c) => { g.save(); g.globalCompositeOperation = 'lighter'; g.fillStyle = RG(x, y, r, c, 'rgba(0,0,0,0)'); g.fillRect(x - r, y - r, 2 * r, 2 * r); g.restore(); };
const S = fn => { g.save(); fn(); g.restore(); };
const shadow = (c, b, y = 0) => { g.shadowColor = c; g.shadowBlur = b; g.shadowOffsetY = y; };
const poly = (p, f, st, lw = 1) => { g.beginPath(); p.forEach((a, i) => i ? g.lineTo(a[0], a[1]) : g.moveTo(a[0], a[1])); g.closePath(); if (f) { g.fillStyle = f; g.fill(); } if (st) { g.strokeStyle = st; g.lineWidth = lw; g.stroke(); } };
const smooth = p => { g.beginPath(); g.moveTo(...p[0]); for (let i = 1; i < p.length; i++) { const [a, b] = p[i - 1], [c, d] = p[i], m = (a + c) / 2; g.bezierCurveTo(m, b, m, d, c, d); } };
const tick = (x, y, s, k, c, lw) => { g.strokeStyle = c; g.lineWidth = lw; g.lineCap = g.lineJoin = 'round'; const L = s * 1.9; g.setLineDash([L * k, L * 2]); g.beginPath(); g.moveTo(x - s * .5, y + s * .02); g.lineTo(x - s * .12, y + s * .4); g.lineTo(x + s * .55, y - s * .4); if (k > 0) g.stroke(); g.setLineDash([]); };
const mix = (a, b, t) => { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); const A = p(a), B = p(b); return `rgb(${A.map((v, i) => Math.round(lerp(v, B[i], clamp(t))))})`; };

// 平涂小水獭：头大身圆、小圆耳、白口鼻、肚子上一道白波浪、没有眉毛
function otter(x, y, s, { wave = 0, body = true, turn = 0 } = {}) {
  S(() => {
    g.translate(x, y); g.scale(s, s); const B = LG(-30, -60, 30, 40, '#4C8BFF', '#1F63F0', '#1748C4');
    if (body) {
      g.strokeStyle = '#1748C4'; g.lineCap = 'round'; g.lineWidth = 13; g.beginPath(); g.moveTo(22, 34); g.quadraticCurveTo(42, 38, 46, 22); g.stroke();
      g.beginPath(); g.ellipse(0, 22, 31, 29, 0, 0, TAU); g.fillStyle = B; g.fill();
      S(() => { g.clip(); g.strokeStyle = '#F3F5FF'; g.lineWidth = 7; g.beginPath(); for (let i = -34; i <= 34; i += 2) g.lineTo(i, 28 + Math.sin(i * .2) * 4); g.stroke(); });
      g.strokeStyle = '#2B6CF5'; g.lineWidth = 12; g.beginPath(); g.moveTo(-26, 12); g.lineTo(-36, 24); g.moveTo(26, 12); g.lineTo(lerp(36, 42, wave), lerp(24, -10, wave)); g.stroke();
    }
    C(-31, -42, 7.5, '#1F63F0'); C(31, -42, 7.5, '#1F63F0'); C(-31, -41, 3.6, '#163FA8'); C(31, -41, 3.6, '#163FA8');
    g.beginPath(); g.ellipse(0, -22, 41, 31, 0, 0, TAU); g.fillStyle = B; g.fill();
    g.beginPath(); g.ellipse(turn * 6, -11, 20, 12.5, 0, 0, TAU); g.fillStyle = '#F3F5FF'; g.fill();
    C(-16 + turn * 6, -25, 4.6, '#0B0D14'); C(16 + turn * 6, -25, 4.6, '#0B0D14'); C(-14.5 + turn * 6, -26.6, 1.5, '#fff'); C(17.5 + turn * 6, -26.6, 1.5, '#fff');
    g.beginPath(); g.ellipse(turn * 7, -17, 5, 3.6, 0, 0, TAU); g.fillStyle = '#0B0D14'; g.fill();
    g.strokeStyle = '#0B0D14'; g.lineWidth = 1.8; g.beginPath(); g.arc(-3.5 + turn * 6, -10, 3.5, 0, Math.PI); g.moveTo(7 + turn * 6, -10); g.arc(3.5 + turn * 6, -10, 3.5, 0, Math.PI); g.stroke();
  });
}
// 一张风景，v 决定样子；相册、剪辑预览、海报都用
const PAL = [['#FFB36B', '#FF6A88', '#5B3FA0', '#2B1E5E'], ['#BFE9FF', '#7CC4FF', '#2F7DD1', '#14457F'], ['#FDF3C8', '#B7E4A0', '#4FA66A', '#1F5B45'], ['#1B1F55', '#3E3A94', '#7A5BD0', '#120F33'], ['#FFE2D1', '#FFB4A2', '#E5788F', '#8A3B63'], ['#D8FFF4', '#7FE3D0', '#27A79B', '#0E5B63']];
function scene(x, y, w, h, v, m = 0) {
  const P = PAL[v % 6]; g.save(); g.translate(x, y); g.beginPath(); g.rect(0, 0, w, h); g.clip(); g.fillStyle = LG(0, 0, 0, h, P[0], P[1]); if (v % 6 === 3) g.fillStyle = LG(0, 0, 0, h, P[0], P[2]); g.fillRect(0, 0, w, h);
  const sx = w * (.25 + .5 * rnd('s', v)), sy = h * (.26 + .14 * rnd('y', v)); g.fillStyle = RG(sx, sy, h * .6, 'rgba(255,255,240,.75)', 'rgba(255,255,240,0)'); g.fillRect(0, 0, w, h); C(sx, sy, h * .11, '#FFFBE8');
  if (v % 6 === 3) for (let i = 0; i < 26; i++) C(rnd(v, i) * w, rnd(v, i, 2) * h * .55, h * .007 * (1 + rnd(i)), '#fff');
  for (let L = 0; L < 3; L++) { g.beginPath(); g.moveTo(0, h); const base = h * (.5 + L * .16), k = 1.6 + rnd(v, L) * 2; for (let i = 0; i <= 40; i++) { const u = i / 40; g.lineTo(u * w, base - Math.abs(Math.sin(u * k * 3 + rnd(v, L, 1) * 6 + m * (L + 1) * .25)) * h * (.2 - L * .05) - Math.sin(u * 17 + v + L) * h * .012); } g.lineTo(w, h); g.fillStyle = [P[2], mix(P[2], P[3], .55), P[3]][L]; g.globalAlpha = L ? 1 : .75; g.fill(); g.globalAlpha = 1; }
  g.restore();
}
const thumbs = {}; const thumb = v => thumbs[v] ||= (() => { const [c, x] = mk(320, 220), o = g; g = x; scene(0, 0, 320, 220, v); if (v % 7 === 3) otter(160, 158, 1.15, { wave: .8 }); g = o; return c; })();
const cover = (im, x, y, w, h, r = 0) => S(() => { g.beginPath(); g.roundRect(x, y, w, h, r); g.clip(); const k = Math.max(w / im.width, h / im.height), a = im.width * k, b = im.height * k; g.drawImage(im, x + (w - a) / 2, y + (h - b) / 2, a, b); });

// ───────── 1 代码
const CODE = `const room = open("今天");
let sun = light(16.5).soft();

for (const w of windows) {
  w.wake(beat);
  w.glow = 0.8;
}

function walk(step) {
  const p = path.at(step);
  body.lean(p.speed * 0.3);
  return p.land("轻");
}

// 每一拍推一扇窗
on(beat, (n) => {
  const w = pick(n % 12);
  w.open({ ease: "spring" });
  if (n > 32) finish();
});

const color = mix(blue, gold);
paint(sky, color, 0.65);
export default room.run();
`.split('\n');
const KW = /^(const|let|for|of|function|return|if|export|default|on)$/;
const lex = s => (s.match(/\/\/.*|"[^"]*"|[A-Za-z_]+|[\d.]+|\s+|[^\sA-Za-z_\d"]/g) || []).map((w, i, a) => [w, w.startsWith('//') ? '#6B7A9E' : w[0] === '"' ? '#8FE3B0' : KW.test(w) ? '#FF8FC7' : /^\d/.test(w) ? '#FFC27A' : /^[A-Za-z]/.test(w) ? (a[i + 1] === '(' ? '#7FB8FF' : '#E6ECFF') : '#93A2CC']);
const LEX = CODE.map(lex);
function w00(t) {
  bg(LG(0, 0, W, H, '#0A1030', '#0B0F22', '#1A1240')); orb(560, 40, 300, 'rgba(90,70,255,.28)'); orb(60, 400, 280, 'rgba(0,150,255,.18)');
  const n = t * 2 + 12, cur = Math.floor(n), sc = step(n, 2.5), lh = 32, y0 = 346;
  const block = Math.floor((cur) / 6) * 6, bp = clamp((n - block) / 1.5);
  S(() => { const y = (block - 5 - sc) * lh + y0 - lh / 2; R(52, y, 440, lh * 5, 12, `rgba(110,140,255,${.13 * (1 - fr(n / 6)) + .03})`); R(52, y, 4, lh * 5 * ease.out(bp), 2, LG(0, y, 0, y + 160, '#7FB8FF', '#C58BFF')); });
  S(() => { const y = y0 - lh / 2 + (cur + 1 - sc - 1) * lh; g.fillStyle = LG(0, 0, 520, 0, 'rgba(120,150,255,.32)', 'rgba(120,150,255,0)'); g.fillRect(0, y, 520, lh); });
  for (let i = cur - 12; i <= cur; i++) {
    const L = LEX[((i % LEX.length) + LEX.length) % LEX.length], y = (i - sc) * lh + y0; if (y < -20) continue;
    T(String(((i % 90) + 90) % 90 + 1), 38, y, 14, i === cur ? '#B9C6F5' : '#46527C', 500, 'right', MONO);
    let left = i === cur ? Math.ceil(fr(n) * 1.25 * 34) : 99, x = 66; g.font = `500 19px ${MONO}`;
    for (const [w, c] of L) { const s = w.slice(0, left); left -= w.length; if (s) { S(() => { if (i >= cur - 1) shadow(c, 12); T(s, x, y, 19, c, 500, 'left', MONO); }); g.font = `500 19px ${MONO}`; x += g.measureText(s).width; } if (left <= 0) break; }
    if (i === cur) S(() => { shadow('#9FC4FF', 16); R(x + 2, y - 12, 10, 24, 2, '#CFE0FF'); });
  }
  // 右侧小地图
  R(520, 20, 100, 230, 14, 'rgba(255,255,255,.05)');
  S(() => { g.beginPath(); g.roundRect(520, 20, 100, 230, 14); g.clip(); for (let i = cur - 28; i <= cur; i++) { const L = LEX[((i % LEX.length) + LEX.length) % LEX.length]; let x = 532; const y = 226 + (i - sc) * 7.4; for (const [w, c] of L) { const l = w.length * 3; if (w.trim()) R(x, y, l - 1, 3.6, 1.8, c); x += l; } } });
  // 运行卡
  const k = fr(t / 4), ok = k > .72; S(() => { shadow(ok ? 'rgba(70,240,160,.6)' : 'rgba(90,130,255,.5)', 24); R(488, 272, 132, 108, 18, LG(488, 272, 620, 380, '#1D2756', '#231B52')); });
  g.lineCap = 'round'; C(554, 318, 26, null, 'rgba(255,255,255,.12)', 7); g.beginPath(); g.arc(554, 318, 26, -Math.PI / 2, -Math.PI / 2 + TAU * clamp(k / .7)); g.strokeStyle = ok ? '#4BF0A0' : '#7FB8FF'; g.lineWidth = 7; g.stroke();
  if (ok) tick(554, 318, 20, clamp((k - .72) / .08), '#4BF0A0', 5); T(ok ? '通过' : '运行', 554, 363, 15, '#DDE6FF', 700, 'center');
}
// ───────── 2 图表
const DS = (k, i, s) => .22 + .7 * clamp((i / 11) * .55 + .5 * rnd('d', k, i, s));
const vAt = (t, i, s) => { const u = t / 2 - i * .05, k = Math.floor(u), e = ease.spring(fr(u) * 1.15, 1.1, 5); return lerp(k < 0 ? .04 : DS(k, i, s), DS(k + 1, i, s), e); };
function w01(t) {
  bg(LG(0, 0, W, H, '#FFFFFF', '#F1F4FF', '#E7ECFF')); g.fillStyle = RG(80, 20, 380, 'rgba(120,200,255,.28)', 'rgba(120,200,255,0)'); g.fillRect(0, 0, W, H); g.fillStyle = RG(600, 380, 380, 'rgba(180,130,255,.26)', 'rgba(180,130,255,0)'); g.fillRect(0, 0, W, H);
  const num = Math.round(lerp(120, 986, clamp((step(t + 2, 1.6)) / 38)));
  T(num + 'k', 34, 58, 50, '#141A3A', 800); S(() => { const w = 96 + 4 * pulse(t); R(186 - (w - 96) / 2, 42, w, 32, 16, '#D9F8E8'); g.fillStyle = '#12B76A'; poly([[202, 63], [210, 51], [218, 63]], '#12B76A'); T('+' + (12 + Math.floor(t / 2)) + '%', 224, 59, 16, '#0A8F52', 700); });
  const x0 = 34, bw = 30, gap = 12.5, yb = 366, hh = 240, X = i => x0 + i * (bw + gap);
  for (let i = 0; i < 4; i++) { g.strokeStyle = 'rgba(60,80,160,.09)'; g.lineWidth = 1.5; g.setLineDash([2, 7]); g.lineCap = 'round'; g.beginPath(); g.moveTo(x0, yb - i * 74); g.lineTo(606, yb - i * 74); g.stroke(); g.setLineDash([]); }
  const hot = ((Math.floor(t) % 12) + 12) % 12;
  for (let i = 0; i < 12; i++) { const h = vAt(t, i, 0) * hh * .82; R(X(i), yb - hh * .9, bw, hh * .9, 10, 'rgba(80,100,200,.05)'); S(() => { if (i === hot) shadow('rgba(80,90,255,.55)', 22, 4); R(X(i), yb - h, bw, h, 10, i === hot ? LG(0, yb - h, 0, yb, '#FF7AB8', '#7B5CFF') : LG(0, yb - h, 0, yb, '#6FA8FF', '#5B6BFF', '#B9C6FF')); }); }
  const pts = [...Array(12)].map((_, i) => [X(i) + bw / 2, yb - 30 - vAt(t - .6, i, 1) * hh * .86]);
  S(() => { smooth(pts); g.lineTo(pts[11][0], yb); g.lineTo(pts[0][0], yb); g.closePath(); g.fillStyle = LG(0, 110, 0, yb, 'rgba(255,150,60,.24)', 'rgba(255,150,60,0)'); g.fill(); shadow('rgba(255,130,50,.6)', 14, 5); smooth(pts); g.strokeStyle = LG(x0, 0, 540, 0, '#FFB547', '#FF6B4A'); g.lineWidth = 5; g.lineCap = 'round'; g.stroke(); });
  const [a, b] = pts[hot]; C(a, b, 13 + 8 * pulse(t), 'rgba(255,110,70,.2)'); C(a, b, 8, '#fff', '#FF6B4A', 4);
  // 圆环
  let an = -Math.PI / 2; const v = [0, 1, 2].map(i => .3 + vAt(t, i * 3, 7)), sm = v[0] + v[1] + v[2]; g.lineCap = 'butt'; v.forEach((q, i) => { const e = an + q / sm * TAU; g.beginPath(); g.arc(578, 62, 32, an + .07, e - .07); g.strokeStyle = ['#5B6BFF', '#FF7AB8', '#2DD4BF'][i]; g.lineWidth = 13; g.stroke(); an = e; });
  for (let i = 0; i < 3; i++) { R(560, 128 + i * 76, 52, 62, 14, 'rgba(255,255,255,.85)'); const c = ['#5B6BFF', '#FF7AB8', '#2DD4BF'][i]; for (let j = 0; j < 5; j++) { const h = 8 + 30 * vAt(t - j * .2, j + i * 3, 3); R(567 + j * 8, 128 + i * 76 + 52 - h, 5, h, 2.5, c); } }
}
// ───────── 3 画画：草稿 → 铺色 → 活过来
const hill = (a, b, c, s) => { const p = []; for (let x = -10; x <= 650; x += 10) p.push([x, a + Math.sin(x * b + s) * c + Math.sin(x * b * 2.7 + s * 3) * c * .3]); return p; };
const HILLS = [hill(178, .012, 34, 1), hill(212, .009, 40, 3.4), hill(246, .014, 22, .4)];
const [pc, px] = mk(W, H), [mc, mx] = mk(W, H);
const DAY = { sky: ['#3C2A86', '#C4508F', '#FF8A5C', '#FFD98A'], g: ['rgba(255,240,180,.95)', 'rgba(255,190,110,.35)', 'rgba(255,150,100,0)'], sun: '#FFF6D0', cl: ['#FFB38F', '#F07FA0'], h0: ['#A8579B', '#6A3F97', '#35307C'], h1: ['#E58A8A', '#8A4FA0', '#2C2A6A'], w: ['#FF9E72', '#A8508F', '#33286F'], sp: ['#FFE9A8', '#FFB58A'], tr: ['#231F5C', '#3D2F80'] };
const NIGHT = { sky: ['#070B2E', '#1B2A78', '#3F5FC0', '#8FC3F0'], g: ['rgba(235,245,255,.85)', 'rgba(140,190,255,.3)', 'rgba(120,170,255,0)'], sun: '#F6FBFF', cl: ['#5B7BD0', '#7FA0E8'], h0: ['#3C57A8', '#253B86', '#142258'], h1: ['#6F93DC', '#35539F', '#101B48'], w: ['#7FB4EC', '#2F4C9E', '#0E1846'], sp: ['#F2FAFF', '#A9D2FF'], tr: ['#0B1236', '#1A2A66'] };
function painting(t, detail, P = DAY) {
  g.fillStyle = LG(0, 0, 0, 260, ...P.sky); g.fillRect(0, 0, W, H);
  g.fillStyle = RG(400, P === NIGHT ? 120 : 176, 260, ...P.g); g.fillRect(0, 0, W, H); C(400, P === NIGHT ? 120 : 172, 40, P.sun); if (P === NIGHT) for (let i = 0; i < 70; i++) { g.globalAlpha = .4 + .6 * Math.sin(t * 2 + i * 3) ** 2; C(rnd('st', i) * W, rnd('st', i, 1) * 150, 1 + 1.6 * rnd('st', i, 2), '#fff'); } g.globalAlpha = 1;
  if (detail) { for (let i = 0; i < 9; i++) { const x = (rnd('c', i) * 760 + t * (3 + i * .5)) % 760 - 60, y = 26 + rnd('c', i, 1) * 90; g.globalAlpha = .55; for (let j = 0; j < 4; j++) { g.beginPath(); g.ellipse(x + j * 20, y + Math.sin(j * 2) * 4, 34 - j * 3, 6, 0, 0, TAU); g.fillStyle = P.cl[i % 2 ? 0 : 1]; g.fill(); } g.globalAlpha = 1; } }
  HILLS.forEach((p, i) => { poly([...p, [650, 400], [-10, 400]], LG(0, 140 + i * 30, 0, 320, P.h0[i], P.h1[i])); });
  if (detail) for (let i = 0; i < 46; i++) { const x = rnd('t', i) * 640, p = HILLS[2][Math.round((x + 10) / 10)], h = 12 + rnd('t', i, 1) * 20; poly([[x - h * .28, p[1] + 6], [x, p[1] - h], [x + h * .28, p[1] + 6]], P.tr[i % 3 ? 0 : 1]); }
  g.fillStyle = LG(0, 262, 0, 400, ...P.w); g.fillRect(0, 264, W, 136);
  if (detail) { for (let i = 0; i < 60; i++) { const y = 268 + rnd('w', i) * 128, k = (y - 262) / 130, w = (20 + 60 * rnd('w', i, 1)) * (.5 + k), sp = Math.abs(rnd('w', i, 2) - .5) * 2, x = 400 + (rnd('w', i, 3) - .5) * (120 + 620 * sp) + Math.sin(t * 1.2 + i) * 8; g.globalAlpha = .28 + .4 * (1 - sp) * (.6 + .4 * Math.sin(t * 2 + i * 2)); R(x - w / 2, y, w, 2 + 3 * k, 2, P.sp[sp < .5 ? 0 : 1]); } g.globalAlpha = 1; }
}
function boat(t, sk) {
  const x = 232 + (sk ? 0 : 2.2 * Math.max(0, t - 12)), y = 338 + Math.sin(t * Math.PI / 2) * 3; const hull = [[-78, -14], [-58, 16], [54, 16], [80, -16], [40, -6], [-40, -6]];
  S(() => { g.translate(x, y); g.rotate(Math.sin(t * Math.PI / 2 + 1) * .03);
    if (sk) { poly(hull, null, sk, 2.4); C(0, -62, 33, null, sk, 2.4); C(-29, -80, 7, null, sk, 2.4); C(29, -80, 7, null, sk, 2.4); g.beginPath(); g.ellipse(0, -52, 15, 10, 0, 0, TAU); g.stroke(); g.beginPath(); g.moveTo(28, -34); g.lineTo(78, 26); g.stroke(); }
    else { g.globalAlpha = .3; g.beginPath(); g.ellipse(0, 24, 92, 8, 0, 0, TAU); g.fillStyle = '#1B1648'; g.fill(); g.globalAlpha = 1; otter(0, -40, .92, { turn: .6 }); const a = Math.sin(t * Math.PI) * .22; S(() => { g.translate(30, -28); g.rotate(a); g.strokeStyle = '#F2C48A'; g.lineCap = 'round'; g.lineWidth = 6; g.beginPath(); g.moveTo(-8, -16); g.lineTo(42, 48); g.stroke(); g.lineWidth = 13; g.beginPath(); g.moveTo(36, 40); g.lineTo(46, 54); g.stroke(); }); poly(hull, LG(0, -16, 0, 18, '#FFB066', '#C9563F')); g.strokeStyle = '#FFE0B0'; g.lineWidth = 3; g.beginPath(); g.moveTo(-78, -14); g.quadraticCurveTo(0, 4, 80, -16); g.stroke(); } });
}
const ZIG = r => { const p = []; for (let i = 0; i <= r; i++) { p.push([i % 2 ? 690 : -50, -10 + i * 420 / r]); } return p; };
function brush(p, k, lw) { const L = p.slice(1).map((q, i) => Math.hypot(q[0] - p[i][0], q[1] - p[i][1])), all = L.reduce((a, b) => a + b); mx.clearRect(0, 0, W, H); mx.lineCap = mx.lineJoin = 'round'; let d = all * k, tip = p[0]; mx.strokeStyle = '#000'; mx.lineWidth = lw; mx.beginPath(); mx.moveTo(...p[0]); for (let i = 0; i < L.length && d > 0; i++) { const u = Math.min(1, d / L[i]); tip = [lerp(p[i][0], p[i + 1][0], u), lerp(p[i][1], p[i + 1][1], u)]; mx.lineTo(...tip); d -= L[i]; } mx.stroke(); for (const [o, a] of [[lw * .5, .5], [-lw * .5, .35]]) { mx.globalAlpha = a; mx.lineWidth = lw * .12; mx.save(); mx.translate(0, o * 1.05); mx.stroke(); mx.restore(); } mx.globalAlpha = 1; return tip; }
function w02(t) {
  bg('#FBF6EC'); for (let i = 0; i < 220; i++) { g.fillStyle = `rgba(120,90,50,${.03 + .05 * rnd('p', i)})`; g.fillRect(rnd('p', i, 1) * W, rnd('p', i, 2) * H, 2, 2); }
  const sk = clamp((t + 3) / 6), pen = 'rgba(58,52,92,.85)'; let tip = null;
  S(() => { g.lineCap = g.lineJoin = 'round'; g.strokeStyle = pen; g.lineWidth = 2.6; const D = (k, len) => g.setLineDash([len * clamp(k), 9999]); HILLS.forEach((p, i) => { D(sk * 4 - i * .5, 900); for (const o of [0, 1.6]) { g.beginPath(); p.forEach(([x, y]) => g.lineTo(x, y + o * Math.sin(x * .05))); g.stroke(); } }); D(sk * 3 - .8, 300); C(400, 172, 40, null, pen, 2.6); D(sk * 2.4 - 1.2, 700); g.beginPath(); g.moveTo(0, 264); g.lineTo(640, 264); g.stroke(); D(sk * 2.4 - 1.3, 420); boat(t, pen); g.setLineDash([]); for (let i = 0; i < 20 * sk; i++) { g.beginPath(); g.moveTo(40 + i * 29, 290 + (i * 37) % 90); g.lineTo(70 + i * 29, 288 + (i * 37) % 90); g.stroke(); } });
  const layer = (k, lw, r, det, P) => { if (k <= 0) return; const o = g; g = px; painting(t, det, P); if (det) boat(t); g = o; if (k < 1) { tip = brush(ZIG(r), k, lw); px.save(); px.globalCompositeOperation = 'destination-in'; px.drawImage(mc, 0, 0); px.restore(); } g.drawImage(pc, 0, 0); };
  const k1 = clamp((step(t, 1.4) - 2) / 5), k2 = clamp((step(t, 1.4) - 7) / 6); if (k2 < 1) { layer(k1, 74, 7, false); if (k1 > .3 && k2 < 1) S(() => { g.globalAlpha = .4; g.strokeStyle = pen; g.lineWidth = 2.4; boat(t, pen); }); } const s = step(t, 1.4), k3 = clamp((s - 16) / 6), k4 = clamp((s - 26) / 6);
  if (k2 > 0 && k3 < 1) layer(k2, 54, 9, true, DAY); if (k3 > 0 && k4 < 1) layer(k3, 54, 9, true, NIGHT); if (k4 > 0) layer(k4, 54, 9, true, DAY);
  if (tip) S(() => { shadow('rgba(0,0,0,.35)', 10, 3); C(clamp(tip[0], 20, 620), clamp(tip[1], 20, 380), 17, k3 > 0 && k4 <= 0 ? '#5B8BE8' : k2 > 0 ? '#FFB066' : '#C4508F', '#fff', 4); });
  S(() => { shadow('rgba(30,10,60,.35)', 20, 5); R(16, 66, 46, 268, 23, 'rgba(255,255,255,.93)'); }); const on = ((Math.floor(t / 2) % 6) + 6) % 6; ['#3C2A86', '#C4508F', '#FF8A5C', '#FFD98A', '#1F63F0', '#35307C'].forEach((c, i) => { const y = 92 + i * 43; C(39, y, i === on ? 15 : 11.5, c); if (i === on) C(39, y, 18.5, null, c, 2.5); });
}
// ───────── 4 剪辑时间线
function w03(t) {
  bg(LG(0, 0, 0, H, '#17181F', '#0D0E13')); orb(320, 100, 320, 'rgba(255,120,60,.12)');
  const sh = Math.floor((t + 40) / 2), m = (t + 40) / 2; S(() => { shadow('rgba(255,150,90,.35)', 30); R(24, 18, 356, 200, 14, '#000'); }); S(() => { g.beginPath(); g.roundRect(24, 18, 356, 200, 14); g.clip(); const z = 1.04 + .1 * fr(m) + .05 * pulse(t, 5); g.translate(202, 118); g.scale(z, z); g.translate(-202, -118); scene(24, 18, 356, 200, sh % 6, t); otter(202 + Math.sin(t * .6) * 40, 150 - Math.abs(Math.sin(t * Math.PI)) * 16, .88, { wave: .5 + .5 * Math.sin(t * Math.PI * 2), turn: Math.sin(t) }); });
  R(40, 196, 324, 5, 2.5, 'rgba(255,255,255,.3)'); R(40, 196, 324 * fr(t / 16), 5, 2.5, '#fff'); C(40 + 324 * fr(t / 16), 198.5, 7, '#fff');
  // 调色轮和滑杆
  for (let i = 0; i < 3; i++) { const x = 432 + i * 74; const q = g.createConicGradient(0, x, 58); ['#FF5D5D', '#FFD35D', '#5DFF9B', '#5DC8FF', '#A05DFF', '#FF5D5D'].forEach((c, j) => q.addColorStop(j / 5, c)); C(x, 58, 27, null, q, 6); C(x + Math.cos(t * .7 + i * 2) * 13, 58 + Math.sin(t * .9 + i) * 13, 6, '#fff'); }
  for (let i = 0; i < 4; i++) { const y = 118 + i * 28, v = .5 + .38 * Math.sin(step(t / 2 + i * .3, 2) * 2 + i * 1.7); R(406, y, 210, 7, 3.5, 'rgba(255,255,255,.12)'); R(406, y, 210 * v, 7, 3.5, ['#FF9B5D', '#5DC8FF', '#B08CFF', '#5DE6A8'][i]); C(406 + 210 * v, y + 3.5, 9, '#fff'); }
  // 轨道：播放头不动，片段往左走，新片段按拍从上面拍下来
  const pxB = 46, hx = 330, X = b => hx + (b - t) * pxB; R(0, 234, W, 166, 0, '#101117'); for (let b = Math.floor(t) - 8; b < t + 8; b += .5) R(X(b), 238, 2, b % 4 === 0 ? 12 : b % 1 ? 4 : 8, 1, 'rgba(255,255,255,.35)');
  S(() => { g.beginPath(); g.rect(0, 234, W, 166); g.clip();
    [[0, 256, 54, 2], [1, 316, 30, 1.5], [2, 352, 38, 4]].forEach(([k, y, h, L]) => { R(0, y, W, h, 0, 'rgba(255,255,255,.03)'); for (let i = Math.floor((t - 9) / L); i * L < t + 7; i++) { const b = i * L, land = b - 4.5 + (k === 1 ? .5 : 0), e = clamp((t - land) / .35); if (t < land && t > -9) continue; const dy = -46 * (1 - ease.back(e, 1.4)), x = X(b) + 2, w = L * pxB - 4, f = hit(t, land + .3, 3); S(() => { g.globalAlpha = clamp(e * 2); if (f > .05) shadow('rgba(255,255,255,.6)', 24 * f); if (k === 0) { R(x, y + dy, w, h, 9, '#333'); g.shadowBlur = 0; const v = ((i + 20) % 6 + 6) % 6; cover(thumb(v), x, y + dy, w / 2, h, [9, 0, 0, 9]); cover(thumb(v), x + w / 2, y + dy, w / 2, h, [0, 9, 9, 0]); R(x, y + dy, w, h, 9, f > .05 ? `rgba(255,255,255,${f * .5})` : null, PAL[v][1], 2.5); } else if (k === 1) { if (rnd('tt', i) < .3) return; const c = ['#8B6CFF', '#FF6FA5', '#2FB8FF'][((i % 3) + 3) % 3]; R(x, y + dy, w * .92, h, 9, c); R(x + 10, y + dy + 12, w * .5, 6, 3, 'rgba(255,255,255,.75)'); } else { R(x, y + dy, w, h, 9, '#12463C'); for (let j = 0; j < w - 8; j += 5) { const q = (b + j / pxB), a = (.25 + .75 * Math.exp(-fr(q) * 3)) * (.5 + .5 * rnd('a', i, j)) * h * .42; R(x + 5 + j, y + dy + h / 2 - a, 3, a * 2, 1.5, '#4BF0B4'); } } }); } }); });
  S(() => { shadow('#FF7A45', 18); R(hx - 1.5, 236, 3.5, 164, 2, '#FF8A55'); poly([[hx - 9, 236], [hx + 9, 236], [hx + 9, 246], [hx, 256], [hx - 9, 246]], '#FF8A55'); });
}
// ───────── 5 线框小房子
const box = (x0, y0, z0, x1, y1, z1, c) => ({ c, f: [[[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]], [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1]], [[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]]] });
const cone = (x, z, y0, y1, r, c) => { const p = [...Array(7)].map((_, i) => [x + Math.cos(i / 7 * TAU) * r, y0, z + Math.sin(i / 7 * TAU) * r]), a = [x, y1, z]; return { c, f: [...p.map((q, i) => [q, p[(i + 1) % 7], a]), p] }; };
const quad = (ax, u0, v0, u1, v1, w) => ax === 'z' ? [[u0, v0, w], [u1, v0, w], [u1, v1, w], [u0, v1, w]] : [[w, v0, u0], [w, v0, u1], [w, v1, u1], [w, v1, u0]];
const HOUSE = (() => { const b = box(-1.3, 0, -.95, 1.3, 1.25, .95, '#FFE9D2'), rf = { c: '#FF6B5B', f: [[[-1.5, 1.15, -1.2], [1.5, 1.15, -1.2], [1.5, 2.15, 0], [-1.5, 2.15, 0]], [[-1.5, 1.15, 1.2], [1.5, 1.15, 1.2], [1.5, 2.15, 0], [-1.5, 2.15, 0]], [[-1.5, 1.15, -1.2], [-1.5, 1.15, 1.2], [-1.5, 2.15, 0]], [[1.5, 1.15, -1.2], [1.5, 1.15, 1.2], [1.5, 2.15, 0]]] };
  b.d = [[0, 0, quad('z', -1, .45, -.45, .95, -.96), '#FFD66B'], [0, 1, quad('z', .45, .45, 1, .95, -.96), '#FFD66B'], [1, 2, quad('z', -.25, 0, .25, .85, .96), '#3D6BFF'], [1, 3, quad('z', -1.05, .45, -.55, .95, .96), '#FFD66B'], [1, 4, quad('z', .55, .45, 1.05, .95, .96), '#FFD66B'], [2, 5, quad('x', -.4, .4, .4, .98, -1.31), '#FFD66B'], [3, 6, quad('x', -.4, .4, .4, .98, 1.31), '#FFD66B']];
  return { slab: box(-2.5, -.18, -2, 2.5, 0, 2, '#8FD98A'), house: [b, rf, box(.55, 1.6, -.62, .9, 2.45, -.28, '#E9DCEB')], trees: [[-2, 1.4], [2.05, 1.35], [1.95, -1.4], [-2.05, -1.2]].map(([x, z], i) => [box(x - .07, 0, z - .07, x + .07, .35, z + .07, '#8A5A44'), cone(x, z, .3, 1.05, .42, '#35B98A'), cone(x, z, .72, 1.5 + i * .06, .32, '#4FD3A0')]) }; })();
function w04(t) {
  bg(LG(0, 0, W, H, '#0B1D4A', '#12256B', '#3A1D78')); orb(320, 230, 330, 'rgba(60,150,255,.32)'); orb(560, 60, 220, 'rgba(255,90,200,.2)');
  const a = .6 + t * .16, ca = Math.cos(a), sa = Math.sin(a), ti = .5, ct = Math.cos(ti), st = Math.sin(ti);
  const v3 = ([x, y, z]) => { const X = x * ca - z * sa, Z = x * sa + z * ca; return [X, (y - .75) * ct - Z * st, (y - .75) * st + Z * ct]; }, P = p => { const [x, y, z] = v3(p), k = 495 / (7.2 - z); return [320 + x * k, 196 - y * k]; };
  g.lineWidth = 1.2; for (let i = -6; i <= 6; i++) { for (const q of [[[i, -.2, -6], [i, -.2, 6]], [[-6, -.2, i], [6, -.2, i]]]) { const [A, B] = q.map(P); g.strokeStyle = 'rgba(130,190,255,.16)'; g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.stroke(); } }
  const cyc = 16, u = ((t + 1) % cyc + cyc) % cyc, sol = t < 2 ? 0 : u < 3 ? (t < 14 ? 0 : 1 - ease.io(u / 3)) : ease.io((u - 3) / 5), wire = t < 3 ? clamp((t + 3) / 5) : 1, roofC = ['#FF6B5B', '#7A6BFF', '#FFB03B'][Math.floor((t + 1) / cyc) % 3] || '#FF6B5B', night = ss(10, 13, u);
  const light = (() => { const v = [.5, .75, -.45]; const l = Math.hypot(...v); return v.map(q => q / l); })();
  const objs = o => { const all = o.f.flat(), c = [0, 1, 2].map(i => all.reduce((s, p) => s + p[i], 0) / all.length); return o.f.map((f, i) => { const s = (a, b) => a.map((v, k) => v - b[k]), A = s(f[1], f[0]), B = s(f[2], f[0]); let n = [A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]]; const l = Math.hypot(...n); n = n.map(v => v / l); const m = [0, 1, 2].map(k => f.reduce((q, p) => q + p[k], 0) / f.length); if (n.reduce((q, v, k) => q + v * (m[k] - c[k]), 0) < 0) n = n.map(v => -v); const M = v3(m), N0 = v3([n[0], n[1] + .75, n[2]]); const vis = N0[0] * (0 - M[0]) + N0[1] * (0 - M[1]) + N0[2] * (7.2 - M[2]) > 0; return { f, i, n, vis }; }); };
  const drawO = (o, col) => { const F = objs(o); for (const { f, i, n, vis } of F) if (vis) { const L = clamp(.52 + .55 * (n[0] * light[0] + n[1] * light[1] + n[2] * light[2])); const p = f.map(P); poly(p, mix('#2B2466', col || o.c, L + .12), 'rgba(255,255,255,.22)', 1); for (const [fi, , q, c] of o.d || []) if (fi === i) S(() => { if (c === '#FFD66B') shadow('#FFC94A', 20 * night); poly(q.map(P), c === '#FFD66B' ? mix('#8FC7FF', '#FFE27A', night) : c, '#fff', 2.5); }); } };
  const wireO = (o, c, k) => { g.setLineDash([k * 900, 1999]); for (const f of o.f) poly(f.map(P), 'rgba(110,190,255,.05)', c, 1.8); for (const d of o.d || []) poly(d[2].map(P), null, c, 1.6); g.setLineDash([]); };
  const parts = [...HOUSE.trees.map(o => ({ z: v3(o[0].f[0][0])[2], o })), { z: 0, o: HOUSE.house, h: 1 }].sort((a, b) => a.z - b.z), ys = lerp(410, 22, sol);
  S(() => { g.beginPath(); g.rect(0, 0, W, ys); g.clip(); shadow('#4FC3FF', 10); wireO(HOUSE.slab, '#4FA8FF', wire); for (const p of parts) p.o.forEach((o, i) => wireO(o, p.h ? '#8CEBFF' : '#7BB6FF', clamp(wire * 1.6 - i * .15))); if (sol < .02 || sol < 1) { for (const p of parts) for (const o of p.o) for (const f of o.f.slice(0, 2)) for (const q of f) { const [x, y] = P(q); if (wire > .8) C(x, y, 2.6, '#fff'); } } });
  S(() => { g.beginPath(); g.rect(0, ys, W, H - ys); g.clip(); S(() => { shadow('rgba(0,0,0,.5)', 30, 16); poly([[-2.5, 0, -2], [2.5, 0, -2], [2.5, 0, 2], [-2.5, 0, 2]].map(P), '#5DBB7A'); }); drawO(HOUSE.slab); for (const p of parts) p.o.forEach((o, i) => drawO(o, p.h && i === 1 ? roofC : null)); });
  if (sol > .01 && sol < .99) S(() => { shadow('#7FF0FF', 24); R(40, ys - 1.5, 560, 3.5, 2, '#C8FBFF'); g.fillStyle = LG(0, ys, 0, ys + 50, 'rgba(120,240,255,.35)', 'rgba(120,240,255,0)'); g.fillRect(40, ys, 560, 50); });
  // 方位环
  C(584, 344, 28, 'rgba(255,255,255,.08)', 'rgba(255,255,255,.25)', 1.5); [['#FF6B7A', a], ['#5DE6A8', a + Math.PI / 2]].forEach(([c, q]) => { g.strokeStyle = c; g.lineWidth = 4; g.lineCap = 'round'; g.beginPath(); g.moveTo(584, 344); g.lineTo(584 + Math.cos(q) * 20, 344 + Math.sin(q) * 11); g.stroke(); C(584 + Math.cos(q) * 20, 344 + Math.sin(q) * 11, 4.5, c); }); g.strokeStyle = '#6FB1FF'; g.beginPath(); g.moveTo(584, 344); g.lineTo(584, 324); g.stroke(); C(584, 324, 4.5, '#6FB1FF');
  for (let i = 0; i < 4; i++) { const on = Math.floor(clamp(sol) * 3.99) >= i; R(24, 254 + i * 32, 24, 24, 8, on ? ['#8CEBFF', '#8FD98A', '#FFE9D2', roofC][i] : 'rgba(255,255,255,.1)'); }
}
// ───────── 6 地图连线
const PATH = (() => { let i = 6, j = 6; const p = [[i, j]]; for (let k = 0; k < 60; k++) { const r = rnd('path', k >> 1); if (r < .46) i++; else if (r < .86) j++; else i++; p.push([i, j]); } return p; })();
function w05(t) {
  bg('#EAF0E6'); const u = Math.max(0, step(t, 1.35) + 6), k0 = Math.floor(u), f = u - k0, at = q => { const a = Math.floor(q), b = PATH[a], c = PATH[a + 1]; return [lerp(b[0], c[0], q - a), lerp(b[1], c[1], q - a)]; };
  const sm = [0, 1, 2, 3, 4].map(d => at(clamp(t + 6 - d * .6 + 1.2, 0, 55))).reduce((a, b) => [a[0] + b[0] / 5, a[1] + b[1] / 5], [0, 0]); const K = 98, I = (x, y, z = 0) => [320 + ((x - sm[0]) - (y - sm[1])) * K * .82, 220 + ((x - sm[0]) + (y - sm[1])) * K * .46 - z];
  const ci = Math.round(sm[0]), cj = Math.round(sm[1]), rw = .11, cells = []; for (let s = -9; s <= 9; s++) for (let d = -9; d <= 9; d++) if (((s + d) & 1) === 0) cells.push([ci + (s + d) / 2, cj + (s - d) / 2]); cells.sort((a, b) => a[0] + a[1] - b[0] - b[1]); bg('#FFFFFF');
  const Q = (x0, y0, x1, y1, z = 0) => [I(x0, y0, z), I(x1, y0, z), I(x1, y1, z), I(x0, y1, z)], kind = (x, y) => (x - y + 40) % 7 === 3 ? 'w' : rnd('kd', x, y) < .2 ? 'p' : 'b';
  for (const [x, y] of cells) { const k = kind(x, y), w = k === 'w'; poly(w ? Q(x - .01, y - .01, x + 1.01, y + 1.01) : Q(x + rw, y + rw, x + 1 - rw, y + 1 - rw), w ? '#9AD7FF' : k === 'p' ? '#BFE8B4' : '#EDEFF7'); if (w) { g.strokeStyle = 'rgba(255,255,255,.75)'; g.lineWidth = 2.5; g.lineCap = 'round'; for (let i = 0; i < 3; i++) { const s = fr(rnd(x, y, i) + t * .06); const A = I(x + .15 + s * .5, y + .2 + i * .28), B = I(x + .32 + s * .5, y + .2 + i * .28); g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.stroke(); } } }
  // 桥面
  for (const [x, y] of cells) if (kind(x, y) === 'w') { poly(Q(x - .01, y - rw, x + 1.01, y + rw), '#fff'); poly(Q(x - rw, y - .01, x + rw, y + 1.01), '#fff'); }
  const line = (q0, q1) => { g.beginPath(); g.moveTo(...I(...at(q0))); for (let i = Math.floor(q0) + 1; i < q1; i++) g.lineTo(...I(...PATH[i])); g.lineTo(...I(...at(q1))); };
  S(() => { g.lineCap = g.lineJoin = 'round'; line(u, 56); g.strokeStyle = '#C9D3EE'; g.lineWidth = 6; g.setLineDash([1, 14]); g.stroke(); g.setLineDash([]); shadow('rgba(60,90,255,.6)', 18, 4); line(0, u); g.strokeStyle = '#fff'; g.lineWidth = 17; g.stroke(); g.shadowBlur = 0; g.strokeStyle = LG(0, 100, W, 300, '#24C6FF', '#4A6BFF', '#B04CFF'); g.lineWidth = 11; g.stroke(); });
  for (const [x, y] of cells) { const k = kind(x, y); if (k === 'p') for (let i = 0; i < 4; i++) { const p = I(x + .28 + .45 * rnd(x, y, i), y + .28 + .45 * rnd(x, y, i, 1)); C(p[0], p[1] + 2, 9, 'rgba(40,90,60,.18)'); C(p[0], p[1] - 9, 10, i % 2 ? '#6CC98A' : '#86D99A'); }
    if (k === 'b') for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { if (rnd(x, y, a, b, 'e') < .22) continue; const x0 = x + rw + .06 + a * .36, y0 = y + rw + .06 + b * .36, x1 = x0 + .3, y1 = y0 + .3, near = Math.min(1, Math.hypot(x0 - sm[0], y0 - sm[1]) / 2), h = (10 + 34 * rnd(x, y, a, b)) * (.55 + .45 * near), c = ['#FFFFFF', '#FFE3D3', '#DDE6FF', '#FFF2C9', '#E9DDFF'][Math.floor(rnd(x, y, a, b, 2) * 5)]; poly([I(x0, y1), I(x1, y1), I(x1, y1, h), I(x0, y1, h)], mix(c, '#7C86B8', .2)); poly([I(x1, y0), I(x1, y1), I(x1, y1, h), I(x1, y0, h)], mix(c, '#6A74AE', .38)); poly(Q(x0, y0, x1, y1, h), c); } }
  S(() => { g.globalAlpha = .45; g.lineCap = g.lineJoin = 'round'; line(0, u); g.strokeStyle = LG(0, 100, W, 300, '#24C6FF', '#4A6BFF', '#B04CFF'); g.lineWidth = 7; g.stroke(); });
  for (let i = 0; i < 56; i += 4) { const e = i <= u ? 1 : 0; const p = I(...PATH[i]); if (p[0] < -40 || p[0] > 680) continue; const j = ease.spring((t + 6 - i + .1) * 1.2, 1.4, 5), s = e ? j : .55; S(() => { g.translate(...p); g.beginPath(); g.ellipse(0, 0, 12 * s, 6 * s, 0, 0, TAU); g.fillStyle = 'rgba(30,30,80,.25)'; g.fill(); g.scale(s, s); g.fillStyle = e ? ['#FF5C7A', '#FF9F2E', '#18B982'][(i / 4) % 3] : '#A9B4D6'; g.beginPath(); g.moveTo(0, 0); g.bezierCurveTo(-8, -14, -20, -20, -20, -35); g.arc(0, -35, 20, Math.PI, 0); g.bezierCurveTo(20, -20, 8, -14, 0, 0); g.fill(); C(0, -35, 9, '#fff'); }); }
  const p = I(...at(u)); C(p[0], p[1], 18 + 22 * (1 - pulse(t, 2)), `rgba(80,100,255,${.35 * pulse(t, 2)})`); S(() => { shadow('rgba(60,80,255,.7)', 16); C(p[0], p[1], 14, '#fff'); }); C(p[0], p[1], 9, '#4A5CFF');
  S(() => { shadow('rgba(40,50,120,.25)', 18, 5); R(20, 18, 190, 60, 20, 'rgba(255,255,255,.95)'); }); C(50, 48, 16, '#4A5CFF'); poly([[43, 53], [50, 38], [57, 53], [50, 49]], '#fff'); R(78, 40, 112, 6, 3, '#E2E6F5'); R(78, 40, 112 * clamp((t + 6) / 42), 6, 3, LG(78, 0, 190, 0, '#24C6FF', '#7A5CFF')); R(78, 54, 66, 6, 3, '#C9D0E8');
}
// ───────── 7 海报自己拼
const PO = [['#FF5A36', '#FFD6A5', '#1C1B3A', '#FFF6E9', SET.海报[0], 'GO'], ['#2E5BFF', '#B8F1FF', '#0B1033', '#F2F7FF', SET.海报[1], 'NEW'], ['#7A3CFF', '#FFB8EC', '#24103F', '#FFF4FD', SET.海报[2], 'GLOW'], ['#00A67E', '#FFE86B', '#07312B', '#F4FFF4', SET.海报[3], 'GROW']];
function poster(x, y, w, h, v, u) {   // u：这一张从第几拍开始拼
  const [A, B, D, L, zh, en] = PO[v % 4], e = (d, f = 1.1) => ease.spring((u - d) * .9, f, 5.5), k = w / 260; g.save(); g.beginPath(); g.roundRect(x, y, w, h, 12 * k); g.clip(); g.translate(x, y); g.scale(k, k); const hh = h / k; g.fillStyle = L; g.fillRect(0, 0, 260, hh);
  S(() => { const q = e(0); C(lerp(420, 150, q), 130, 96 * (1 + .07 * pulse(u, 3)), LG(80, 40, 220, 220, A, B)); }); for (let i = 0; i < 7; i++) { const q = ease.out(clamp((u - .5 - i * .1) / .7)); R(-20, 170 + i * 15, 300 * q, 9 - i, 0, D); }
  S(() => { const q = e(1); g.translate(lerp(-120, 66, q), 92); g.rotate((1 - q) * 3 + step(u, 2) * .4); for (let i = 0; i < 8; i++) { g.rotate(TAU / 8); R(-7, 8, 14, 32, 7, B); } C(0, 0, 13, A); });
  if (v % 4 === 1 || v % 4 === 3) otter(166, lerp(hh + 80, 176, e(1.4)), 1.05, { wave: .5 + .5 * Math.sin(u * Math.PI), turn: -.5 }); else S(() => { const q = e(1.4); g.translate(176, lerp(hh + 90, 150, q)); g.rotate(.5 - q * .8 + Math.sin(u) * .04); R(-34, -50, 68, 100, 14, D); R(-26, -42, 52, 70, 8, LG(-26, -42, 26, 28, B, A)); C(0, 38, 5, L); });
  R(0, 268, 260, hh - 268, 0, L); [...zh].forEach((c, i) => { const q = e(2 + i * .5); T(c, 20 + 68 * i + 34, lerp(420, 306, q), 68, D, 700, 'center'); }); S(() => { const q = e(3.2); g.globalAlpha = clamp(q); T(en, lerp(330, 242, q), 296, 25, A, 800, 'right'); }); for (let i = 0; i < 2; i++) { const q = ease.out(clamp((u - 3.5 - i * .25) / .6)); R(242 - 66 * q * (i ? .65 : 1), 318 + i * 13, 66 * q * (i ? .65 : 1), 6, 3, i ? '#0000002e' : D); } g.restore();
}
function w06(t) {
  const c = Math.floor((t + 4) / 6), u = t + 4 - c * 6, v = ((c % 4) + 4) % 4; const P = PO[v]; bg(LG(0, 0, W, H, '#F6F4FB', '#E7E4F3')); g.fillStyle = RG(300, 200, 380, P[1] + '99', P[1] + '00'); g.fillRect(0, 0, W, H);
  for (let y = 14; y < H; y += 22) for (let x = 14; x < W; x += 22) C(x, y, 1.1, 'rgba(70,60,120,.16)');
  const X = 178, Y = 20, w = 270, h = 360, drop = ease.back(clamp(u / .5), 1.2); S(() => { g.translate(X + w / 2, Y + h / 2 + 40 * (1 - drop)); g.rotate((1 - drop) * .08); g.scale(.92 + .08 * drop, .92 + .08 * drop); g.translate(-X - w / 2, -Y - h / 2); S(() => { shadow('rgba(50,30,110,.38)', 36, 14); R(X, Y, w, h, 12, '#fff'); }); poster(X, Y, w, h, v, u); });
  // 对齐线 + 选框 + 光标
  const tg = [[210, 60, 210, 200], [192, 50, 110, 120], [276, 96, 150, 170], [194, 294, 150, 76], [352, 300, 84, 60]], n = clamp(Math.floor(u), 0, 4), a = tg[Math.max(0, n - 1)], b = tg[n], q = ease.out(clamp(fr(u) * 2.4)), m = a.map((z, i) => lerp(z, b[i], u > 5 ? 1 : q)); if (u < 5.6) { g.strokeStyle = 'rgba(255,60,150,.75)'; g.lineWidth = 1.5; g.setLineDash([6, 5]); g.beginPath(); g.moveTo(m[0] + m[2] / 2, 0); g.lineTo(m[0] + m[2] / 2, H); g.moveTo(140, m[1]); g.lineTo(490, m[1]); g.stroke(); g.setLineDash([]); R(...m, 3, null, '#4A6BFF', 2.5); for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) R(m[0] + i * m[2] - 5, m[1] + j * m[3] - 5, 10, 10, 3, '#fff', '#4A6BFF', 2.5); }
  S(() => { shadow('rgba(0,0,0,.35)', 8, 3); const cx = m[0] + m[2] + 2, cy = m[1] + m[3] + 2; poly([[cx, cy], [cx + 7, cy + 24], [cx + 12, cy + 14], [cx + 23, cy + 11]], '#1B1B2E', '#fff', 2.5); });
  S(() => { shadow('rgba(60,40,120,.2)', 16, 5); R(26, 46, 92, 308, 24, 'rgba(255,255,255,.9)'); }); [P[0], P[1], P[2], P[3]].forEach((z, i) => { const s = 1 + .22 * hit(u, i, 3); S(() => { g.translate(72, 92 + i * 72); g.scale(s, s); R(-26, -26, 52, 52, 17, z, 'rgba(0,0,0,.08)', 1.5); }); });
  for (let i = 0; i < 3; i++) { const vv = (v + 1 + i) % 4, y = 24 + i * 122 - 0; S(() => { shadow('rgba(60,40,120,.25)', 14, 5); R(508, y, 82, 108, 9, '#fff'); }); poster(508, y, 82, 108, vv, i === 0 ? clamp(u, 0, 8) : 7); if (i === 0) R(504, y - 4, 90, 116, 12, null, '#4A6BFF', 3); }
}
// ───────── 8 声波
function w07(t) {
  bg(LG(0, 0, W, H, '#16082E', '#2A0C4A', '#0E0A2C')); const p = pulse(t, 3); orb(320, 190, 300 + 60 * p, `rgba(255,70,160,${.22 + .25 * p})`); orb(120, 330, 260, 'rgba(60,110,255,.25)'); orb(540, 330, 260, 'rgba(255,150,60,.18)');
  const n = 46, w = 13, x0 = (W - n * w) / 2, amp = (i, q) => { const d = Math.abs(i - (n - 1) / 2) / (n / 2), bt = Math.exp(-fr(q) * 2.1) * (Math.floor(q) % 2 ? .75 : 1), hf = Math.exp(-fr(q * 2 + .5) * 4) * .4; return .06 + .16 * (1 - d * d) * (.4 + .6 * rnd('z', i)) + (1 - d * d) * (bt * (.45 + .55 * rnd('b', i, Math.floor(q))) + .12 * Math.sin(i * .7 + q * 5) ** 2) + d * hf * rnd('h', i, Math.floor(q * 2)) * .9; };
  S(() => { const G = LG(x0, 0, W - x0, 0, '#4FC3FF', '#8B6CFF', '#FF5FA8', '#FFB45C'); shadow('rgba(255,90,190,.75)', 18); g.beginPath(); for (let i = 0; i < n; i++) { const h = Math.min(140, 128 * amp(i, t)); g.roundRect(x0 + i * w + 2, 170 - h, 9, h * 2, 4.5); } g.fillStyle = G; g.fill(); });
  S(() => { g.globalAlpha = .9; for (let k = 0; k < 2; k++) { g.beginPath(); for (let i = 0; i <= 80; i++) { const u = i / 80, e = Math.sin(u * Math.PI) ** 2; g.lineTo(u * W, 170 + Math.sin(u * 14 + t * 3 * (k ? -1 : 1) + k) * e * (22 + 60 * p) * (k ? .7 : 1)); } g.strokeStyle = k ? 'rgba(130,220,255,.65)' : 'rgba(255,255,255,.75)'; g.lineWidth = 2.5; g.stroke(); } });
  R(28, 324, 584, 54, 27, 'rgba(255,255,255,.08)'); C(56, 351, 20 + 3 * p, '#fff'); R(49, 342, 5, 18, 2, '#2A0C4A'); R(58, 342, 5, 18, 2, '#2A0C4A'); const pr = fr((t + 4) / 40); for (let i = 0; i < 74; i++) { const u = i / 74, h = 4 + 15 * rnd('m', i) * (.5 + .5 * Math.sin(i * .35) ** 2); R(92 + i * 6.8, 351 - h, 4, h * 2, 2, u < pr ? LG(92, 0, 590, 0, '#4FC3FF', '#FF5FA8') : 'rgba(255,255,255,.25)'); } S(() => { shadow('#fff', 12); R(92 + 503 * pr, 330, 4, 42, 2, '#fff'); });
}
// ───────── 9 清单
const TODO = [[SET.待办[0], '#FF8A5C'], [SET.待办[1], '#5B7BFF'], [SET.待办[2], '#C56BFF'], [SET.待办[3], '#FF5C8A'], [SET.待办[4], '#18B982'], [SET.待办[5], '#2FA8FF'], [SET.待办[6], '#FFB02E'], [SET.待办[7], '#7A5CFF'], [SET.待办[8], '#FF6B5B'], [SET.待办[9], '#14B8A6'], [SET.待办[10], '#F05CC0'], [SET.待办[11], '#4A8BFF']];
function w08(t) {
  bg(LG(0, 0, W, H, '#EFFFF8', '#DDF7EE', '#D3ECFF')); g.fillStyle = RG(560, 60, 340, 'rgba(90,230,180,.4)', 'rgba(90,230,180,0)'); g.fillRect(0, 0, W, H);
  const cur = Math.floor(t), sc = Math.floor(t) + ease.io(clamp((fr(t) - .45) / .5)), rh = 72;
  for (let i = cur - 4; i < cur + 6; i++) { const y = 164 + (i - sc) * rh; if (y < -70 || y > 420) continue; const [s, c] = TODO[((i % 12) + 12) % 12], d = i < cur ? 1 : i === cur ? clamp(fr(t) / .3) : 0, act = i === cur ? 1 - ss(.6, 1, fr(t)) : i === cur + 1 ? ss(.6, 1, fr(t)) : 0; S(() => { shadow(act ? 'rgba(20,150,110,.32)' : 'rgba(30,110,110,.12)', 12 + 18 * act, 5); R(26 - 6 * act, y, 400 + 12 * act, 60, 20, i < cur ? 'rgba(255,255,255,.62)' : '#fff'); }); const k = ease.back(d, 2.4), pop = i === cur ? hit(t, cur, 4) : 0; C(64, y + 30, 16, null, d ? '#12B981' : '#C6D8D8', 3); if (d) { C(64, y + 30, 17.5 * k, '#12B981'); tick(64, y + 30, 15, clamp(d * 1.4 - .3), '#fff', 4); } if (pop > .1) C(64, y + 30, 18 + 26 * (1 - pop), null, `rgba(18,185,129,${pop * .6})`, 4); T(s, 98, y + 31, 23, d ? '#8FB0AC' : '#12302E', 700); g.font = `700 23px ${SANS}`; const w = g.measureText(s).width; if (d) R(98, y + 29, w * ease.out(d), 3, 1.5, '#8FB0AC'); R(352, y + 20, 54, 20, 10, c + (d ? '55' : 'ff')); }
  const pr = clamp((sc + 6) / 42); S(() => { shadow('rgba(30,120,110,.22)', 26, 8); R(456, 60, 158, 280, 28, 'rgba(255,255,255,.86)'); }); g.lineCap = 'round'; C(535, 146, 50, null, '#DDEFEA', 15); S(() => { shadow('rgba(18,185,129,.55)', 14); g.beginPath(); g.arc(535, 146, 50, -Math.PI / 2, -Math.PI / 2 + TAU * pr); g.strokeStyle = LG(485, 96, 585, 196, '#2FE0A0', '#1FA8FF'); g.lineWidth = 15; g.stroke(); }); T(Math.round(pr * 100) + '%', 535, 147, 27, '#12302E', 800, 'center');
  for (let i = 0; i < 7; i++) { const h = 14 + 52 * clamp(.2 + .8 * rnd('wk', i) + (i === 6 ? .25 * pulse(t) : 0)); R(478 + i * 17, 312 - h, 11, h, 5.5, i === 6 ? '#12B981' : '#BFE8DA'); }
}
// ───────── 10 节点流程
const ND = [[88, 90, '#5DC8FF', 0], [88, 210, '#FFB45C', 0], [88, 322, '#FF6FA5', 1], [264, 140, '#8B7CFF', 1], [264, 288, '#4BE3A6', 2], [430, 82, '#FF8A5C', 3], [430, 212, '#6F8BFF', 3], [430, 330, '#F06BE0', 4], [566, 160, '#FFE06B', 5], [566, 290, '#5DE6E0', 6]], ED = [[0, 3], [1, 3], [1, 4], [2, 4], [3, 5], [3, 6], [4, 6], [4, 7], [5, 8], [6, 8], [6, 9], [7, 9]];
const icon = (k, c) => { g.strokeStyle = g.fillStyle = c; g.lineWidth = 3.4; g.lineCap = g.lineJoin = 'round'; g.beginPath(); switch (k % 5) { case 0: g.roundRect(-11, -9, 22, 18, 4); g.moveTo(-9, 6); g.lineTo(-2, -1); g.lineTo(3, 4); g.lineTo(9, -2); g.stroke(); break; case 1: g.moveTo(-10, -7); g.lineTo(10, -7); g.moveTo(-10, 0); g.lineTo(6, 0); g.moveTo(-10, 7); g.lineTo(9, 7); g.stroke(); break; case 2: for (const [x, h] of [[-9, 5], [-3, 10], [3, 7], [9, 4]]) { g.moveTo(x, -h); g.lineTo(x, h); } g.stroke(); break; case 3: for (let i = 0; i < 8; i++) { const r = i % 2 ? 4.5 : 12, a = i / 8 * TAU - Math.PI / 2; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } g.closePath(); g.fill(); break; default: g.moveTo(-6, -9); g.lineTo(9, 0); g.lineTo(-6, 9); g.closePath(); g.fill(); } };
function w09(t) {
  bg(LG(0, 0, W, H, '#0C1424', '#101B33', '#0A1420')); orb(264, 200, 280, 'rgba(110,90,255,.22)'); orb(560, 230, 240, 'rgba(60,220,200,.16)'); for (let y = 12; y < H; y += 24) for (let x = 12; x < W; x += 24) C(x, y, 1.2, 'rgba(160,190,255,.16)');
  const ap = i => ease.spring((t + 3.6 - ND[i][3]) * 1.1, 1.2, 5.5), pos = i => [ND[i][0], ND[i][1] + Math.sin(t * .5 + i) * 4], bz = (A, B, u) => { const m = (A[0] + B[0]) / 2, v = 1 - u; return [v ** 3 * A[0] + 3 * v * v * u * m + 3 * v * u * u * m + u ** 3 * B[0], v ** 3 * A[1] + 3 * v * v * u * A[1] + 3 * v * u * u * B[1] + u ** 3 * B[1]]; };
  ED.forEach(([a, b], i) => { const A = pos(a), B = pos(b), q = ease.io(clamp((t + 3.6 - ND[b][3]) / 1)); if (q <= 0) return; S(() => { g.beginPath(); for (let k = 0; k <= 24; k++) g.lineTo(...bz(A, B, k / 24 * q)); g.strokeStyle = LG(A[0], A[1], B[0], B[1] + .1, ND[a][2], ND[b][2]); g.globalAlpha = .5; g.lineWidth = 3.5; g.stroke(); }); if (q >= 1) for (let k = 0; k < 2; k++) { const u = fr((t + a * .5) / 2 + k / 2), e = ease.io(u); for (let z = 6; z >= 0; z--) { const p = bz(A, B, clamp(e - z * .018)); g.globalAlpha = (1 - z / 7) * .8; C(...p, 6 - z * .6, z ? ND[a][2] : '#fff'); } g.globalAlpha = 1; orb(...bz(A, B, e), 26, ND[a][2] + '88'); } });
  ND.forEach(([, , c, k], i) => { const s = ap(i); if (s <= .01) return; const [x, y] = pos(i), f = Math.exp(-fr((t - i * .5) / 2) * 2 * 2.5); S(() => { g.translate(x, y); g.scale(s * (1 + .09 * f), s * (1 + .09 * f)); shadow(c, 14 + 30 * f); R(-33, -29, 66, 58, 19, LG(-33, -29, 33, 29, mix('#24304F', c.slice(0, 7), .2 + .5 * f), '#18223C'), c, 2.5); g.shadowBlur = 0; g.scale(1.25, 1.25); icon(i * 2 + 1, mix(c, '#ffffff', .25 + .7 * f)); }); });
}
// ───────── 11 日历
const CC = ['#5B7BFF', '#FF7A9C', '#FFB02E', '#22C08B', '#A06BFF', '#2FB4FF'];
function w10(t) {
  bg('#FFFFFF'); g.fillStyle = LG(0, 0, W, H, '#FFF6F0', '#FFFFFF', '#F0F2FF'); g.fillRect(0, 0, W, H); const L = 8, tt = t + 5, w = Math.floor(tt / L), sl = ease.io(clamp((fr(tt / L) * L - 7) / 1)), cw = 82, x0 = 40, y0 = 78, rh = 44;
  S(() => { g.beginPath(); g.rect(0, 0, W, H); g.clip(); for (const [k, off] of [[w, -sl * W], [w + 1, (1 - sl) * W]]) { if (off >= W) continue; const u = k === w ? tt - w * L : tt - (w + 1) * L; const td = Math.floor(clamp(u, 0, 6.99)); for (let d = 0; d < 7; d++) { const X = x0 + d * cw + off; if (d === td && k === w) R(X - 4, 12, cw - 6, 400, 18, 'rgba(91,123,255,.09)'); T('一二三四五六日'[d], X + 34, 26, 14, d > 4 ? '#FF8AA5' : '#98A0BC', 700, 'center'); const n = ((k + 2) * 7 + d) % 30 + 1; if (d === td && k === w) C(X + 34, 52, 17, '#5B7BFF'); T(String(n), X + 34, 53, 19, d === td && k === w ? '#fff' : '#1D2340', 700, 'center'); } for (let r = 0; r < 8; r++) { g.fillStyle = 'rgba(60,70,130,.08)'; g.fillRect(x0 + off, y0 + r * rh, cw * 7 - 14, 1.5); }
    let id = 0; const ev = []; for (let d = 0; d < 7; d++) { let r = Math.floor(rnd('r', k, d) * 2) * .5; while (r < 6.6) { const h = [1, 1.5, 2, 2.5][Math.floor(rnd('h', k, d, r) * 4)]; if (r + h > 7.2) break; ev.push([d, r, h, id++]); r += h + (rnd('g', k, d, r) < .35 ? .5 : 0); } } ev.sort((a, b) => rnd('o', k, a[3]) - rnd('o', k, b[3])); ev.forEach(([d, r, h, n], j) => { const at = Math.floor(j / ev.length * 24) / 4, e = clamp((u - at) / .5); if (e <= 0) return; const s = ease.back(e, 2.2), X = x0 + d * cw + off, Y = y0 + r * rh, c = CC[Math.floor(rnd('c', k, n) * 6)], f = hit(u, at, 2.2); S(() => { g.translate(X + 34, Y + h * rh / 2); g.scale(s, s); if (f > .05) shadow(c, 26 * f); const ww = 72, hh = h * rh - 5; R(-ww / 2, -hh / 2, ww, hh, 12, LG(0, -hh / 2, 0, hh / 2, mix(c, '#ffffff', .18), c)); g.shadowBlur = 0; R(-ww / 2 + 10, -hh / 2 + 12, 40, 6, 3, 'rgba(255,255,255,.95)'); if (h > 1) R(-ww / 2 + 10, -hh / 2 + 24, 26, 5, 2.5, 'rgba(255,255,255,.6)'); if (h > 1.6) { C(-ww / 2 + 17, hh / 2 - 16, 7, 'rgba(255,255,255,.9)'); C(-ww / 2 + 27, hh / 2 - 16, 7, 'rgba(255,255,255,.55)'); } }); }); } });
  const ny = y0 + 40 + fr(tt / L) * 250; S(() => { shadow('rgba(255,70,90,.6)', 10); R(30, ny, 580, 3, 1.5, '#FF4D67'); C(30, ny + 1.5, 7, '#FF4D67'); });
}
// ───────── 12 相册归类
const NP = 18, ORD = [...Array(NP).keys()].sort((a, b) => rnd('pile', a) - rnd('pile', b));
const LAY = [ i => { const v = i % 6, k = Math.floor(i / 6); return [24 + v * 100, 26 + k * 119, 92, 110]; },   // 按颜色排成六列
  i => { const G = i % 3, k = Math.floor(i / 3), x = 24 + G * 201; return k === 0 ? [x, 26, 190, 160] : k === 1 ? [x, 194, 91, 86] : k === 2 ? [x + 99, 194, 91, 86] : k === 3 ? [x, 288, 59, 86] : k === 4 ? [x + 66, 288, 58, 86] : [x + 131, 288, 59, 86]; },
  i => { const R0 = [[0, 0, 2, 2], [2, 0, 1, 1], [3, 0, 1, 2], [4, 0, 2, 1], [2, 1, 1, 1], [4, 1, 1, 1], [5, 1, 1, 2], [0, 2, 1, 1], [1, 2, 2, 1], [3, 2, 1, 1], [4, 2, 1, 1], [0, 3, 1, 1], [1, 3, 1, 1], [2, 3, 1, 1], [3, 3, 1, 1], [4, 3, 2, 1], [0, 3, 1, 1], [1, 3, 1, 1]][i]; return [24 + R0[0] * 100, 24 + R0[1] * 89, R0[2] * 100 - 8, R0[3] * 89 - 8]; } ];
function w11(t) {
  bg(LG(0, 0, W, H, '#1B1530', '#2A1B3E', '#152238')); orb(100, 60, 300, 'rgba(255,120,120,.2)'); orb(560, 360, 320, 'rgba(70,150,255,.22)');
  const st = Math.floor((t - 6) / 8), it = [];
  for (let i = 0; i < NP; i++) { const o = ORD.indexOf(i), t0 = -3 + o * .5; let A, B, q, spin = 0;
    const pile = [230 + (rnd('px', i) - .5) * 260, 120 + (rnd('py', i) - .5) * 130, 180, 140, (rnd('pr', i) - .5) * .9];
    if (t < 8) { A = pile; B = [...LAY[0](i), 0]; q = ease.io(clamp((t - t0) / 1)); } else { const s = Math.floor((t - 8) / 6), u = t - 8 - s * 6; A = [...LAY[s % 3](i), 0]; B = [...LAY[(s + 1) % 3](i), 0]; q = ease.io(clamp((u - i * .16) / 1.1)); spin = Math.sin(q * Math.PI) * .25 * (i % 2 ? 1 : -1); }
    const m = A.map((v, k) => lerp(v, B[k], q)), arc = Math.sin(q * Math.PI); m[4] += spin; it.push([i, m, arc, q, t < 8 ? hit(t, t0 + 1, 2.5) : 0]); }
  it.sort((a, b) => (a[2] > .02) - (b[2] > .02) || (t < 8 ? b[3] - a[3] || ORD.indexOf(b[0]) - ORD.indexOf(a[0]) : a[0] - b[0]));
  const nd = it.filter(z => z[3] < .01 && t < 8); for (let k = 0; k < 18 && t < 8; k++) { const [x, y, w, h] = LAY[0](k); R(x, y, w, h, 14, 'rgba(255,255,255,.05)', 'rgba(255,255,255,.12)', 1.5); }
  const seq = t < 8 ? [...it.filter(z => z[3] >= 1), ...nd, ...it.filter(z => z[3] > 0.01 && z[3] < 1), ...it.filter(z => z[3] > 0 && z[3] <= .01)] : it;
  for (const [i, [x, y, w, h, r], arc, , f] of seq) S(() => { g.translate(x + w / 2, y + h / 2 - arc * 24); g.rotate(r); const s = 1 + arc * .12 + f * .05; g.scale(s, s); shadow(f > .05 ? `rgba(255,255,255,${f * .8})` : 'rgba(0,0,0,.5)', f > .05 ? 24 : 12 + arc * 22, f > .05 ? 0 : 5 + arc * 12); R(-w / 2, -h / 2, w, h, 14, '#fff'); g.shadowColor = 'transparent'; cover(thumb(i), -w / 2 + 2.5, -h / 2 + 2.5, w - 5, h - 5, 12); });
  if (t >= 6) { const k = fr(t / 4) * 900 - 130; S(() => { g.globalCompositeOperation = 'lighter'; g.fillStyle = LG(k, 0, k + 130, 40, 'rgba(255,255,255,0)', 'rgba(255,255,255,.16)', 'rgba(255,255,255,0)'); g.fillRect(0, 0, W, H); }); }
}
const WIN = [w00, w01, w02, w03, w04, w05, w06, w07, w08, w09, w10, w11];
const tl = TL, beat = makeBeat(tl), Q0 = beat.q(24, 1), F0 = beat.frame(24, 1) - 2;
await Promise.all([...[500, 700].map(w => document.fonts.load(`${w} 20px "Noto Sans SC"`, TODO.map(a => a[0]).join('') + PO.map(a => a[4]).join('') + '一二三四五六日通过运行今天轻每拍推扇窗')), document.fonts.load(`500 20px "JetBrains Mono"`, 'const')]);
window.meta = { F0, N: Math.ceil((beat.total - F0) / 2) };
window.draw = (w, k) => { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.setLineDash([]); g.lineCap = g.lineJoin = 'round'; WIN[w](beat.at(F0 + 2 * k) - Q0); return cv.toDataURL('image/png').slice(22); };
window.ready = true;
