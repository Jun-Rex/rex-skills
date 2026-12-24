// 出最后那行字和每句字幕的透明底图，放在 工作/字/ 。由 finish.py 调用。
import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';import pw from 'playwright';import {serve} from './server.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),O=path.join(process.env.MV_WORK,'字'),J=JSON.parse(fs.readFileSync(path.join(O,'字.json')));
const s=await serve(root),b=await pw.chromium.launch(),g=await b.newPage({viewport:{width:1920,height:1080}});await g.goto(`http://127.0.0.1:${s.address().port}/index.html`,{waitUntil:'commit'});
const F=n=>`url(http://127.0.0.1:${s.address().port}/node_modules/@fontsource/noto-sans-sc/files/noto-sans-sc-${n}-700-normal.woff2)`;
const page=(css,h)=>g.setContent(`<!doctype html><meta charset=utf-8><style>@font-face{font-family:L;font-weight:700;src:${F('latin')}}@font-face{font-family:N;font-weight:700;src:${F('chinese-simplified')}}body{margin:0;width:1920px;height:${h}px;display:flex;align-items:center;justify-content:center;background:transparent}p{margin:0;${css}}</style><p></p>`);
const shot=async(t,f)=>{await g.evaluate(async t=>{document.querySelector('p').textContent=t;await document.fonts.load('700 66px L',t);await document.fonts.load('700 66px N',t);await document.fonts.ready},t);await g.screenshot({path:path.join(O,f),omitBackground:true})};
await page(`font:700 92px L,N;letter-spacing:.14em;padding-left:.14em;color:#fffaf0;transform:translateY(${J.offsetY}px);text-shadow:0 2px 6px rgba(70,30,5,.55),0 0 34px rgba(90,40,8,.55),0 0 90px rgba(110,50,10,.4)`,1080);await shot(J.line,'最后一行.png');
await g.setViewportSize({width:1920,height:J.h});await page('font:700 66px L,N;letter-spacing:.06em;padding-left:.06em;color:#fffaf0;-webkit-text-stroke:7px rgba(24,16,12,.72);paint-order:stroke fill;filter:drop-shadow(0 2px 7px rgba(0,0,0,.45))',J.h);
for(const [i,t] of J.captions.entries())await shot(t,`${i}.png`);
await b.close();s.close();
