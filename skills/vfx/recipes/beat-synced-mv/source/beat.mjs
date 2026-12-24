// 拍子换算，网页和 node 都能用。所有动画只许用「拍」当时间，不许写死秒或帧。
export function makeBeat(tl) {
  const { bpm, fps } = tl, per = tl['每小节拍数'];
  const q = (bar, beat = 1) => (bar - 1) * per + (beat - 1);        // 第几小节第几拍 → 从 0 起的拍数
  const frame = (bar, beat = 1) => Math.round(q(bar, beat) * 60 / bpm * fps); // → 帧号（从 0 起）
  const at = f => f / fps * bpm / 60;                                // 帧号 → 拍数
  const total = frame(tl['总小节'] + 1, 1);
  const segs = tl['段'].map((s, i, a) => ({ ...s, q0: q(...s['起']), q1: a[i + 1] ? q(...a[i + 1]['起']) : tl['总小节'] * per }));
  const ev = Object.fromEntries((tl['点'] || []).map(d => [d[0], q(d[1], d[2])]));  // ev['s1.开机'] → 第几拍
  const seg = b => segs.findLast(s => b >= s.q0 - 1e-6) || segs[0];
  return { bpm, fps, per, q, frame, at, total, segs, seg, ev, secPerBeat: 60 / bpm };
}
// 固定随机：同样的输入永远同样的数
export const rnd = (...k) => { let h = 2166136261; for (const v of k) for (const c of String(v) + '|') { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; h = Math.imul(h, 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; };
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const ease = { out: t => 1 - (1 - clamp(t)) ** 3, in: t => clamp(t) ** 3, io: t => { t = clamp(t); return t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2; }, back: (t, s = 1.7) => { t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1; }, spring: (t, f = 2.2, d = 5) => t <= 0 ? 0 : 1 - Math.exp(-d * t) * Math.cos(2 * Math.PI * f * t) };
export const hit = (b, q0, decay = 3) => b < q0 ? 0 : Math.exp(-(b - q0) * decay);   // 拍点上弹一下再落回
