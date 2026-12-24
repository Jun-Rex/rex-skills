// 第 4、5 段（13.1–19.3，也就是 48–74 拍）的镜头、小水獭和世界参数。拍点和 timeline.json 的「点」一一对应，改那边这里跟着改。
import { rnd, clamp, lerp, ss, ease, hit } from '/beat.mjs'; import { runPose, LEAP, REST, mix } from '/otter.mjs';
const q = (bar, beat) => (bar - 1) * 4 + beat - 1, PI = Math.PI, L3 = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));
export const Q = { 穿窗: q(13, 1), 弹窗: q(13, 2), 加速: q(15, 1), 溢出: q(16, 1), 收: q(16, 3), 玻璃: q(17, 1), 滑: [q(17, 3), q(18, 1), q(18, 2), q(18, 3), q(18, 4), q(19, 1)], 急停: q(19, 3) };
const spline = K => { const n = K.length, d = K[0][1].length, tan = K.map((k, i) => Array.from({ length: d }, (_, j) => { if (i === 0 || i === n - 1) return 0; const a = (k[1][j] - K[i - 1][1][j]) / (k[0] - K[i - 1][0]), b = (K[i + 1][1][j] - k[1][j]) / (K[i + 1][0] - k[0]); return a * b <= 0 ? 0 : 2 * a * b / (a + b); })); return b => { if (b <= K[0][0]) return K[0][1].slice(); if (b >= K[n - 1][0]) return K[n - 1][1].slice(); let i = 0; while (b > K[i + 1][0]) i++; const h = K[i + 1][0] - K[i][0], t = (b - K[i][0]) / h, t2 = t * t, t3 = t2 * t; return K[i][1].map((v, j) => (2 * t3 - 3 * t2 + 1) * v + (t3 - 2 * t2 + t) * h * tan[i][j] + (3 * t2 - 2 * t3) * K[i + 1][1][j] + (t3 - t2) * h * tan[i + 1][j]); }; };
// [拍, [x,y,z, 看x,看y,看z, 侧倾, 视角]]，看点已经跟着小水獭走，不用再叠跟随
export const CAM45 = [
  [48, [0, 2.4, -32, .05, 1.9, -38, 0, 70]], [48.8, [.5, 1.9, -32.9, .05, 1.25, -37.2, -.05, 62]], [50, [-1.0, 1.6, -33.6, .25, 1.35, -38, .06, 58]], [52, [1.2, 1.2, -34.3, -.15, 1.65, -38.8, -.08, 60]], [54, [-.4, 1.35, -34.9, .1, 1.05, -38.6, .03, 50]],
  [56, [-1.4, 2.2, -35.3, .35, 1.35, -40, .09, 62]], [58, [1.3, 1.7, -35.9, -.15, 1.55, -41, -.09, 64]], [60, [-.2, 1.5, -36.3, .05, 1.75, -42, .02, 66]], [62, [.1, 1.8, -36.5, 0, 1.95, -45, 0, 62]], [62.9, [-.1, 1.95, -35.7, 0, 1.95, -45, .05, 54]], [63.3, [.05, 1.95, -36.1, 0, 1.95, -45, 0, 54]], [63.82, [.02, 1.95, -42.7, .02, 1.85, -48, 0, 66]], [64, [0, 1.95, -45, .05, 1.6, -51, 0, 74]], [64.2, [-.15, 1.95, -45.35, .08, 1.5, -51.1, .01, 71]],
  [65, [-1.0, 1.95, -45.9, .15, 1.3, -51.5, .07, 60]], [66, [.2, 1.8, -46.3, .1, 1.25, -52, -.02, 58]], [68, [1.0, 1.7, -47.2, -.1, 1.3, -53, -.07, 62]], [69, [-.9, 1.6, -48.0, .1, 1.3, -54, .07, 64]], [70, [.8, 1.65, -49, 0, 1.35, -55.5, -.06, 68]], [71, [-.6, 1.6, -50.2, 0, 1.45, -57, .05, 72]], [72, [.3, 1.6, -51.6, 0, 1.55, -59, -.03, 78]], [73, [0, 1.62, -54.4, 0, 1.6, -63, .02, 86]], [74, [0, 1.66, -61, 0, 1.62, -70, 0, 88]],
];
export const cam45 = spline(CAM45); export const TRK45 = [[48, [0]], [74, [0]]];
// 窗口朝镜头涌过来的路程（米）：越来越快，62 拍停住往里吸
export const S4 = b => { const k = Math.min(b, Q.收) - 48; return k < 0 ? .9 * k : .9 * k + .085 * k * k; };
// 信息流的路程：每滑一次猛冲一截，一次比一次大；72 拍后一路飞上去
const A = [3.2, 4.4, 5.6, 7.4, 9.5, 13];
export const S5 = b => { const k = b - 64; let f = k * .7; Q.滑.forEach((p, i) => { if (b > p) f += A[i] * (1 - Math.exp(-(b - p) * 3.0)); }); const e = Math.max(0, b - 71.6); return f + 9 * e * e + 2.2 * e ** 4; };
export const V5 = b => (S5(b + .02) - S5(b - .02)) / .04;
// ---- 小水獭 ----
const air = (u, o = {}) => { const s = Math.sin(PI * u); return { ...REST, aLo: .5 + 1.8 * s, aRo: .5 + 1.9 * s, aLl: 1 + .3 * s, aRl: 1 + .3 * s, lL: .95 * s, lR: -.65 * s, lean: .2 * Math.cos(PI * u), tp: .5 * s, sq: 1 + .15 * s * (u < .5 ? 1 : .4), mouth: .9, ...o }; };
const hop = (t, a, b, h, yaw, o) => { t = clamp(t); const u = clamp((t - .15) / .85), p = L3(a, b, u); p[1] += h * 4 * u * (1 - u); const P = u > 0 && u < 1 ? air(u, o) : { ...REST, ...o, sq: 1 }; if (t < .15) P.sq = 1 - .22 * Math.sin(t / .15 * PI); return { pose: P, pos: p, yaw }; };
const zz = b => cam45(b)[2] - lerp(3.05, 3.5, .5 + .5 * Math.sin(b)), side = b => .5 * Math.sin((b - 48) * PI / 4 - .4);
const jog = (b, yaw, hy) => { const p = runPose(b, 1.05); return { pose: { ...p, hy: p.hy + hy, hr: -.10 * Math.sign(hy), mouth: .9 }, pos: [side(b), 0, zz(b)], yaw }; };
export const SEG45 = [
  [48, 48.5, (t, b) => ({ pose: { ...REST, lean: .1, lL: .8, lR: .5, aLo: 1.7, aRo: 1.7, sq: 1.03, mouth: .9 }, pos: [lerp(.02, side(48.5), t), .8 * (1 - t * t), lerp(-34.2, zz(48.5), t)], yaw: PI - .4 * t })],
  [48.5, 51.5, (t, b) => { const j = jog(b, PI - .95, -.95); if (t < .1) j.pose.sq *= 1 - .2 * Math.sin(t * 10 * PI); return j; }],
  [51.5, 53, t => { const h = hop(t, [side(51.5), 0, zz(51.5)], [.2, 0, zz(53)], 1.55, PI - .95 + 2 * PI * ss(.25, .8, t) - 2 * PI, { hy: -.5, happy: 1, mouth: 1 }); return h; }],
  [53, 55, (t, b) => { const e = ease.io(clamp((b - 53.1) / .85)), u = b % 1, big = b >= 54; return { pose: { ...REST, happy: 1, mouth: 1, aRl: 1.5, aRo: 2.35 + .18 * Math.sin(b * PI * 4), aLo: big ? 1.1 : 1.7 * Math.sin(PI * e) + .5, aLs: .5, aLb: 1.2, hr: .14 * Math.sin(b * PI), roll: -.07 * Math.sin(b * PI), sq: 1 - .13 * Math.exp(-u * 7) * Math.cos(u * 18), ty: .6 * Math.sin(b * PI * 2), lL: .15, lR: -.1 }, pos: [.2, .22 * Math.abs(Math.sin(b * PI)) * (big ? 1 : .4), zz(b)], yaw: lerp(PI - .95 - 2 * PI, .25, e) + (big ? .25 * Math.sin((b - 54) * PI) : 0) }; }],
  [55, 58, (t, b) => jog(b, lerp(.25, PI + .95, ss(55, 55.3, b)), .95 * ss(55, 55.4, b))],
  ...[58, 59].map(a => [a, a + 1, (t, b) => hop(t, [a == 58 ? side(58) : -.5, 0, zz(b)], [a == 58 ? -.5 : .3, 0, zz(b)], 1.0, a == 58 ? .5 : -.45, { hy: a == 58 ? -.3 : .3, happy: 1, mouth: 1 })]),
  ...[60, 60.5, 61, 61.5].map((a, i) => [a, a + .5, (t, b) => hop(t, [i % 2 ? -.35 : .3, 0, zz(b)], [i % 2 ? .3 : -.35, 0, zz(b)], .55 + .12 * i, i % 2 ? .3 : -.3, { mouth: 1, happy: 1 })]),
  [62, 63.15, (t, b) => ({ pose: { ...REST, lean: -.35 * Math.sin(t * PI), aLo: 1.9 + .5 * Math.sin(b * 21), aRo: 1.9 - .5 * Math.sin(b * 21), aLl: 1.35, aRl: 1.35, lL: .8 * Math.sin(b * 19), lR: -.8 * Math.sin(b * 19), sq: 1 + .10 * t, mouth: 1, tp: .5 }, pos: [lerp(.3, 0, t), 1.25 * ss(0, 1, t), lerp(zz(62), -40.4, t * t)], yaw: lerp(.3, -PI, t * t) })],
  [63.15, 64.6, t => { const p = L3([0, 1.25, -40.4], [.05, .60, -49.1], ease.out(t)); p[1] += .55 * 4 * t * (1 - t); return { pose: mix(mix({ ...REST, sq: 1.1, lean: .3, aLs: .9, aRs: .9 }, LEAP, ss(0, .2, t)), { ...REST, lean: .1, lL: .7, lR: .5, aLo: 1.7, aRo: 1.7, mouth: 1 }, ss(.7, 1, t)), pos: p, yaw: -PI }; }],
  [64.6, 73, (t, b) => { const r = Q.滑.reduce((m, p) => b >= p ? p : m, 64.6), k = Math.exp(-(b - r) * 3.2) * (b < 66 ? .4 : 1), i = Q.滑.indexOf(r), dir = i % 2 ? 1 : -1, wild = ss(70, 73, b), w = Math.sin((b - 64.6) * 1.3); return { pose: { ...REST, lean: .1 - .55 * k, twist: .45 * dir * (1 - .4 * k), aLo: 1.55 + .5 * Math.sin(b * PI) + .5 * k, aRo: 1.55 - .5 * Math.sin(b * PI) + .5 * k, aLl: 1.3, aRl: 1.3, lL: .3, lR: -.4, lLo: .35, lRo: .35, hr: .14 * Math.sin(b * PI) + .1 * dir * k, mouth: 1, happy: b < 70 && b % 4 < 2.2 ? 1 : 0, sq: 1 - .22 * k + .10 * wild, tp: .3 + .3 * k, ty: .6 * Math.sin(b * PI), hy: -.25 * w }, pos: [.05 + .55 * w * (1 - .5 * wild), .60 + .12 * Math.sin(b * PI) + .22 * k, cam45(b)[2] - 3.15 + .55 * k], yaw: lerp(-PI, 0, ease.io(clamp((b - 64.6) * 1.7))) + .4 * w - .5 * dir * k }; }],
  [73, 73.95, (t, b) => ({ pose: { ...LEAP, lean: .5, sq: 1 + .35 * t, mouth: 1 }, pos: [lerp(.05, 0, t), lerp(.6, 1.25, t), cam45(b)[2] - lerp(3.1, 5.6, t)], yaw: -PI * .85 * ease.io(clamp(t * 2.5)), o: { scale: 1 - .94 * t ** 1.6 } })],
];
export const run45 = b => { for (const [a, c, f] of SEG45) if (b >= a && b < c) return f((b - a) / (c - a), b); return null; };
export function extra45(b, st) {
  if (b < 47 || b >= Q.急停) return st;
  if (b < Q.玻璃) { st.suck = clamp((b - Q.收) / 1.5); st.phone = b < 62.9 ? 0 : ease.spring((b - 62.9) * 1.5, 1.4, 4.6); if (b >= 48 && b < 62.7) st.depth = 0; }
  // 落拍时镜头顿一下，越往后越密
  const T = []; for (let p = 49; p < 56; p++) T.push([p, .05]); for (let p = 56; p < 60; p += .5) T.push([p, .05]); for (let p = 60; p < 62; p += .25) T.push([p, .045]); T.push([62, .16], [64, .14], ...Q.滑.map((p, i) => [p, .06 + .02 * i]));
  if (st.cam) { let k = 0; for (const [p, a] of T) if (b >= p && b < p + 1) k += a * Math.exp(-(b - p) * 7) * Math.cos((b - p) * 17); st.cam.p[1] -= k; st.cam.fov -= 16 * k; const w = ss(72, 74, b) * .035; st.cam.p[0] += w * Math.sin(b * 83); st.cam.p[1] += w * Math.cos(b * 71); }
  if (b >= Q.玻璃) { st.flow = S5(b); st.速度 = V5(b); st.band = ss(71.6, 73.7, b); st.blank = 0; const r = st.run || run45(b);
    if (r && b > 64.35 && b < 73) st.board = { p: [r.pos[0], r.pos[1] - .03, r.pos[2]], a: .16 + .05 * Math.sin(b * PI), z: .28 * Math.sin((b - 64.6) * 1.3) }; st.finger = null;
    const P = [...Q.滑, 72.5, 73, 73.3]; for (let i = 0; i < P.length; i++) { const nx = P[i + 1] ?? 73.6, u = b - P[i] + .16, len = Math.min(.85, nx - P[i]); if (u >= 0 && u < len) { const f = clamp((u - .16) / (len * .55)), g = ease.out(f), dn = ss(0, .16, u), up = ss(len * .72, len, u); st.finger = [.52 - .05 * g + .25 * up, lerp(-.95, -.34, dn) + .46 * g - .75 * up, -.16 + .12 * g, f]; } } }
  return st;
}
