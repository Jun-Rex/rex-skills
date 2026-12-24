// 导演：第 16 到 80 拍的网页画面。拍点全从 timeline.json 取名字，改 bpm 或挪拍点，镜头和动作自己跟着走。
import { T, rnd, clamp, lerp, ss, ease, hit } from '/util.mjs'; import { D } from '/doors.mjs'; import { runPose, LEAP, WAVE, REST, mix } from '/otter.mjs'; import { makeBeat } from '/beat.mjs';
import * as W1 from '/w1.mjs'; import * as W2 from '/w2.mjs'; import * as W3 from '/w3.mjs'; import * as W4 from '/w4.mjs'; import * as W6 from '/w6.mjs'; import { makeCrt } from '/crt.mjs';
export const TL = await (await fetch('/timeline.json')).json(), BT = makeBeat(TL), EV = BT.ev;
const M45 = await import('/director45.mjs');
const Q = { 穿屏: EV['s2.穿屏'], 图: EV['s2.握手'] + 2, 起跳: EV['s2.起跳'], 网吧: EV['s3.穿窗'], J: [1, 2, 3, 4, 5, 6].map(i => EV['s3.跳' + i]), 大跳: EV['s3.大跳'], 博客: EV['s4.穿窗'], 玻璃: EV['s5.玻璃'], 停: EV['s6.急停'], 出: EV['s7.出屏'] };
[Q.穿屏, Q.网吧, Q.博客, Q.玻璃, Q.停, 1e9].forEach((q, i) => D[i].q = q);
const mods = { 1: [W1, 'pixel'], 2: [W2, 'low'], 3: [W3, 'gloss'], 4: [W4, 'flat'], 5: [W6, null] };
const PI = Math.PI, L3 = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));
// 关键帧：单调三次插值，过门那一拍一定准
const spline = K => { const n = K.length, d = K[0][1].length; const tan = K.map((k, i) => Array.from({ length: d }, (_, j) => { if (i === 0 || i === n - 1) return 0; const a = (k[1][j] - K[i - 1][1][j]) / (k[0] - K[i - 1][0]), b = (K[i + 1][1][j] - k[1][j]) / (K[i + 1][0] - k[0]); return a * b <= 0 ? 0 : 3 * a * b / (Math.max(a, b, -a, -b) * Math.sign(a) + 2 * Math.min(Math.abs(a), Math.abs(b)) * Math.sign(a) || 1); })); return b => { if (b <= K[0][0]) return K[0][1].slice(); if (b >= K[n - 1][0]) return K[n - 1][1].slice(); let i = 0; while (b > K[i + 1][0]) i++; const h = K[i + 1][0] - K[i][0], t = (b - K[i][0]) / h, t2 = t * t, t3 = t2 * t; return K[i][1].map((v, j) => (2 * t3 - 3 * t2 + 1) * v + (t3 - 2 * t2 + t) * h * tan[i][j] + (3 * t2 - 2 * t3) * K[i + 1][1][j] + (t3 - t2) * h * tan[i + 1][j]); }; };
// [拍, [x,y,z, 看x,看y,看z, 侧倾, 视角]]，写成「离某个拍点多少拍」
const A = Q.穿屏, G = Q.网吧, J = Q.J, Bg = Q.大跳, H = Q.博客;
const CAM = spline([
  [A, [0, 1.5, 12, .1, 1.15, 6, 0, 62]], [A + 1.6, [-.9, 1.62, 10.2, .3, 1.05, 4, -.05, 58]], [A + 4, [-1.9, 1.5, 6.6, .3, 1.0, 1, -.06, 54]], [A + 7, [-2.1, 1.35, 2.3, .4, 1.15, -4, .03, 53]], [A + 10, [1.7, 1.45, -2.0, -.2, 1.2, -8, .06, 54]], [A + 12.4, [.6, 1.75, -6.2, .2, 1.6, -13, .01, 55]], [Q.起跳, [-2.5, 1.9, -9.6, .3, 1.7, -14.6, .04, 53]], [G - .75, [-2.9, 2.35, -12.3, .45, 2.2, -16, .06, 55]], [G, [.15, 2.75, -15.4, .2, 2.0, -21, -.05, 68]],
  [J[0] - .3, [.9, 2.5, -16.2, -1.4, 2.0, -21, -.07, 62]], [J[1] - .3, [-.6, 2.45, -16.6, 1.4, 2.0, -21, .07, 60]], [J[2] - .3, [.7, 2.35, -18.4, -1.3, 2.0, -24, -.07, 60]], [J[3] - .3, [-.6, 2.4, -19.3, 1.3, 2.0, -24, .07, 59]], [J[4] - .3, [.7, 2.35, -21.2, -1.3, 2.0, -27, -.07, 59]], [J[5] - .3, [-.6, 2.35, -23.4, 1.2, 2.1, -30, .06, 57]], [Bg, [-1.8, 2.2, -27.0, .3, 2.1, -32, .03, 53]], [H - .75, [-2.5, 2.4, -29.4, .1, 2.35, -32.4, .05, 54]], [H, [0, 2.5, -32, .1, 2.1, -38, 0, 70]],
]);
// ---- 小水獭的戏 ----
const hop = (t, A, B, h, y0, o = {}) => { // 一拍一跳：蓄力、腾空、落地压扁
  t = clamp(t); const a = .16, u = clamp((t - a) / (1 - a)); const air = u > 0 && u < 1, p = L3(A, B, u); p[1] += h * 4 * u * (1 - u); const cr = Math.sin(clamp(t / a) * PI) * .22, st = air ? .16 * Math.sin(PI * u) * (u < .5 ? 1 : .4) : 0; const base = { ...REST, aLo: lerp(.4, 2.2, Math.sin(PI * u)), aRo: lerp(.4, 2.3, Math.sin(PI * u)), aLl: 1 + .25 * Math.sin(PI * u), aRl: 1 + .25 * Math.sin(PI * u), lL: .9 * Math.sin(PI * u), lR: -.6 * Math.sin(PI * u), lean: .22 * Math.cos(PI * u) * (air ? 1 : .4), tp: .5 * Math.sin(PI * u), sq: 1 - cr + st, mouth: .8, ...o }; return { pose: base, pos: p, yaw: y0 }; };
const leap = (t, A, B, h, yaw, slow = .5) => { t = clamp(t); const p = L3(A, B, t); p[1] += h * 4 * t * (1 - t); const pose = mix({ ...REST, sq: .82, lean: .3, aLs: .9, aRs: .9 }, LEAP, ss(0, .22, t)); const q = mix(pose, { ...REST, lean: .1, lL: .8, lR: .5, aLo: 1.6, aRo: 1.6, sq: 1.02, mouth: .8 }, ss(.72, 1, t)); return { pose: q, pos: p, yaw }; };
const slowmo = (t, c, k) => { const w = .16; return t - (1 - k) * w * (Math.tanh((t - c) / w) + Math.tanh(c / w)) * .5 * 1; }; // 过门时放慢
const Z0 = 8.7, Z1 = -11.9, rz = b => lerp(Z0, Z1, (b - A) / (Q.起跳 - A)), S2 = 1.25; // 加载条上：匀速跑，半拍一步
const on = (q, j) => [q * 2.66, 2.30, -17.4 - j * 2.55 - .12]; const T6 = [on(-1, 1), on(1, 1), on(-1, 2), on(1, 2), on(-1, 3), on(1, 4)];
const jump = (t, a, c, h, y0, y1, o) => { const u = clamp((t - .2) / .8), r = hop(clamp(.16 + (t - .2) / .8 * .84, 0, 1), a, c, h, 0, o); if (t < .2) { const k = t / .2; r.pos = a.slice(); r.pose = { ...REST, sq: 1 - .24 * Math.sin(k * PI) , lean: .2 * k, aLs: .9 * k, aRs: .9 * k, aLo: .6, aRo: .6, hy: o.hy ? o.hy * k : 0, mouth: .8, happy: k < .6 ? 1 : 0 }; } r.yaw = lerp(y0, y1, ease.io(clamp(u * 1.3))) ; r.o = { scale: 1.12 }; return r; };
const SEG = [
  [A - 9, Q.起跳, (t, b) => { const l1 = ss(A + 2.0, A + 2.8, b) * (1 - ss(A + 7.6, A + 8.2, b)), l2 = ss(A + 9.0, A + 9.6, b) * (1 - ss(A + 12.4, A + 13.2, b)), k = l1 - l2, r = runPose(b - A), up = ss(A + 4.6, A + 5, b) * (1 - ss(A + 6.6, A + 7, b)); return { pose: { ...r, hy: r.hy + .95 * k, hr: -.12 * k, happy: up, mouth: .8, aRo: lerp(r.aRo, 2.3 + .3 * Math.sin(b * PI * 2), up), aRl: 1 + .4 * up }, pos: [lerp(.35, .05, ss(A, A + 3, b)) + .12 * Math.sin((b - A) * .8), .21, rz(b)], yaw: PI + .10 + .98 * k, o: { scale: S2 } }; }],
  [Q.起跳, Q.起跳 + .5, t => ({ pose: { ...REST, lean: lerp(-.32, .25, ss(.3, .9, t)), hp: .2 * (1 - t), sq: 1 - .26 * Math.sin(t * PI), aLs: lerp(-1.4, 1.0, t), aRs: lerp(-1.4, 1.0, t), aLo: .7, aRo: .7, lL: .5 * (1 - t), lR: .35 * (1 - t), hy: -.7 * Math.sin(t * PI), mouth: .4, tp: .4 }, pos: [.05, .21, Z1 - .75 * ease.out(t)], yaw: PI + .05, o: { scale: S2 } })], // 刹一下
  [Q.起跳 + .5, G + .3, t => ({ ...leap(slowmo(t, .50, .4), [.05, .21, Z1 - .75], [0, 0, -18.6], 1.95, PI + .12), o: { scale: lerp(S2, 1.12, t) } })],
  [G + .3, J[0], t => jump(t, [0, 0, -18.6], T6[0], .7, PI + .12, 2 * PI + .75, { hy: .2 })],
  ...J.slice(0, 5).map((q, i) => { const s = i % 2 ? -1 : 1; return [q, J[i + 1], t => jump(t, T6[i], T6[i + 1], .78, .75 * s, -.75 * s, { hy: .15 * s, aRl: 1.4, aLl: 1.4, happy: 0, mouth: 1 })]; }),
  [J[5], Bg - .7, t => jump(t, T6[5], [.5, 0, -28.4], .9, -.75, -PI, { hy: -.3 })],
  [Bg - .7, Bg, (t, b) => ({ pose: runPose((b - Bg) * 1), pos: [lerp(.5, .2, t), 0, lerp(-28.4, -29.5, t)], yaw: PI, o: { scale: 1.12 } })],
  [Bg, H + .2, t => ({ ...leap(slowmo(t, .47, .4), [.2, 0, -29.5], [0, 0, -34.6], 1.75, PI + .05), o: { scale: lerp(1.12, 1, t) } })],
];
const pick = (S, b) => { for (const [a, c, f] of S) if (b >= a - 1e-6 && b < c - 1e-6) return f((b - a) / (c - a), b); return null; };
const TRK = spline([[A, [.1]], [A + 3, [.42]], [Q.起跳, [.45]], [G, [.15]], [J[0] - .4, [.6]], [J[5], [.6]], [Bg + .6, [.42]], [H, [.1]]]);
const YR = TL.设置.年份;
const label = (x, W, H, st) => { const k = H / 1080, w = st.w, y = YR[w], X = 72 * k, Y = H - 78 * k; x.save(); x.textBaseline = 'alphabetic'; x.textAlign = 'left';
  if (w === 0) { const s = 6 * k; const S = { 0: 119, 1: 36, 2: 93, 3: 109, 4: 46, 5: 107, 6: 123, 7: 37, 8: 127, 9: 111 }; [...y].forEach((c, i) => { const n = S[c], a = X + i * 46 * k, t = Y - 58 * k, h = 26 * k, u = 30 * k; [[0, 0, u, s], [0, 0, s, h], [u - s, 0, s, h], [0, h, u, s], [0, h + s, s, h], [u - s, h + s, s, h], [0, h * 2 + s, u, s]].forEach((q, j) => { x.fillStyle = n >> j & 1 ? '#7dff9a' : 'rgba(125,255,154,.10)'; x.shadowColor = '#3aff6a'; x.shadowBlur = n >> j & 1 ? 12 * k : 0; x.fillRect(a + q[0], t + q[1], q[2], q[3]); }); }); }
  else if (w === 1) { x.imageSmoothingEnabled = false; x.font = `${Math.round(42 * k)}px PS`; x.fillStyle = '#0b0d14'; x.fillText(y, X + 6 * k, Y + 6 * k); x.fillStyle = '#ffd23a'; x.fillText(y, X, Y); }
  else if (w === 2) { x.font = `italic 900 ${64 * k}px "Liberation Sans"`; x.lineWidth = 12 * k; x.lineJoin = 'miter'; x.strokeStyle = '#14122e'; x.strokeText(y, X, Y); const g = x.createLinearGradient(0, Y - 48 * k, 0, Y); g.addColorStop(0, '#fff6b0'); g.addColorStop(.5, '#ffb02a'); g.addColorStop(.51, '#e8481a'); g.addColorStop(1, '#ffd23a'); x.fillStyle = g; x.fillText(y, X, Y); }
  else if (w === 3) { x.font = `600 ${70 * k}px FR`; x.lineWidth = 12 * k; x.lineJoin = 'round'; x.strokeStyle = '#fff'; x.shadowColor = 'rgba(0,60,140,.5)'; x.shadowBlur = 14 * k; x.shadowOffsetY = 4 * k; x.strokeText(y, X, Y); x.shadowBlur = 0; x.shadowOffsetY = 0; const g = x.createLinearGradient(0, Y - 52 * k, 0, Y); g.addColorStop(0, '#9ae4ff'); g.addColorStop(.5, '#1a9af0'); g.addColorStop(.51, '#0a6ad0'); g.addColorStop(1, '#4ac8ff'); x.fillStyle = g; x.fillText(y, X, Y); }
  else if (w === 4) { const tw = 178 * k; x.fillStyle = '#25306B'; x.beginPath(); x.roundRect(X - 8 * k, Y - 60 * k, tw, 76 * k, 38 * k); x.fill(); x.font = `800 ${50 * k}px NS`; x.fillStyle = '#fff'; x.textAlign = 'center'; x.fillText(y, X - 8 * k + tw / 2, Y - 4 * k); }
  else { x.font = `500 ${46 * k}px "Inter Display", Inter`; x.fillStyle = w === 5 ? '#7d8bab' : '#fff';  x.fillText(y, X, Y); } x.restore(); };
const HF = .5 / TL.fps * TL.bpm / 60 + 1e-4; // 半帧合多少拍：拍点落在两帧中间时，归给最近的那一帧
const VOID = { p: [0, 1.6, -61.01], t: [0, 1.6, -70], roll: 0, fov: 40 }; // 急停以后镜头钉死
export function state(b) {
  let w = 1; for (const [i, d] of D.entries()) if (b >= d.q - HF) w = i + 1; const st = { b, w, label, load: undefined, chars: { 5: null } };
  if (b >= Q.停 - HF) { st.w = 5; st.cam = VOID; st.run = null; st.chars = { 4: null, 5: null }; st.cur = ((b + HF) % 1) < .5 ? 1 : 0; st.bulge = clamp((b - (Q.出 - .5)) / .5) ** 1.5; return st; }
  const late = b >= H - HF && M45.CAM45, c = late ? (typeof M45.CAM45 === 'function' ? M45.CAM45 : (state.c45 ??= spline(M45.CAM45)))(b) : CAM(b); st.cam = { p: c.slice(0, 3), t: c.slice(3, 6), roll: c[6], fov: c[7] };
  let r = late && M45.SEG45 ? pick(M45.SEG45, b) : pick(SEG, b);
  if (b < Q.起跳) { const per = 60 / BT.bpm * 12, f = Math.floor(b * per + 1e-4) / per, q = pick(SEG, f); if (r && q) r.pose = q.pose; } // 像素年代的动作一秒只有十二格
  st.run = r; st.cur = ((b + HF) % 1) < .5 ? 1 : 0;
  if (!late) { const k = [...J, G + .3].reduce((a, q) => a + hit(b, q, 6), 0); st.cam.p[1] -= .08 * k * Math.cos((b * 9) % 6.28); const trk = TRK(b)[0]; if (r) { const sc = r.o?.scale || 1; st.cam.t = L3(st.cam.t, [r.pos[0], r.pos[1] + .62 * sc, r.pos[2]], trk); } if (b < G) { st.crt = 1; } st.suck = 0; st.phone = 0; }
  else if (M45.extra45) M45.extra45(b, st);
  return st;
}
export async function build(E, only) {
  E.bpm = BT.bpm; for (const i in mods) if (!only.length || only.includes(+i)) { const w = mods[i][0].make(E, EV); if (+i === 1) { w.pal = W1.PAL.map(h => { const c = new T.Color(h).convertLinearToSRGB(); return new T.Vector3(c.r, c.g, c.b); }); w.crt = 1; w.oh = .034; } E.add(+i, w, mods[i][1]); }
  let crt; const still = b => ({ ...state(b), label: null }); return { E, state, BT, Q, go: (k, b, sub) => { if (k === 'crt') { crt ??= makeCrt(E, state, EV); return crt(b); } E.frame(k === 'big' ? (() => ({ ...still(Q.出 - 1), cur: 1, bulge: 0 })) : state, b, sub || 1); } };
}
