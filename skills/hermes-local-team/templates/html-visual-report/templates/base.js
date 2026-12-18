const $ = id => document.getElementById(id);
const D = JSON.parse($('payload').textContent);
$('payload').remove();
const e = value => String(value ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icons={
  search:'<circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/>',
  back:'<path d="m15 5-7 7 7 7"/>',next:'<path d="m9 5 7 7-7 7"/>',
  close:'<path d="M5 5l14 14M19 5 5 19"/>',out:'<path d="M7 17 18 6m-10 0h10v10"/>',
  down:'<path d="m5 9 7 7 7-7"/>',up:'<path d="m5 15 7-7 7 7"/>',
  loop:'<path d="m15 2 4 4-4 4M19 6H8a5 5 0 0 0-5 5m6 11-4-4 4-4m-4 4h11a5 5 0 0 0 5-5"/>',
  prev:'<path d="M5 5v14M19 5 9 12l10 7Z"/>',skip:'<path d="M19 5v14M5 5l10 7-10 7Z"/>',
  replay:'<path d="M3 12a9 9 0 1 0 2-6L3 8m0-6v6h6"/>',
  list:'<path d="M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1"/>',
  locator:'<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>'
};
const icon=k=>'<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+icons[k]+'</svg>';
const button=(id,k,label,txt='')=>'<button class="tool" id="'+id+'" aria-label="'+e(label)+'" title="'+e(label)+'">'+icon(k)+e(txt)+'</button>';
const fmt=x=>Number(x).toLocaleString('zh-CN',{maximumFractionDigits:2});
const stamp=(t,fine=false)=>{
  if(t==null)return '时长未知';
  const ticks=Math.round(t*(fine?10:1)), s=Math.floor(ticks/(fine?10:1)), h=Math.floor(s/3600);
  const part=n=>String(n).padStart(2,'0');
  return (h?h+':':'')+part(Math.floor(s/60)%60)+':'+part(s%60)+(fine?'.'+ticks%10:'');
};
const note=(title,text)=>text?'<div class="note"><h3>'+e(title)+'</h3><p>'+e(text)+'</p></div>':'';
const sources=items=>items.map(s=>'<div class="source"><span>'+e(s.role)+'</span><div>'+
 (s.url?'<a href="'+e(s.url)+'" rel="noopener noreferrer" target="_blank">'+e(s.label)+icon('out')+'</a>':'<strong>'+e(s.label)+'</strong>')+
 '<small>'+e([s.date,s.at,s.reason].filter(Boolean).join(' · '))+'</small></div></div>').join('');
const searchBox=hint=>'<label class="search">'+icon('search')+'<input autocomplete="off" type="search" id="query" aria-label="'+e(hint)+'" placeholder="'+e(hint)+'"></label>';
const empty=()=>'<div class="empty">没有匹配项<button class="link" id="reset">清除筛选</button></div>';
const kind={research:'视频调研',film:'视频拉片',brief:'对比简报'};
$('kind').textContent=D.label||kind[D.type];
$('asof').textContent=(D.snapshot?'存档 · ':'')+D.date.replaceAll('-','.');
$('summary').textContent=D.summary;
document.body.classList.add(D.type);
const main=$('main'), method=$('method'), toggler=$('methodBtn');
method.innerHTML=D.method.map(m=>note(m.title,m.text)).join('')+(D.type==='film'?sources(D.sources):'');
function setMethod(on){
  method.hidden=!on;
  toggler.setAttribute('aria-expanded',String(on));
  toggler.innerHTML=(on?'收起':D.type==='research'?'来源与缺口':D.type==='film'?'分析依据':'统计口径')+icon(on?'up':'down');
}
setMethod(false);
toggler.onclick=()=>setMethod(method.hidden);
document.addEventListener('keydown',ev=>{
  if(ev.key==='Escape'&&!method.hidden){setMethod(false);toggler.focus()}
  if(ev.key==='/' && $('query')&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey&&!['INPUT','TEXTAREA','SELECT'].includes(ev.target.tagName)){
    ev.preventDefault();$('query').focus()
  }
});
const selected=(el,v)=>el.setAttribute('aria-pressed',String(v));
const focusTop=el=>{el.focus({preventScroll:true});el.scrollIntoView({block:'start'})};
function printable(html){$('printAll').innerHTML=html}
