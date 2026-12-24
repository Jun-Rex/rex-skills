// 按这首歌的速度排镜头：每个镜头占几拍，里面每一刀落在哪一拍。写进 工作/params.json 。由 render.sh 调用，不用自己跑。
// 规矩：刀口只落在整拍或半拍上，能落整拍就不落半拍；「炸开」一定从小节的头一拍起；快歌占的拍子多，慢歌少，每个镜头的秒数差不多。
import fs from 'fs';import path from 'path';import {fileURLToPath,pathToFileURL} from 'url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),W=process.env.MV_WORK,F=JSON.parse(fs.readFileSync(path.join(root,'film.json')));const [bpm,hand]=[+process.argv[2],process.argv[3]];
const HAND=hand&&fs.existsSync(hand)?JSON.parse(fs.readFileSync(hand)):{}; // 自己手排的：{"镜头名":{"拍数":6,"刀口":[[歌第几拍,动作第几拍],…]}}
const GAP=.5*60/bpm>=.28?.5:1; // 两刀至少隔这么久，再短就看不清
const cutsOf=async id=>{const m=await import(pathToFileURL(path.join(root,'src/shots',id+'.js')));return [...new Set((m.shots[id].cues||[]).filter(c=>c.cut&&c.b>1e-6).map(c=>c.b))].sort((a,b)=>a-b)};
// 把一串理想位置挪到半拍格子上：整体挪得最少，顺序不乱，两头钉死
function snap(ideal,len){const N=Math.round(len*2),g=Math.round(GAP*2),n=ideal.length;const cost=(k,i)=>(i/2-ideal[k])**2+(i%2?.3:0);let D=[new Map([[0,[0,null]]])];
 for(let k=1;k<n;k++){const m=new Map();for(let i=k===n-1?N:k*g;i<=(k===n-1?N:N-(n-1-k)*g);i++){let b=null;for(const [j,[c]] of D[k-1])if(i-j>=g&&(!b||c+cost(k,i)<b[0]))b=[c+cost(k,i),j];if(b)m.set(i,b)}D.push(m)}
 let i=N;const out=[i/2];for(let k=n-1;k>0;k--){const e=D[k].get(i);if(!e)return null;i=e[1];out.unshift(i/2)}return out}
const secs=[];
for(const s of F.sections){const L=[];
 for(const [id,sec,act] of s.shots){const pts=F.点[id]||[0,...(await cutsOf(id)).filter(c=>c<act-1e-6),act].map(c=>[c,c]);const need=(pts.length-1)*GAP;L.push({id,act,pts,want:sec*bpm/60,min:Math.max(1,Math.ceil(need-1e-9)),fix:HAND[id]})}
 for(const x of L)x.len=x.fix?.拍数??Math.max(x.min,Math.round(x.want));
 // 一段凑成整的拍数，哪个镜头改一拍最不显就改哪个
 for(let guard=0;guard<40;guard++){const t=L.reduce((a,x)=>a+x.len,0),r=t%s.multiple;if(!r)break;const up=r>=s.multiple/2||L.every(x=>x.fix||x.len<=x.min),d=up?1:-1;const c=L.filter(x=>!x.fix&&(up||x.len>x.min)).sort((a,b)=>Math.abs((a.len+d)/a.want-1)-Math.abs((b.len+d)/b.want-1))[0];if(!c)break;c.len+=d}
 secs.push({id:s.id,name:s.name,shots:L.map(x=>{if(x.fix?.刀口)return [x.id,x.len,x.fix.刀口];const e=x.pts[x.pts.length-1][1],p=snap(x.pts.map(v=>v[1]*x.len/e),x.len);if(!p)throw new Error(`${x.id} 排不下，拍数给多一点`);return [x.id,x.len,p.map((v,i)=>[v,x.pts[i][0]])]})})}
const before=secs.slice(0,4).flatMap(s=>s.shots).reduce((a,x)=>a+x[1],0),after=secs.slice(4).flatMap(s=>s.shots).reduce((a,x)=>a+x[1],0),pickup=before%F.beatsPerBar;
fs.mkdirSync(W,{recursive:true});fs.writeFileSync(path.join(W,'plan.json'),JSON.stringify({bpm,designBpm:F.designBpm,fps:F.fps,beatsPerBar:F.beatsPerBar,pickupBeats:pickup,sections:secs,before,after},null,1));
