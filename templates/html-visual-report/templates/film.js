const seg=D.segments, lines=D.transcript||[], cuts=D.cuts||[];
let mode='segments', active=0, line=-1, now=0, loop=null, ready=false, objectURL=null, follow=true;
const range=(s)=>stamp(s.start,true)+' – '+stamp(s.end,true);
const thumb=s=>s.thumb?'<img alt="" src="'+s.thumb+'">':'';
const locate=(list,t)=>{
  let low=0,high=list.length;
  while(low<high){const mid=(low+high)>>1;if(list[mid].start<=t)low=mid+1;else high=mid}
  return low-1;
};
main.innerHTML='<section class="viewer"><div id="screen"><video playsinline controls preload="metadata" aria-label="原片"></video><div id="fallback" hidden></div></div>'+
 '<div id="toolbar"><span id="clock"></span>'+button('openCues','list','跳到段落','段落')+''+button('prev','prev','上一段')+button('again','replay','从本段开始播放','重播')+button('loop','loop','循环本段','循环')+button('next','skip','下一段')+'</div>'+
 '<div id="track" aria-label="按时间比例排列的段落"></div><div id="analysis" tabindex="-1"></div></section>'+
 '<section class="cues" aria-label="时间轴"><div class="cueHead"><div class="tabs"><button id="parts">段落 <span>'+seg.length+'</span></button>'+
 (lines.length?'<button id="lines">逐句 <span>'+lines.length+'</span></button>':'')+'</div>'+button('follow','locator','定位到当前行','定位')+'</div>'+
 searchBox(lines.length?'搜段落或台词':'搜段落')+'<div id="cueList"></div></section>';
const v=main.querySelector('video'), rail=$('cueList'), fb=$('fallback');
const initial=D.media;
const cueLayout=matchMedia('(max-width: 800px)');
if(seg[0].thumb)v.poster=seg[0].thumb;
$('track').innerHTML=seg.map((s,i)=>'<button data-to="'+s.start+'" aria-label="'+e(stamp(s.start,true)+' '+s.title)+'" title="'+e(s.title)+'" style="flex-grow:'+(s.end-s.start)+'"></button>').join('');
const hits=(s)=>lines.filter(t=>t.start>=s.start&&t.start<s.end);
function details(s){
  return '<div class="sceneHeading"><h2>'+e(s.title)+'</h2><span>'+e(range(s))+'</span></div>'+
    note('画面与口播',s.seen)+note('剪法',s.logic)+note('可以这样试',s.idea);
}
function timed(t,text){
  return '<button class="seek" data-to="'+t+'"><time>'+stamp(t,true)+'</time>'+e(text)+'</button>'
}
function analysis(){
  const s=seg[active], take=cuts.filter(t=>t>=s.start&&t<s.end), text=hits(s);
  const extras=take.length||text.length;
  $('analysis').innerHTML=details(s)+(extras?'<details><summary>'+[text.length?text.length+' 句转稿':'',take.length?take.length+' 个画面变化候选':''].filter(Boolean).join(' · ')+'</summary>'+
   text.map(t=>timed(t.start,t.text)).join('')+(take.length?'<div class="cutlist">'+take.map(t=>timed(t,'')).join('')+'</div>':'')+'</details>':'');
  $('prev').disabled=active===0;
  $('next').disabled=active===seg.length-1;
  [...$('track').children].forEach((b,i)=>b.setAttribute('aria-current',i===active?'true':'false'));
  if(!ready&&s.thumb)v.poster=s.thumb;
}
function highlight(force=false){
  const idx=mode==='segments'?active:line;
  const current=rail.querySelector('[aria-current="true"]'), dest=$('cue-'+idx);
  if(current!==dest){
    current?.setAttribute('aria-current','false');dest?.setAttribute('aria-current','true');
  }
  if(!dest||(!follow&&!force)||(!force&&current===dest))return;
  const r=rail.getBoundingClientRect(), b=dest.getBoundingClientRect();
  if(force||b.top<r.top||b.bottom>r.bottom)rail.scrollTop+=b.top-r.top-(r.height-b.height)/2;
}
function draw(){
  const q=$('query').value.trim().toLowerCase();
  const isSeg=mode==='segments';
  selected($('parts'),isSeg); if(lines.length)selected($('lines'),!isSeg);
  const items=isSeg?seg:lines;
  rail.innerHTML=items.map((s,i)=>{
    if(q&&!(isSeg?[s.title,s.seen,s.idea,s.logic,...hits(s).map(x=>x.text)]:[s.text,s.orig]).join(' ').toLowerCase().includes(q))return '';
    return '<button id="cue-'+i+'" class="cue '+(isSeg?'':'line')+'" data-to="'+s.start+'">'+
       (isSeg?thumb(s):'')+'<span>'+e(s.title||s.text)+'</span><time>'+stamp(s.start,true)+'</time></button>';
  }).join('')||empty();
  if($('reset'))$('reset').onclick=()=>{$('query').value='';draw()};
  rail.scrollTop=0; highlight(!q);
}
function sync(t,force=false){
  now=Math.max(0,Math.min(D.duration,t));
  const index=Math.max(0,locate(seg,now+.0001)), n=locate(lines,now+.0001);
  const cue=n>=0&&now<lines[n].end?n:-1;
  const changed=index!==active||cue!==line;
  if(index!==active){active=index;analysis()}
  line=cue;
  $('clock').textContent=stamp(now,true)+' / '+stamp(D.duration);
  if(changed||force)highlight();
}
function loopOff(){loop=null;selected($('loop'),false)}
function play(){
  if(!ready)return;
  v.play().catch(()=>{if(v.error)fallback('浏览器无法解码，请选用 H.264 / AAC 版本。')});
}
function jump(t,start=false,hash=true){
  if(t<0||t>=D.duration)return;
  if(loop!==null&&(t<seg[loop].start||t>=seg[loop].end))loopOff();
  if(ready)v.currentTime=t;
  sync(t,true);
  if(hash)history.replaceState(null,'','#t='+t);
  if(start)play();
}
let ticket;
function tick(){
  if(ready&&loop!==null&&v.currentTime>=seg[loop].end-.01){
    v.currentTime=seg[loop].start;
  }
  if(ready)sync(v.currentTime);
  if(!v.paused)ticket=requestAnimationFrame(tick);
}
function fallback(msg){
  ready=false;loopOff();
  $('loop').disabled=$('again').disabled=true;
  fb.hidden=false;
  fb.innerHTML='<span>'+e(msg)+'</span><label class="file">选择本机原片<input id="videoFile" type="file" accept="video/*"></label>';
  $('videoFile').onchange=ev=>{
    const f=ev.target.files[0];if(!f)return;
    if(objectURL)URL.revokeObjectURL(objectURL);
    objectURL=URL.createObjectURL(f);v.src=objectURL
  };
}
v.addEventListener('loadedmetadata',()=>{
  if(!Number.isFinite(v.duration)||Math.abs(v.duration-D.duration)>.5){
    v.pause();v.removeAttribute('src');v.load();fallback('所选视频时长不符，请核对版本。');return
  }
  ready=true;fb.hidden=true;$('loop').disabled=$('again').disabled=false;
  if(now)v.currentTime=now;
});
v.addEventListener('error',()=>fallback('无法读取视频。可重新选择兼容的原片。'));
v.addEventListener('playing',()=>{cancelAnimationFrame(ticket);tick()});
v.addEventListener('pause',()=>{cancelAnimationFrame(ticket);if(ready)sync(v.currentTime)});
v.addEventListener('seeking',()=>{
  if(!ready)return;
  if(loop!==null&&(v.currentTime<seg[loop].start-.01||v.currentTime>=seg[loop].end))loopOff();
  sync(v.currentTime);
});
v.addEventListener('ended',()=>{if(loop!==null)jump(seg[loop].start,true);else sync(D.duration)});
$('loop').onclick=()=>{
  if(loop!==null){loopOff();return}
  loop=active;selected($('loop'),true);jump(seg[active].start,true);
};
$('again').onclick=()=>jump(seg[active].start,true);
$('openCues').onclick=()=>{follow=true;$('query').value='';draw();focusTop($('parts'))};
$('prev').onclick=()=>{follow=true;if(active)jump(seg[active-1].start)};
$('next').onclick=()=>{follow=true;if(active<seg.length-1)jump(seg[active+1].start)};
$('follow').onclick=()=>{follow=true;$('query').value='';draw();highlight(true)};
$('parts').onclick=()=>{mode='segments';follow=true;draw()};
if(lines.length)$('lines').onclick=()=>{mode='transcript';follow=true;draw()};
$('query').oninput=()=>{follow=!$('query').value;draw()};
for(const name of ['wheel','touchstart'])rail.addEventListener(name,()=>{follow=false},{passive:true});
main.addEventListener('click',ev=>{
  const b=ev.target.closest('[data-to]');if(!b)return;
  follow=!$('query').value;
  jump(Number(b.dataset.to));
  if(rail.contains(b)&&cueLayout.matches&&ev.detail>0)$('screen').scrollIntoView({block:'start'});
});
rail.onkeydown=ev=>{
  if(!['ArrowDown','ArrowUp'].includes(ev.key))return;
  const dest=ev.target[ev.key==='ArrowDown'?'nextElementSibling':'previousElementSibling'];
  if(dest){ev.preventDefault();dest.focus();dest.click()}
};
function byHash(){
  const m=location.hash.match(/^#t=([0-9.]+)$/);
  if(m&&Number(m[1])>=0&&Number(m[1])<D.duration)jump(Number(m[1]),false,false)
}
loopOff();analysis();draw();sync(0,true);byHash();
window.addEventListener('hashchange',byHash);
if(initial)v.src=initial;else fallback('当前为分段阅读模式。');
printable(seg.map(s=>'<article>'+thumb(s)+details(s)+'<p>'+hits(s).map(x=>e(x.text)).join(' ')+'</p></article>').join(''));
