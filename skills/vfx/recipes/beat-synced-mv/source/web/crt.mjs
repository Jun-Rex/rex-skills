// 老电脑屏幕里的内容，320×240 点阵放大一倍。先是黑底光标，她探头、招手、转身，往屏幕深处跑，黑里撑开一扇窗，窗里就是第 16 拍那个像素世界。
import { T, clamp, lerp, ss, ease, hit, cv } from '/util.mjs'; import { Otter, WAVE, REST, runPose, mix, setRes } from '/otter.mjs'; import { GREEN } from '/w6.mjs';
const LW = 320, LH = 240, PI = Math.PI;
export function makeCrt(E, state, EV) {
  const r = E.r, w = E.worlds[1], s2 = new T.Scene(), ot = new Otter('pixel', { h: .034 }); s2.add(ot.g); ot.clip([]);
  const a = E.rt(LW, LH, { type: T.HalfFloatType, depthBuffer: true, magFilter: T.NearestFilter, minFilter: T.NearestFilter }), b0 = E.rt(LW, LH, { magFilter: T.NearestFilter, minFilter: T.NearestFilter }), c = new T.PerspectiveCamera(60, 4 / 3, .02, 260), buf = new Uint8Array(LW * LH * 4), out = cv(LW, LH), A = cv(LW, LH), B = cv(LW, LH), big = cv(640, 480);
  const shot = (scene, x, cr = 0) => { r.clippingPlanes = []; setRes(LW, LH); r.setRenderTarget(a); r.setClearColor(0, 0); r.clear(); r.render(scene, c); const U = E.quant.uniforms; U.tC.value = a.texture; U.mode.value = 2; U.pal.value = w.pal; r.setClearColor(0, 0); E.quad(E.quant, b0); r.readRenderTargetPixels(b0, 0, 0, LW, LH, buf); const im = x.createImageData(LW, LH); for (let j = 0; j < LH; j++) im.data.set(buf.subarray((LH - 1 - j) * LW * 4, (LH - j) * LW * 4), j * LW * 4); x.putImageData(im, 0, 0); };
  const q16 = EV['s2.穿屏'], st16 = state(q16 + 1e-4), k0 = st16.cam, R16 = st16.run, sc = R16.o?.scale || 1, zc = k0.p[2];
  const near = [.40, .33, zc - 1.36], S0 = 1.30; // 招手时站的地方，脸占大半个屏
  const cam = t => { c.fov = 2 * Math.atan(Math.tan(k0.fov * PI / 360) * 4 / 3) * 180 / PI; c.position.set(...k0.p); const flat = [k0.p[0], .92, k0.p[2] - 6]; c.lookAt(...flat.map((v, i) => lerp(v, k0.t[i], t))); c.rotateZ(k0.roll * t); c.updateProjectionMatrix(); c.updateMatrixWorld(true); };
  const wave = (b, qs) => { const last = qs.filter(q => b >= q - .25).pop(); const u = last == null ? 0 : clamp((b - last + .25) / .5); return Math.sin(u * PI); };
  const actor = (b, P) => { // P：探头、招手若干、转身、起跑
    if (b < P.peek) return null; const y0 = -1.55, base = { ...REST, mouth: .6 };
    if (b < P.wave[0] - .3) { const t = (b - P.peek) / (P.wave[0] - .3 - P.peek), u = ease.back(clamp(t * 1.9), 1.9); return { pose: { ...base, roll: .30 * (1 - ss(.45, .95, t)), hr: -.16 * (1 - ss(.5, .95, t)), sq: 1 + .10 * Math.sin(clamp(t * 1.9) * PI), blink: t > .55 && t < .65 ? 1 : 0 }, pos: [lerp(near[0] + 1.35, near[0] + .55, u) - .55 * ss(.5, .95, t), near[1] - .60 * (1 - ss(.45, .9, t)), near[2]], yaw: -.35 }; }
    if (b < P.turn) { const k = wave(b, P.wave); return { pose: { ...base, aRl: 1.55, aRo: 1.75 + .75 * k, aLo: .5, roll: -.07, hr: .14 - .08 * k, hy: .06, mouth: 1, happy: k > .5 ? 1 : 0, sq: 1 + .045 * k, ty: .4 * k }, pos: near, yaw: -.22 }; }
    if (b < P.run) { const t = (b - P.turn) / (P.run - P.turn); return { pose: { ...base, sq: 1 - .10 * Math.sin(t * PI), lean: .08 * t, hy: -.25 * Math.sin(t * PI), aLs: -.6 * t, aRs: .6 * t }, pos: near, yaw: lerp(-.22, PI, ease.io(t)) }; }
    const t = clamp((b - P.run) / (q16 - P.run)); return { pose: mix({ ...runPose(b - q16 + (R16.phi || 0)) }, { ...R16.pose }, ss(.92, 1, t)), pos: near.map((v, i) => lerp(v, R16.pos[i], t)), yaw: lerp(PI, R16.yaw, t), k: t }; };
  return b => {
    b += .499 / 24 * E.bpm / 60; // 归到最近的一帧
    const end = EV['s8.自亮'], hi = EV['s8.招手'], late = b > q16 + 4; const P = late ? { peek: end + 1, wave: [0, 1, 1.5, 2, 2.5, 3, 3.5].map(v => hi + v), turn: 1e9, run: 1e9 } : { peek: EV['s1.探头'], wave: [0, .5, 1].map(v => v + EV['s1.招手']), turn: EV['s1.转身'], run: EV['s1.转身'] + .5 };
    const f = Math.floor(b * 60 / E.bpm * 12 + 1e-6) / 12 * E.bpm / 60, A0 = actor(b, P), A1 = actor(Math.max(f, P.peek), P), t = A0?.k || 0; const cur0 = late ? end : EV['s1.光标'];
    out.fillStyle = '#050a08'; out.fillRect(0, 0, LW, LH); cam(ss(0, 1, t));
    if (b >= cur0 && ((b + 1e-6) % 1) < .5 && t < .5) { out.fillStyle = 'rgba(34,220,94,.16)'; out.fillRect(18, 16, 20, 34); out.fillRect(16, 18, 24, 30); out.fillStyle = GREEN; out.fillRect(20, 18, 16, 30); }
    if (t > 0) { const g = ease.in(t * .999) * .35 + ss(0, .93, t) * .65 + .04, W = Math.min(1, g) * (LW + 40), H = Math.min(1, g) * (LH + 60), x = Math.round(LW / 2 - W / 2), y = Math.round(LH * .5 - H / 2), hd = 14; if (w.ot) w.ot.g.visible = false; w.update(Math.max(b, q16), { ...st16, b }, E); if (w.ot) w.ot.g.visible = false; shot(w.s, A); out.fillStyle = '#f3f5ff'; out.fillRect(x - 5, y - hd - 5, W + 10, H + hd + 10); out.fillStyle = '#c0c4cc'; out.fillRect(x - 4, y - hd - 4, W + 9, H + hd + 9); out.fillStyle = '#1438b0'; out.fillRect(x - 2, y - hd - 2, W + 4, hd); out.fillStyle = '#c0c4cc'; if (W > 64) for (let i = 0; i < 3; i++) out.fillRect(x + W - 12 - i * 13, y - hd, 10, 9); const X = Math.max(0, x), Y = Math.max(0, y), WW = Math.min(LW - X, Math.round(W)), HH = Math.min(LH - Y, Math.round(H)); out.drawImage(A.canvas, X, Y, WW, HH, X, Y, WW, HH); }
    if (A0) { const p = A1?.pose && b < q16 - .3 ? A1.pose : A0.pose; ot.set(p, A0.pos, A0.yaw, { scale: lerp(S0, sc, t) }); shot(s2, B); out.drawImage(B.canvas, 0, 0); }
    big.imageSmoothingEnabled = false; big.drawImage(out.canvas, 0, 0, 640, 480); return big.canvas;
  };
}
