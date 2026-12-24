// 小水獭：一副骨架，一张隐式曲面，五种画法。朝 +Z，脚底 y=0，身高约 1。
import * as T from 'three';
const M4 = T.Matrix4, V3 = T.Vector3, E3 = T.Euler;
const tr = (x, y, z) => new M4().makeTranslation(x, y, z);
const rot = (x, y, z, o = 'YXZ') => new M4().makeRotationFromEuler(new E3(x, y, z, o));
const mul = (...m) => m.reduce((a, b) => a.clone().multiply(b));

// 姿势：全部有默认值。角度是弧度。
export const REST = { lean: 0, twist: 0, roll: 0, hy: 0, hp: 0, hr: 0, aLs: 0, aLo: .35, aRs: 0, aRo: .35, aLb: 0, aRb: 0, aLl: 1, aRl: 1, lL: 0, lR: 0, lLo: 0, lRo: 0, lLu: 0, lRu: 0, ty: 0, tp: 0, sq: 1, blink: 0, happy: 0, mouth: 0, bob: 0 };
export const mix = (a, b, t) => { const o = {}; for (const k in REST) { const x = a[k] ?? REST[k], y = b[k] ?? REST[k]; o[k] = x + (y - x) * t; } return o; };
// 跑：一拍两步。φ 以「圈」为单位，一圈两步。
export function runPose(phi, amp = 1) {
  const s = Math.sin(phi * 2 * Math.PI), c = Math.cos(phi * 2 * Math.PI), h = Math.abs(s);
  return { ...REST, lean: .26 * amp, twist: .16 * s * amp, roll: .07 * c * amp, hy: -.12 * s * amp, hp: -.16 * amp, hr: -.05 * c, aLs: -1.15 * s * amp - .2, aRs: 1.15 * s * amp - .2, aLo: .55, aRo: .55, aLb: .9, aRb: .9, lL: 1.05 * s * amp, lR: -1.05 * s * amp, lLu: .05 * Math.max(0, c), lRu: .05 * Math.max(0, -c), ty: .45 * s, tp: .25 + .15 * c, bob: .11 * (1 - (1 - h) ** 2) * amp, sq: 1 + (.09 * h - .06) * amp, blink: 0, happy: 0, mouth: .5 };
}
export const LEAP = { ...REST, lean: .95, hp: -.62, aLs: -2.5, aRs: -2.3, aLo: .45, aRo: .4, lL: -.95, lR: -.45, lLo: .15, lRo: .15, tp: .55, sq: 1.1, mouth: .8 };
export const WAVE = (t) => ({ ...REST, aRs: 0, aRl: 1.55, aRo: 2.15 + .36 * Math.sin(t * 2 * Math.PI), aLo: .45, roll: -.06, hr: .13, hy: .05, ty: .4 * Math.sin(t * 2 * Math.PI), mouth: .7, sq: 1 + .02 * Math.sin(t * 4 * Math.PI) });

export function bones(p) {
  const B = mul(tr(0, .2, 0), rot(p.lean, p.twist, p.roll), tr(0, -.2, 0));
  const H = mul(B, tr(0, .52, 0), rot(p.hp, p.hy, p.hr), tr(0, -.52, 0));
  const arm = (s, sw, out) => mul(B, tr(.222 * s, .455, .02), new M4().makeRotationX(sw), new M4().makeRotationZ(out * s));
  const leg = (s, sw, out, up) => mul(B, tr(.118 * s, .155 + up, .01), new M4().makeRotationX(-sw - p.lean * .85), new M4().makeRotationZ(out * s));
  const tail = mul(B, tr(0, .17, -.19), rot(p.tp, p.ty, 0));
  return { B, H, AL: arm(1, p.aLs, p.aLo), AR: arm(-1, p.aRs, p.aRo), LL: leg(1, p.lL, p.lLo, p.lLu), LR: leg(-1, p.lR, p.lRo, p.lRu), TL: tail };
}
const smin = (a, b, k) => { let h = .5 + .5 * (b - a) / k; h = h < 0 ? 0 : h > 1 ? 1 : h; return b * (1 - h) + a * h - k * h * (1 - h); };
function field(p) {
  const b = bones(p), inv = {}; for (const k in b) inv[k] = b[k].clone().invert().elements;
  const ell = (e, x, y, z, cx, cy, cz, rx, ry, rz) => {
    const X = (e[0] * x + e[4] * y + e[8] * z + e[12] - cx) / rx, Y = (e[1] * x + e[5] * y + e[9] * z + e[13] - cy) / ry, Z = (e[2] * x + e[6] * y + e[10] * z + e[14] - cz) / rz;
    const k0 = Math.sqrt(X * X + Y * Y + Z * Z), k1 = Math.sqrt(X * X / rx / rx + Y * Y / ry / ry + Z * Z / rz / rz); return k1 < 1e-6 ? -Math.min(rx, ry, rz) : k0 * (k0 - 1) / k1;
  };
  const cap = (e, x, y, z, ax, ay, az, bx, by, bz, ra, rb) => {
    const X = e[0] * x + e[4] * y + e[8] * z + e[12] - ax, Y = e[1] * x + e[5] * y + e[9] * z + e[13] - ay, Z = e[2] * x + e[6] * y + e[10] * z + e[14] - az, dx = bx - ax, dy = by - ay, dz = bz - az;
    let h = (X * dx + Y * dy + Z * dz) / (dx * dx + dy * dy + dz * dz); h = h < 0 ? 0 : h > 1 ? 1 : h; return Math.hypot(X - dx * h, Y - dy * h, Z - dz * h) - (ra + (rb - ra) * h);
  };
  const eb = (l, bend) => [0, -.115 * l, 0, 0, -.115 * l - .10 * l * Math.cos(bend), .10 * l * Math.sin(bend)];
  const L = eb(p.aLl, p.aLb), R = eb(p.aRl, p.aRb), H = inv.H, B = inv.B;
  // 返回 [总, 四肢, 头, 身]
  return (x, y, z, o) => {
    let h = ell(H, x, y, z, 0, .715, 0, .328, .240, .264); h = smin(h, ell(H, x, y, z, .150, .640, .02, .195, .172, .192), .08); h = smin(h, ell(H, x, y, z, -.150, .640, .02, .195, .172, .192), .08);
    h = smin(h, ell(H, x, y, z, 0, .628, .215, .150, .082, .084), .05);
    h = smin(h, ell(H, x, y, z, .268, .872, -.02, .066, .066, .044), .022); h = smin(h, ell(H, x, y, z, -.268, .872, -.02, .066, .066, .044), .022);
    let d = ell(B, x, y, z, 0, .335, 0, .245, .235, .218); d = smin(d, ell(B, x, y, z, 0, .235, .006, .292, .195, .256), .08);
    let l = cap(inv.AL, x, y, z, 0, 0, 0, L[0], L[1], L[2], .066, .062); l = smin(l, cap(inv.AL, x, y, z, L[0], L[1], L[2], L[3], L[4], L[5], .062, .066), .03);
    let r = cap(inv.AR, x, y, z, 0, 0, 0, R[0], R[1], R[2], .066, .062); r = smin(r, cap(inv.AR, x, y, z, R[0], R[1], R[2], R[3], R[4], R[5], .062, .066), .03);
    l = Math.min(l, r);
    let g = smin(cap(inv.LL, x, y, z, 0, 0, 0, 0, -.075, 0, .096, .082), ell(inv.LL, x, y, z, 0, -.108, .045, .086, .048, .122), .04); let g2 = smin(cap(inv.LR, x, y, z, 0, 0, 0, 0, -.075, 0, .096, .082), ell(inv.LR, x, y, z, 0, -.108, .045, .086, .048, .122), .04); g = Math.min(g, g2);
    let t = smin(cap(inv.TL, x, y, z, 0, 0, -.02, 0, -.03, -.15, .118, .108), cap(inv.TL, x, y, z, 0, -.03, -.15, 0, .03, -.29, .108, .070), .05);
    const limb = Math.min(l, g, t); if (o) { o[1] = limb; o[2] = h; o[3] = d; }
    let a = smin(h, d, .07); a = smin(a, g, .055); a = smin(a, t, .06); a = smin(a, l, .035); return a;
  };
}
// 表面网格：稀疏的 surface nets，再贴回真曲面
export function meshOtter(p, h = .026) {
  const f = field(p), x0 = -.72, y0 = -.22, z0 = -.72, nx = Math.ceil(1.44 / h) + 1, ny = Math.ceil(1.5 / h) + 1, nz = Math.ceil(1.6 / h) + 1;
  const g = new Float32Array(nx * ny * nz).fill(9), id = (i, j, k) => i + nx * (j + ny * k), S = 4;
  for (let k = 0; k < nz; k += S) for (let j = 0; j < ny; j += S) for (let i = 0; i < nx; i += S) {
    const c = f(x0 + (i + S / 2) * h, y0 + (j + S / 2) * h, z0 + (k + S / 2) * h); if (Math.abs(c) > h * S * 1.35) { if (c < 0) for (let K = k; K < Math.min(nz, k + S); K++) for (let J = j; J < Math.min(ny, j + S); J++) for (let I = i; I < Math.min(nx, i + S); I++) g[id(I, J, K)] = -9; continue; }
    for (let K = k; K < Math.min(nz, k + S); K++) for (let J = j; J < Math.min(ny, j + S); J++) for (let I = i; I < Math.min(nx, i + S); I++) g[id(I, J, K)] = f(x0 + I * h, y0 + J * h, z0 + K * h);
  }
  const vid = new Int32Array(nx * ny * nz).fill(-1), P = [], F = [];
  const cn = []; for (let c = 0; c < 8; c++) cn.push([c & 1, c >> 1 & 1, c >> 2 & 1]);
  const ed = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let m = 0; const v = []; for (let c = 0; c < 8; c++) { v[c] = g[id(i + cn[c][0], j + cn[c][1], k + cn[c][2])]; if (v[c] < 0) m |= 1 << c; }
    if (m === 0 || m === 255) continue; let X = 0, Y = 0, Z = 0, n = 0;
    for (const [a, b] of ed) if ((v[a] < 0) !== (v[b] < 0)) { const t = v[a] / (v[a] - v[b]); X += cn[a][0] + (cn[b][0] - cn[a][0]) * t; Y += cn[a][1] + (cn[b][1] - cn[a][1]) * t; Z += cn[a][2] + (cn[b][2] - cn[a][2]) * t; n++; }
    vid[id(i, j, k)] = P.length / 3; P.push(x0 + (i + X / n) * h, y0 + (j + Y / n) * h, z0 + (k + Z / n) * h);
  }
  const quad = (a, b, c, d, fl) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; if (fl) F.push(a, c, b, a, d, c); else F.push(a, b, c, a, c, d); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const a = g[id(i, j, k)] < 0;
    if (a !== g[id(i + 1, j, k)] < 0) quad(vid[id(i, j - 1, k - 1)], vid[id(i, j, k - 1)], vid[id(i, j, k)], vid[id(i, j - 1, k)], !a);
    if (a !== g[id(i, j + 1, k)] < 0) quad(vid[id(i - 1, j, k - 1)], vid[id(i - 1, j, k)], vid[id(i, j, k)], vid[id(i, j, k - 1)], !a);
    if (a !== g[id(i, j, k + 1)] < 0) quad(vid[id(i - 1, j - 1, k)], vid[id(i, j - 1, k)], vid[id(i, j, k)], vid[id(i - 1, j, k)], !a);
  }
  const n = P.length / 3, N = new Float32Array(n * 3), AH = new Float32Array(n * 3), AB = new Float32Array(n * 3), AP = new Float32Array(n * 2), b = bones(p), iH = b.H.clone().invert(), iB = b.B.clone().invert(), e = .004, v = new V3(), o = [0, 0, 0, 0];
  for (let i = 0; i < n; i++) {
    let x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], gx, gy, gz;
    for (let it = 0; it < 3; it++) { const a = f(x + e, y - e, z - e), c = f(x - e, y - e, z + e), d = f(x - e, y + e, z - e), q = f(x + e, y + e, z + e); gx = a - c - d + q; gy = -a - c + d + q; gz = -a + c - d + q; const l = Math.hypot(gx, gy, gz) || 1; gx /= l; gy /= l; gz /= l; if (it < 2) { const s = (a + c + d + q) / 4; const G = l / (4 * e); x -= gx * s / G; y -= gy * s / G; z -= gz * s / G; } }
    P[i * 3] = x; P[i * 3 + 1] = y; P[i * 3 + 2] = z; N[i * 3] = gx; N[i * 3 + 1] = gy; N[i * 3 + 2] = gz; f(x, y, z, o); AP[i * 2] = o[1] - Math.min(o[2], o[3]); AP[i * 2 + 1] = o[3] - o[2];
    v.set(x, y, z).applyMatrix4(iH); AH.set([v.x, v.y, v.z], i * 3); v.set(x, y, z).applyMatrix4(iB); AB.set([v.x, v.y, v.z], i * 3);
  }
  const G = new T.BufferGeometry(); G.setAttribute('position', new T.BufferAttribute(new Float32Array(P), 3)); G.setAttribute('normal', new T.BufferAttribute(N, 3)); G.setAttribute('aHead', new T.BufferAttribute(AH, 3)); G.setAttribute('aBody', new T.BufferAttribute(AB, 3)); G.setAttribute('aPart', new T.BufferAttribute(AP, 2)); G.setIndex(F); G.userData.b = b; return G;
}
// 早期三维：每个部件沿少量方向采样，硬折面
const LP = {}; function lowParts() {
  if (LP.ok) return LP; const f = field(REST);
  const shape = (dist, c, seg, rings) => { const P = [], I = []; const ray = (dx, dy, dz) => { let t = 0; for (let i = 0; i < 40; i++) { const d = dist(c[0] + dx * t, c[1] + dy * t, c[2] + dz * t); if (Math.abs(d) < 1e-3) break; t -= d * .9; } return [c[0] + dx * t, c[1] + dy * t, c[2] + dz * t]; };
    P.push(...ray(0, 1, 0)); for (let r = 1; r < rings; r++) for (let s = 0; s < seg; s++) { const a = Math.PI * r / rings, b = 2 * Math.PI * (s + .5) / seg; P.push(...ray(Math.sin(a) * Math.sin(b), Math.cos(a), Math.sin(a) * Math.cos(b))); } P.push(...ray(0, -1, 0));
    const at = (r, s) => 1 + (r - 1) * seg + (s % seg); for (let s = 0; s < seg; s++) { I.push(0, at(1, s), at(1, s + 1)); for (let r = 1; r < rings - 1; r++) I.push(at(r, s), at(r + 1, s), at(r + 1, s + 1), at(r, s), at(r + 1, s + 1), at(r, s + 1)); I.push(P.length / 3 - 1, at(rings - 1, s + 1), at(rings - 1, s)); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); return g.toNonIndexed(); };
  const o = [0, 0, 0, 0], hd = (x, y, z) => { f(x, y, z, o); return o[2]; }, bd = (x, y, z) => { f(x, y, z, o); return o[3]; };
  // 头：先不带耳朵，耳朵单独做
  const el = (cx, cy, cz, rx, ry, rz) => (x, y, z) => { const X = (x - cx) / rx, Y = (y - cy) / ry, Z = (z - cz) / rz, k = Math.hypot(X, Y, Z), k1 = Math.hypot(X / rx, Y / ry, Z / rz); return k1 < 1e-6 ? -.05 : k * (k - 1) / k1; };
  const head = (x, y, z) => { let h = el(0, .715, 0, .342, .250, .275)(x, y, z); h = smin(h, el(.15, .64, .02, .205, .182, .202)(x, y, z), .08); h = smin(h, el(-.15, .64, .02, .205, .182, .202)(x, y, z), .08); return smin(h, el(0, .628, .22, .16, .088, .088)(x, y, z), .04); };
  LP.H = shape(head, [0, .70, .02], 10, 7); LP.B = shape((x, y, z) => smin(el(0, .335, 0, .255, .245, .225)(x, y, z), el(0, .235, .006, .305, .205, .268)(x, y, z), .08), [0, .28, 0], 8, 6);
  LP.EL = shape(el(.280, .882, -.02, .084, .084, .055), [.280, .882, -.02], 6, 3); LP.ER = shape(el(-.280, .882, -.02, .084, .084, .055), [-.280, .882, -.02], 6, 3);
  LP.A1 = shape(el(0, -.055, 0, .074, .105, .074), [0, -.055, 0], 5, 4); LP.A2 = shape(el(0, -.06, 0, .076, .092, .076), [0, -.06, 0], 5, 4);
  LP.L = shape((x, y, z) => smin(el(0, -.03, 0, .105, .115, .105)(x, y, z), el(0, -.112, .05, .095, .05, .135)(x, y, z), .02), [0, -.07, .02], 6, 4);
  LP.T = shape((x, y, z) => smin(el(0, -.01, -.06, .125, .125, .14)(x, y, z), el(0, .01, -.21, .09, .09, .13)(x, y, z), .05), [0, -.01, -.1], 6, 5);
  LP.ok = 1; return LP;
}
// ---------- 颜色和材质 ----------
const ALB = `
uniform vec3 uBlue,uWhite,uBlack,uEar; uniform float uFeat,uMouth;
float aaS(float d,float w){return clamp(.5-d/max(w,1e-5),0.,1.);}
vec4 otterAlb(vec3 ph,vec3 pb,vec2 pt,float soft){ // rgb + 白色遮罩
  float torso=aaS(-pt.x+.004,.010+soft); float isH=aaS(-pt.y,.02);
  vec2 m=vec2(ph.x/.158,(ph.y-.626)/.097); float e=(length(m)-1.)*.10; float muz=aaS(e,fwidth(e)*1.4+soft)*step(0.05,ph.z)*isH*torso;
  float a=atan(pb.x,pb.z); float tp=smoothstep(2.05,1.35,abs(a)); float c=.262+.024*sin(a*4.4+.7)+.012*abs(a)*abs(a); float w=(abs(pb.y-c)-.040*tp); float wave=aaS(w,fwidth(pb.y)*1.6+soft)*step(.02,tp)*(1.-isH)*torso;
  vec3 col=mix(uBlue,uWhite,max(muz,wave));
  float er=length((ph.xy-vec2(sign(ph.x)*.270,.873))/vec2(.038,.038))-1.; col=mix(col,uEar,aaS(er*.046,fwidth(er)*.06+soft)*step(-.004,ph.z)*isH*torso*step(.82,ph.y));
  // 嘴：两道小弧，张嘴时是一颗小半圆
  vec2 q=vec2(abs(ph.x),ph.y); float w1=.0072*uFeat; float d1=abs(length(q-vec2(.034,.6235))-.034)-w1; d1=max(d1,q.y-.6235); d1=min(d1,max(abs(ph.x)-w1*.9,abs(ph.y-.642)-.020)); float mk=aaS(d1,fwidth(ph.y)*1.4+soft*.3);
  vec2 om=vec2(ph.x/.040,(ph.y-.604)/(.036*uMouth+1e-4)); float d2=(length(om)-1.)*.03; float mo=uMouth>.05?aaS(max(d2,ph.y-.6095),fwidth(ph.y)*1.4+soft*.3):0.;
  float f=muz*step(.12,ph.z); col=mix(col,uBlack,mk*f); col=mix(col,mix(uBlack,vec3(.85,.16,.22),aaS(length((ph.xy-vec2(0.,.604-.030*uMouth))/vec2(.026,.017))-1.,.2)),mo*f);
  return vec4(col,max(muz,wave)*(1.-max(mk,mo)*f)); }`;
const VS_VARY = `attribute vec3 aHead,aBody; attribute vec2 aPart; varying vec3 vPH,vPB; varying vec2 vPT;`;
const HEX = h => new T.Color(h);
const uni = (o = {}) => ({ uBlue: { value: HEX('#1F63F0') }, uWhite: { value: HEX('#F3F5FF') }, uBlack: { value: HEX('#0B0D14') }, uEar: { value: HEX('#174BC0') }, uFeat: { value: 1 }, uMouth: { value: 0 }, ...o });
const VERT = (hull) => `#include <clipping_planes_pars_vertex>
${VS_VARY} varying vec3 vN,vV,vW; uniform float uHull,uBack; uniform vec2 uRes,uOff; uniform float uSnap;
void main(){ vPH=aHead;vPB=aBody;vPT=aPart; vec4 mvPosition=modelViewMatrix*vec4(position,1.); vN=normalize(normalMatrix*normal); vV=-mvPosition.xyz; vW=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*mvPosition;
 ${hull ? 'vec2 n2=normalize((projectionMatrix*vec4(vN,0.)).xy*vec2(uRes.x/uRes.y,1.)+1e-6); gl_Position.xy+=(n2*uHull/uRes*2.+uOff/uRes*2.)*gl_Position.w; gl_Position.z+=uBack*gl_Position.w;' : ''}
 #include <clipping_planes_vertex>
}`;
const FHEAD = `\n#include <clipping_planes_pars_fragment>
varying vec3 vPH,vPB,vN,vV,vW; varying vec2 vPT; uniform vec3 uL;`;
const CLIP = `\n#include <clipping_planes_fragment>\n`;
const RES = { value: new T.Vector2(1920, 1080) }; export const setRes = (w, h) => RES.value.set(w, h);
const LIN = `vec3 s2l(vec3 c){return pow(c,vec3(2.2));}`;
// 光亮图标
const GLOSS = `
void main(){ ${CLIP}
 vec3 N=normalize(vN),V=normalize(vV); vec4 A=otterAlb(vPH,vPB,vPT,0.); vec3 c=A.rgb; vec3 R=reflect(-V,N); float nv=max(dot(N,V),0.);
 vec3 deep=c*c*vec3(.55,.60,.95)*.9; vec3 lite=mix(c*1.25+vec3(.02,.20,.16),vec3(1.),A.a*.6);
 float up=N.y*.5+.5; vec3 col=mix(lite,deep,smoothstep(.12,.62,up)); col=mix(col,c,smoothstep(.55,1.,up)*.75); // 上深下亮，像里面有光
 col=mix(col,mix(vec3(.80,.86,.96),vec3(1.),smoothstep(.1,.8,up)),A.a*.72);
 float hd=smoothstep(.02,-.02,vPT.y)*smoothstep(.03,-.02,vPT.x); float sky=mix(smoothstep(.18,.24,R.y),smoothstep(.10,.95,R.y)*.35,hd)*(.30+.40*smoothstep(.2,1.,R.y)); col+=vec3(.75,.9,1.)*sky*(.35+.65*smoothstep(.03,-.02,vPT.x))*(.35+.65*pow(1.-nv,1.2))*(1.-.75*A.a); // 一道硬边天光
 float lb=smoothstep(.03,-.02,vPT.x); float cap=(1.-hd)*(.25+.75*lb)*smoothstep(.50,.53,dot(N,normalize(vec3(-.18,.86,.50))))*smoothstep(.98,.60,dot(N,normalize(vec3(-.18,.9,.40)))); col=mix(col,mix(vec3(.30,.72,1.),vec3(1.),A.a),cap*.55);
 float sp=smoothstep(.955,.970,dot(R,normalize(vec3(-.45,.72,.55)))); col+=sp*.85*(1.-hd); col=mix(col,vec3(1.),hd*.85*smoothstep(.040,.030,length((vPH-vec2(0.).xyx-vec3(-.115,.905,.10))*vec3(.62,1.,.8))));
 col+=vec3(.25,.75,1.)*pow(1.-nv,3.)*.9*(1.-A.a*.7); col=mix(col,vec3(.02,.12,.45),pow(1.-nv,6.)*.35);
 gl_FragColor=vec4(col,1.);}`;
const FLAT = `void main(){ ${CLIP}
 vec3 N=normalize(vN); vec4 A=otterAlb(vPH,vPB,vPT,0.); float s=smoothstep(-.02,.02,dot(N,normalize(vec3(.55,.35,.62)))-.30); vec3 c=mix(A.rgb*mix(vec3(.62,.72,.86),vec3(.82,.86,.95),A.a),A.rgb,s); gl_FragColor=vec4(c,1.);}`;
const PIX = `uniform vec3 uP[4]; uniform float uFlat; void main(){ ${CLIP}
 vec3 N=normalize(vN); vec4 A=otterAlb(vPH,vPB,vPT,.012); float l=dot(N,normalize(vec3(-.45,.75,.5))); vec3 b=l>.62?uP[0]:l>.02?uP[1]:uP[2]; vec3 w=l>-.05?uWhite:uP[3]; float dk=1.-smoothstep(.1,.3,dot(A.rgb,vec3(.3,.5,.2))); vec3 c=A.a>.5?(dot(A.rgb,vec3(.33))<dot(uWhite,vec3(.33))*.4?A.rgb:w):b; if(A.a<=.5&&distance(A.rgb,uEar)<distance(A.rgb,uBlue))c=uP[2]; if(dot(A.rgb,vec3(.33))<.10)c=uBlack; else if(A.r>.3&&A.g<.1)c=vec3(.69,.03,.03); gl_FragColor=vec4(c,1.);}`;
export function makeMats(style) {
  const base = (fs, hull, extra = {}, o = {}) => new T.ShaderMaterial({ clipping: true, uniforms: { ...uni(), uL: { value: new V3(-.4, .8, .5) }, uHull: { value: 0 }, uBack: { value: 0 }, uOff: { value: new T.Vector2() }, uRes: RES, uSnap: { value: 0 }, ...extra }, vertexShader: VERT(hull), fragmentShader: FHEAD + LIN + ALB + fs, ...o });
  if (style === 'gloss') return { body: base(GLOSS, 0) };
  if (style === 'flat') return { body: base(FLAT, 0) };
  if (style === 'pixel') return { body: base(PIX, 0, { uP: { value: ['#5A92FF', '#1F63F0', '#1438B0', '#C0C4CC'].map(HEX) }, uFlat: { value: 0 } }) };
  if (style === 'real') {
    const u = uni({ uBlue: { value: HEX('#2a6cf6') }, uEar: { value: HEX('#1c52cc') } }), m = new T.MeshPhysicalMaterial({ color: 0xffffff, roughness: .36, clearcoat: .55, clearcoatRoughness: .22, sheen: .35, sheenRoughness: .5, sheenColor: new T.Color('#6aa0ff'), envMapIntensity: 1 });
    m.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = VS_VARY + "\n" + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvPH=aHead;vPB=aBody;vPT=aPart;'); s.fragmentShader = 'varying vec3 vPH,vPB; varying vec2 vPT;' + ALB + "\n" + s.fragmentShader.replace('#include <color_fragment>', 'vec4 oA=otterAlb(vPH,vPB,vPT,0.); diffuseColor.rgb=oA.rgb;'); };
    m.uniforms = u; return { body: m };
  }
}
const LOWF = `uniform sampler2D uTx; void main(){ ${CLIP}
 vec3 X=dFdx(vV),Y=dFdy(vV); vec3 N=-normalize(cross(X,Y)); if(N.z<0.)N=-N; vec3 qh=(floor(vPH*40.)+.5)/40., qb=(floor(vPB*26.)+.5)/26.; vec4 A=vec4(0.);
 // 贴图式的脸：按 1/30 的大颗粒取色
 vec3 col=uBlue; float isH=step(vPT.y,-.5)<.5?0.:1.; float isB=vPT.y>.5?1.:0.;
 if(isH>.5&&vPH.z>.05){ vec2 m=vec2(qh.x/.150,(qh.y-.632)/.104); if(length(m)<1.)col=uWhite; 
   vec2 e=vec2(abs(qh.x)-.150,qh.y-.765); if(abs(e.x)<.040&&abs(e.y)<.052)col=uBlack; if(abs(qh.x-.1625)<.012&&abs(qh.y-.7875)<.012||abs(qh.x+.1375)<.012&&abs(qh.y-.7875)<.012)col=uWhite;
   if(abs(qh.x)<.052&&abs(qh.y-.700)<.020)col=uBlack; if(abs(qh.x)<.014&&abs(qh.y-.655)<.03)col=uBlack; if(abs(abs(qh.x)-.040)<.028&&abs(qh.y-.6125)<.010||abs(abs(qh.x)-.0875)<.010&&abs(qh.y-.6375)<.010)col=uBlack; if(uMouth>.3&&abs(qh.x)<.036&&abs(qh.y-.5875)<.022)col=vec3(.75,.10,.14);}
 if(isB>.5){ float a=atan(qb.x,qb.z); float c=.262+.028*sin(a*4.2+.7); if(abs(qb.y-c)<.044*smoothstep(2.1,1.3,abs(a)))col=uWhite; }
 float l=dot(N,normalize(vec3(-.45,.75,.45))); l=.52+.62*max(l,0.)+.10*N.y; float g=fract(sin(dot(floor(vPH.xy*30.)+floor(vPB.yz*26.),vec2(12.98,78.2)))*43758.5)*.07; gl_FragColor=vec4(col*(l+g-.03),1.);}`;

const eyeG = new T.SphereGeometry(1, 28, 20), LOWM = { v: `#include <clipping_planes_pars_vertex>
uniform vec2 uGrid; varying vec3 vPH,vPB,vN,vV,vW; varying vec2 vPT; uniform float uPart; uniform mat4 uTo; void main(){ vec4 q=uTo*vec4(position,1.); vPH=q.xyz;vPB=q.xyz;vPT=vec2(1.,uPart); vec4 mvPosition=modelViewMatrix*vec4(position,1.); vV=-mvPosition.xyz; vN=normal; vW=vec3(0.); gl_Position=projectionMatrix*mvPosition; vec2 s=gl_Position.xy/gl_Position.w; s=floor(s*uGrid*.5+.5)/uGrid*2.; gl_Position.xy=s*gl_Position.w;
#include <clipping_planes_vertex>
}` };
// 一只小水獭。style: pixel / low / gloss / flat / real
export class Otter {
  constructor(style, o = {}) {
    this.style = style; this.g = new T.Group(); this.root = new T.Group(); this.g.add(this.root); this.h = o.h || .026; this.planes = []; this.o = o;
    if (style === 'low') {
      const L = lowParts(); this.parts = {}; this.grid = { value: new T.Vector2(640, 360) };
      for (const [k, geo, part] of [['H', 'H', -1], ['EL', 'EL', 0], ['ER', 'ER', 0], ['B', 'B', 1], ['AL', 'A1', 0], ['AL2', 'A2', 0], ['AR', 'A1', 0], ['AR2', 'A2', 0], ['LL', 'L', 0], ['LR', 'L', 0], ['TL', 'T', 0]]) {
        const m = new T.ShaderMaterial({ clipping: true, uniforms: { ...uni(), uL: { value: new V3() }, uPart: { value: part }, uTo: { value: new M4() }, uGrid: this.grid, uTx: { value: null } }, vertexShader: LOWM.v, fragmentShader: FHEAD + `uniform vec3 uBlue,uWhite,uBlack; uniform float uMouth;` + LOWF, side: T.DoubleSide }); m.uniforms.uBlue.value.set(k[0] === 'E' ? '#1a55d8' : '#2468f4');
        const e = new T.Mesh(L[geo], m); e.matrixAutoUpdate = false; e.frustumCulled = false; this.root.add(e); this.parts[k] = e;
      }
    } else {
      this.mats = makeMats(style); this.body = new T.Mesh(new T.BufferGeometry(), this.mats.body); this.body.frustumCulled = false; this.root.add(this.body);
      const blk = style === 'real' ? new T.MeshPhysicalMaterial({ color: '#07080d', roughness: .12, clearcoat: 1, clearcoatRoughness: .05 }) : new T.MeshBasicMaterial({ color: '#0B0D14' }), nos = style === 'real' ? new T.MeshPhysicalMaterial({ color: '#0a0b10', roughness: .3, clearcoat: .6 }) : blk, wht = new T.MeshBasicMaterial({ color: '#ffffff' });
      this.face = { eL: new T.Mesh(eyeG, blk), eR: new T.Mesh(eyeG, blk), n: new T.Mesh(eyeG, nos), hL: new T.Mesh(eyeG, wht), hR: new T.Mesh(eyeG, wht), nh: new T.Mesh(eyeG, wht), jL: new T.Mesh(new T.TorusGeometry(.036, .0095, 8, 24, Math.PI), blk), jR: null }; this.face.jR = new T.Mesh(this.face.jL.geometry, blk);
      this.fm = [blk, nos, wht]; for (const k in this.face) { this.face[k].matrixAutoUpdate = false; this.face[k].frustumCulled = false; this.root.add(this.face[k]); }
      this.hulls = []; const hull = (col, px, back, off, op = 1) => { const m = new T.ShaderMaterial({ clipping: true, transparent: op < 1, uniforms: { uHull: { value: px }, uBack: { value: back }, uOff: { value: new T.Vector2(...off) }, uRes: RES, uSnap: { value: 0 }, uL: { value: new V3() }, uC: { value: HEX(col) }, uO: { value: op } }, vertexShader: VERT(1), fragmentShader: FHEAD + `uniform vec3 uC; uniform float uO; void main(){${CLIP} gl_FragColor=vec4(uC,uO);}`, side: T.DoubleSide }); const e = new T.Mesh(this.body.geometry, m); e.frustumCulled = false; e.renderOrder = -1; this.root.add(e); this.hulls.push(e); return e; };
      if (style === 'pixel') hull('#0B0D14', 1.15, .0006, [0, 0]);
      if (style === 'flat') { hull('#ffffff', 9, .004, [0, 0]); hull('#0a1c50', 10, .008, [5, -8], .28); }
      if (style === 'real') { this.body.castShadow = this.body.receiveShadow = true; this.face.n.castShadow = true; }
    }
  }
  set(pose, pos, yaw = 0, o = {}) {
    const p = { ...REST, ...pose }; this.p = p; this.g.position.set(pos[0], pos[1], pos[2]); this.g.rotation.set(o.pitch || 0, yaw, o.roll || 0, 'YXZ'); const s = o.scale || 1; this.g.scale.setScalar(s); this.root.position.y = p.bob; this.root.scale.set(1 / Math.sqrt(p.sq), p.sq, 1 / Math.sqrt(p.sq)); this.g.visible = o.visible !== false; if (!this.g.visible) return this;
    if (this.style === 'low') {
      const b = bones(p), P = this.parts, st = (k, m, off) => { P[k].matrix.copy(m); P[k].material.uniforms.uTo.value.copy(off || new M4()); P[k].material.uniforms.uMouth.value = p.mouth; };
      st('H', b.H); st('EL', b.H); st('ER', b.H); st('B', b.B); st('AL', mul(b.AL, new M4().makeScale(1, p.aLl, 1))); st('AR', mul(b.AR, new M4().makeScale(1, p.aRl, 1))); st('LL', b.LL); st('LR', b.LR); st('TL', b.TL); st('AL2', mul(b.AL, tr(0, -.115 * p.aLl, 0), new M4().makeRotationX(-p.aLb))); st('AR2', mul(b.AR, tr(0, -.115 * p.aRl, 0), new M4().makeRotationX(-p.aRb)));
    } else {
      const key = JSON.stringify(p) + (o.h || this.h); if (key !== this.key) { this.key = key; this.body.geometry.dispose(); this.body.geometry = meshOtter(p, o.h || this.h); for (const h of this.hulls) h.geometry = this.body.geometry; }
      const H = this.body.geometry.userData.b.H, F = this.face, big = this.style === 'pixel' ? 1.42 : this.style === 'flat' ? 1.12 : 1.05, ey = Math.max(.12, 1 - p.blink), sc = (m, x, y, z, a, b, c, ry = 0) => { m.matrix.copy(H).multiply(tr(x, y, z)).multiply(new M4().makeRotationY(ry)).multiply(new M4().makeScale(a, b, c)); };
      const hp = p.happy > .5; F.eL.visible = F.eR.visible = !hp; F.hL.visible = F.hR.visible = !hp && p.blink < .4; F.jL.visible = F.jR.visible = hp;
      sc(F.eL, .128, .748, .222, .038 * big, .046 * big * ey, .024, .42); sc(F.eR, -.128, .748, .222, .038 * big, .046 * big * ey, .024, -.42); sc(F.hL, .128 + .012, .766, .2435, .0125 * big, .0135 * big, .008, .42); sc(F.hR, -.128 + .012, .766, .2435, .0125 * big, .0135 * big, .008, -.42); sc(F.jL, .128, .735, .238, big, big, 1, .42); sc(F.jR, -.128, .735, .238, big, big, 1, -.42);
      sc(F.n, 0, .690, .283, .042 * (big + .02), .028 * (big + .02), .026); sc(F.nh, -.010, .701, .3035, .012, .006, .006); F.nh.visible = this.style === 'gloss' || this.style === 'flat'; this.mats.body.uniforms.uMouth.value = p.mouth; this.mats.body.uniforms.uFeat.value = this.style === 'pixel' ? 1.7 : this.style === 'flat' ? 1.15 : 1; if (this.style === 'real') this.mats.body.userData.m = p.mouth;
    }
    return this;
  }
  clip(planes) { const P = planes || []; const ap = m => { m.clippingPlanes = P; }; if (this.style === 'low') for (const k in this.parts) ap(this.parts[k].material); else { ap(this.mats.body); this.fm.forEach(ap); this.hulls.forEach(h => ap(h.material)); } return this; }
}
