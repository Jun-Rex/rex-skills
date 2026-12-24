import * as THREE from 'three';
import {makeTimeline} from './timeline.js'; import {Look} from './look.js';
const P=await (await fetch('/params.json')).json(); const TL=makeTimeline(P); globalThis.WORDS=P.words; // 画面里能换的字，各镜头画图时直接用
const Q=new URLSearchParams(location.search), W=+Q.get('w')||1920,H=+Q.get('h')||1080,q=Q.get('q')||'full';
const r=new THREE.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});r.setPixelRatio(1);r.setSize(W,H);document.body.appendChild(r.domElement);
await Promise.all([document.fonts.load('700 40px "Noto Sans SC"','预计万人爸加油'),document.fonts.load('400 40px "Noto Sans SC"','预计万人爸加油'),document.fonts.load('400 40px "ZCOOL KuaiLe"','爸爸加油')]).catch(()=>{});await document.fonts.ready;
const look=new Look(r,W,H,q);
let cur=null;
async function load(id){ if(cur&&cur.id===id)return cur; if(cur){cur.scene.traverse(o=>{if(o.isMesh||o.isInstancedMesh||o.isPoints){o.geometry?.dispose?.()}if(o.isLight&&o.shadow?.map)o.shadow.map.dispose()});r.renderLists.dispose();cur=null}
  const m=await import(`/src/shots/${id}.js`);
  if(!m.shots?.[id])throw new Error('没有这个镜头 '+id);
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(35,W/H,.05,600); const info=TL.list.find(x=>x.id===id);
  const ctx={THREE,scene,camera,len:info.len,spb:TL.actSpb,fpb:TL.actSpb*P.fps,P,TL,q,cutSec:(a,b)=>(TL.toSong(info,b)-TL.toSong(info,a))*TL.spb}; const def=m.shots[id]; const st=await def.build(ctx)||{}; cur={id,scene,camera,ctx,def,st}; return cur }
window.TL=TL; window.info=()=>({...r.info.render});
window.renderShot=async(id,b,seed=0,rate=1/(TL.actSpb*P.fps))=>{ const s=await load(id); s.ctx.fpb=1/rate; const nx=(s.def.cues||[]).filter(c=>c.cut&&c.b>b+1e-6).reduce((m,c)=>Math.min(m,c.b),1e9)-1e-4; const L=s.st.look||{}; const n=q==='draft'?1:Math.max(1,Math.round((typeof s.def.mb==='function'?s.def.mb(b):s.def.mb)||1)); const t0=performance.now();
  s.def.update(s.st,b,s.ctx); look.render(s.scene,s.camera,s.st.look||{},seed,n,k=>{ if(n>1){s.def.update(s.st,Math.min(nx,b+k*.4*rate),s.ctx);s.scene.userData.whip=(s.st.look&&s.st.look.whip)||0} }); const gl=r.getContext();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4)); return performance.now()-t0 };
window.renderF=async F=>{const {shot,b,rate}=TL.at(F);return renderShot(shot.id,b,F+100,rate)};
window.grab=(type='image/png',qq)=>new Promise(res=>r.domElement.toBlob(async b=>{const a=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode.apply(null,a.subarray(i,i+32768));res(btoa(s))},type,qq));
window.ready=true;
