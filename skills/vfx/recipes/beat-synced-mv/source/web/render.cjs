// 渲网页画面，--from 和 --to 两头都算。已有的帧跳过，断了再跑一遍就接着来。
// 由 render.sh 调用。--kind web 是网页段，crt 是老电脑屏幕里的 640×480 画面，big 是三维里大屏贴的那一张。
const { open } = require('./shot.cjs'), fs = require('fs'), path = require('path');
const a = {}; process.argv.slice(2).forEach((v, i, l) => { if (v.startsWith('--')) a[v.slice(2)] = l[i + 1]; });
(async () => {
  const kind = a.kind || 'web', w = +(a.w || 1920), h = +(a.h || 1080), out = path.resolve(a.out), sub = +(a.sub || 3); fs.mkdirSync(out, { recursive: true });
  const tl = JSON.parse(fs.readFileSync(path.join(process.env.MV_WORK, 'timeline.json'))), per = tl['每小节拍数'], at = f => f / tl.fps * tl.bpm / 60, F = q => Math.round(q * 60 / tl.bpm * tl.fps), ev = Object.fromEntries(tl['点'].map(d => [d[0], (d[1] - 1) * per + d[2] - 1]));
  let L = []; const add = (x, y, s = 1) => { for (let f = x; f < y; f += s) L.push(f); };
  if (kind === 'web') { if (a.frames) L = a.frames.split(',').map(Number); else add(+(a.from ?? F(ev['s2.穿屏'])), +(a.to ?? F(ev['s7.出屏']) - 1) + 1, +(a.step || 1)); } else if (kind === 'crt') { if (a.frames) L = a.frames.split(',').map(Number); else { add(0, F(ev['s2.穿屏'])); add(F(ev['s8.自亮']), F(tl['总小节'] * per)); } } else L = ['s6'];
  const name = f => path.join(out, f === 's6' ? 's6.png' : `f${String(f).padStart(4, '0')}.png`), good = p => { try { const b = fs.readFileSync(p); return b.length > 60 && b.subarray(-8, -4).toString() === 'IEND'; } catch { return false; } };
  L = L.filter(f => !good(name(f))); if (!L.length) return console.log(kind, '都有了');
  // 换年代前后和瀑布最快的那几拍多拍几格叠起来，跑出运动模糊
  const fast = b => [ev['s4.穿窗'], ev['s5.玻璃']].some(q => b > q - .55 && b < q - .06) || (b > ev['s5.滑5'] && b < ev['s6.急停'] - .02);
  let o = null, n = 0, t0 = Date.now(), tries = 0;
  while (L.length) { try { o ??= await open(`page.html?w=${w}&h=${h}&only=${kind === 'big' ? 5 : kind === 'crt' ? 1 : ''}`, w, h); const f = L[0]; let d;
      if (kind === 'crt') d = await o.p.evaluate(b => go('crt', b), at(f)); else d = await o.p.evaluate(([k, b, s]) => { go(k, b, s); return document.getElementById('c').toDataURL('image/png'); }, [kind, f === 's6' ? 0 : at(f), f !== 's6' && fast(at(f)) ? sub : 1]);
      fs.writeFileSync(name(f) + '.tmp', Buffer.from(d.split(',')[1], 'base64')); fs.renameSync(name(f) + '.tmp', name(f)); L.shift(); tries = 0; if (a.v) console.log(f, Date.now() - (globalThis.tt || t0)); globalThis.tt = Date.now(); if (++n % 40 === 0) console.log(kind, f, ((Date.now() - t0) / 1000 / n).toFixed(2), '秒/帧，还剩', L.length);
    } catch (e) { console.log('出错，重开：', String(e.message).slice(0, 300)); try { await o?.close(); } catch {} o = null; if (++tries > 3) process.exit(1); } }
  console.log(kind, n, '帧', ((Date.now() - t0) / 1000 / Math.max(1, n)).toFixed(2), '秒/帧'); await o?.close();
})();
