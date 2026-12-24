import http from 'http';import fs from 'fs';import path from 'path';
const MIME={'.js':'text/javascript','.mjs':'text/javascript','.html':'text/html','.json':'application/json','.woff2':'font/woff2'};
// 源码从 root 出，/params.json 从工作文件夹出
export function serve(root,port=0){return new Promise(r=>{const s=http.createServer((q,a)=>{const u=decodeURIComponent(q.url.split('?')[0]),f=u==='/params.json'?path.join(process.env.MV_WORK,'params.json'):path.join(root,u);if(u.includes('..')||!fs.existsSync(f)||fs.statSync(f).isDirectory()){a.writeHead(404);return a.end()}a.writeHead(200,{'content-type':MIME[path.extname(f)]||'application/octet-stream','cache-control':'no-store'});fs.createReadStream(f).pipe(a)}).listen(port,'127.0.0.1',()=>r(s))})}
// Linux 上用处理器算画面，不用显卡；苹果电脑上没有那一套，用它自己的显卡
export const GL=process.platform==='darwin'?['--use-angle=metal']:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'];
