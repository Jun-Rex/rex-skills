// 十二扇悬浮窗口的内容，由 render.sh 调用。已有的跳过，断了再跑就接着。
const fs = require('fs'), path = require('path'), http = require('http');
const pw = require('playwright');
const SRC = path.resolve(__dirname, '..'), OUT = path.join(process.env.MV_WORK, '窗口'), MIME = { '.html': 'text/html', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.woff': 'font/woff' };
const pad = (n, w) => String(n).padStart(w, '0');
(async () => {
  const T0 = Date.now(), srv = http.createServer((q, s) => { const u = decodeURIComponent(q.url.split('?')[0]), f = u === '/timeline.json' ? path.join(process.env.MV_WORK, 'timeline.json') : u.startsWith('/node_modules/') ? path.join(process.env.MV_NODE_MODULES, u.slice(14)) : path.join(SRC, u); if (u.includes('..') || !fs.existsSync(f)) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s); }).listen(0, '127.0.0.1');
  await new Promise(r => srv.on('listening', r)); const url = `http://127.0.0.1:${srv.address().port}/windows/windows.html`;
  const open = async () => { const b = await pw.chromium.launch({ args: ['--no-proxy-server'] }), p = await b.newPage({ viewport: { width: 660, height: 420 } }); p.on('pageerror', e => console.error('页面出错', e.message)); await p.goto(url); await p.waitForFunction('window.ready', null, { timeout: 120000 }); return [b, p]; };
  const wins = (process.env.WIN || [...Array(12).keys()].join()).split(',').map(Number), jobs = []; let first = await open(); const { N } = await first[1].evaluate('meta');
  for (const w of wins) { const d = path.join(OUT, 'w' + pad(w, 2)); fs.mkdirSync(d, { recursive: true }); for (let k = 0; k < N; k++) { const f = path.join(d, pad(k, 4) + '.png'); if (process.env.FORCE || !fs.existsSync(f) || fs.statSync(f).size < 500) jobs.push([w, k, f]); } }
  let n = 0, i = 0; const run = async ([b, p]) => { while (i < jobs.length) { const j = jobs.slice(i, i += 8), r = await p.evaluate(a => a.map(([w, k]) => draw(w, k)), j); r.forEach((s, q) => { fs.writeFileSync(j[q][2] + '.tmp', Buffer.from(s, 'base64')); fs.renameSync(j[q][2] + '.tmp', j[q][2]); }); n += j.length; } await b.close(); };
  await Promise.all([run(first), ...(jobs.length > 60 ? [open().then(run), open().then(run)] : [])]);
  srv.close(); console.log(`渲完 ${n} 张，跳过 ${wins.length * N - jobs.length} 张，用时 ${((Date.now() - T0) / 1000).toFixed(1)} 秒`);
})().catch(e => { console.error(e); process.exit(1); });
