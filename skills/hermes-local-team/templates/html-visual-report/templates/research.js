const fields=['播放','点赞','收藏','评论','分享'];
const groups=['主样本','对照','待核'].filter(g=>D.rows.some(r=>r.group===g));
const mobile=matchMedia('(max-width: 800px)');
let visible=[], current=null, activeGroup=groups[0], expanded=false;
function metric(r,key){
  const v=r.metrics?.[key];
  return v==null?'—':((r.approx||[]).includes(key)?'约 ':'')+fmt(v);
}
const unique=k=>[...new Set(D.rows.map(r=>r[k]))];
const opts=arr=>arr.map(v=>'<option>'+e(v)+'</option>').join('');
const filter=(k,label)=>'<label class="select">'+
  '<select id="'+k+'" aria-label="'+label+'"><option value="">全部'+label+'</option>'+opts(unique(k))+'</select>'+icon('down')+'</label>';
const rowRef=id=>D.rows.find(r=>r.id===id);
const groupBar=()=>(groups.length===1?groups:[...groups,'全部']).map(g=>'<button data-g="'+g+'">'+g+' <span>'+D.rows.filter(r=>g==='全部'||r.group===g).length+'</span></button>').join('');
main.innerHTML='<div class="controls"><div class="tabs" id="groups" role="group" aria-label="样本范围">'+groupBar()+'</div>'+
 '<div class="searches">'+searchBox('搜标题、作者或关键词')+'</div></div>'+
 '<div class="desk"><section class="collection"><div class="filters">'+filter('platform','平台')+filter('form','类型')+
 '<label class="select"><select id="order" aria-label="排序方式"></select>'+icon('down')+'</label><span id="count" role="status"></span></div>'+
 '<div id="results"></div></section><aside id="detail" tabindex="-1" aria-label="样本详情"></aside></div>';
const results=$('results'), detail=$('detail');
function orders(){
  const v=$('order').value;
  const plat=$('platform').value;
  const valid=fields.filter(k=>D.rows.some(r=>r.platform===plat&&r.metrics?.[k]!=null));
  $('order').innerHTML=opts(['推荐顺序','最新发布','时长从短到长',...valid.map(k=>k+'从高到低')])+(!plat?'<option disabled>先选平台，再按数据排序</option>':'');
  if(Array.from($('order').options).some(o=>o.value===v))$('order').value=v;
}
function rowHTML(r){
  const id=e(r.id), order=$('order').value;
  const key=fields.find(k=>order.startsWith(k));
  const value=key?metric(r,key)+' '+key:r.seconds!=null?stamp(r.seconds):'时长未知';
  const info=[r.platform,r.author,r.date?.slice(5).replace('-','.')||'日期待核',r.form];
  if(activeGroup==='全部')info.push(r.group);
  const original=r.sources.find(s=>s.role==='原作'&&s.url);
  const jump=original?'<a class="original" href="'+e(original.url)+'" aria-label="看原作 · '+e(r.title)+'" title="打开原作" target="_blank" rel="noopener noreferrer">'+icon('out')+'</a>':'';
  return '<div class="entry"><button id="pick-'+id+'" class="row" data-id="'+id+'" aria-controls="detail" aria-pressed="false">'+
    '<span><strong>'+e(r.short||r.title)+'</strong><small>'+info.map(e).join(' · ')+'</small></span>'+
    '<span class="value">'+e(value)+'</span>'+(original?'':icon('next'))+'</button>'+jump+'</div>';
}
function detailHTML(r){
  return '<article><div class="byline">'+[r.author,r.platform,r.date||'日期待核',r.seconds!=null?stamp(r.seconds):''].filter(Boolean).map(e).join(' · ')+'</div>'+
   '<h2>'+e(r.title)+'</h2><div class="metrics">'+fields.map(k=>'<span>'+k+'<b>'+metric(r,k)+'</b></span>').join('')+'</div>'+
   note(r.group==='主样本'?'入选理由':r.group+'原因',r.reason)+
   note(r.basis==='标题'||r.basis==='标题与简介'?'从标题能看出什么':'观察',r.finding)+note('可以这样试',r.idea)+
   '<footer><h3>依据 · '+e(r.basis)+'</h3>'+sources(r.sources)+'</footer></article>';
}
function openRow(r,explicit=false){
  current=r;
  expanded=!!r&&(explicit||!mobile.matches);
  detail.hidden=!expanded;
  for(const b of results.querySelectorAll('.row'))selected(b,expanded&&b.dataset.id===r.id);
  if(!expanded)return;
  const n=visible.indexOf(r);
  detail.innerHTML='<div class="browse">'+button('dismiss','close','收起详情','收起')+'<span>'+ (n+1)+' / '+visible.length+'</span>'+
    button('prev','back','上一条')+button('next','next','下一条')+'</div>'+detailHTML(r);
  $('prev').disabled=n===0;$('next').disabled=n===visible.length-1;
  $('prev').onclick=()=>navigate(visible[n-1],'prev');
  $('next').onclick=()=>navigate(visible[n+1],'next');
  $('dismiss').onclick=closeDetail;
  if(mobile.matches){
    results.querySelector('[data-id="'+r.id+'"]').parentElement.after(detail);
    focusTop(detail)
  }else if(explicit){
    if(detail.getBoundingClientRect().top<0||detail.getBoundingClientRect().top>innerHeight*.6)detail.scrollIntoView({block:'start'});
  }
}
function closeDetail(){
  if(!mobile.matches)return;
  detail.hidden=true; expanded=false;
  const b=$('pick-'+current.id);selected(b,false);b.focus();
  history.replaceState(null,'',location.href.split('#')[0]);
}
function navigate(r,where){
  if(!r)return;
  if(location.hash!=='#sample-'+r.id)history.pushState(null,'','#sample-'+r.id);
  openRow(r,true);
  if(!mobile.matches){
    const b=$('pick-'+r.id), rect=b.getBoundingClientRect();
    if(rect.top<0||rect.bottom>innerHeight)b.scrollIntoView({block:'nearest'});
    if(where)($(where).disabled?detail:$(where)).focus({preventScroll:true})
  }
}
function refresh(target=null){
  document.querySelectorAll('[data-g]').forEach(b=>selected(b,b.dataset.g===activeGroup));
  const term=$('query').value.toLowerCase().trim(),order=$('order').value;
  const key=fields.find(k=>order.startsWith(k));
  const matches=D.rows.filter(r=>
   ['platform','form'].every(k=>!$(k).value||r[k]===$(k).value)&&
   [r.title,r.short,r.author,r.form,r.finding,r.idea,r.platform,r.reason].join(' ').toLowerCase().includes(term));
  visible=matches.filter(r=>activeGroup==='全部'||activeGroup===r.group);
  document.querySelectorAll('[data-g]').forEach(b=>{
    b.querySelector('span').textContent=matches.filter(r=>b.dataset.g==='全部'||b.dataset.g===r.group).length;
  });
  if(order==='最新发布')visible.sort((a,b)=>(b.date||'').localeCompare(a.date||''));
  if(order==='时长从短到长')visible.sort((a,b)=>(a.seconds??Infinity)-(b.seconds??Infinity));
  if(key)visible.sort((a,b)=>(b.metrics?.[key]??-1)-(a.metrics?.[key]??-1));
  $('count').textContent=visible.length+' 条';
  $('order').style.width=order.length>5?'9em':'6.5em';
  if(detail.parentNode===results)main.querySelector('.desk').append(detail);
  results.innerHTML=visible.length?visible.map(rowHTML).join(''):empty();
  if(!visible.length){
    if(matches.length){
      results.innerHTML='<div class="empty">本组没有匹配项<button id="other" class="link">看其他组的 '+matches.length+' 条</button></div>';
      $('other').onclick=()=>{activeGroup='全部';refresh()};
    }else $('reset').onclick=()=>reset()
  }
  openRow(target||visible[0],!!target);
  if(!target&&location.hash.startsWith('#sample-'))history.replaceState(null,'',location.href.split('#')[0]);
}
function reset(r){
  $('platform').value=$('form').value=$('query').value='';
  orders();$('order').selectedIndex=0;
  activeGroup=r?.group||groups[0];refresh(r);
}
$('groups').onclick=ev=>{const b=ev.target.closest('button');if(b){activeGroup=b.dataset.g;refresh()}};
$('query').oninput=()=>refresh();
$('platform').onchange=()=>{orders();refresh()};
$('form').onchange=$('order').onchange=()=>refresh();
results.onclick=ev=>{const b=ev.target.closest('.row');if(b){if(mobile.matches&&expanded&&b.dataset.id===current.id)closeDetail();else navigate(rowRef(b.dataset.id))}};
document.addEventListener('keydown',ev=>{
  if(ev.key==='Escape'&&expanded&&mobile.matches&&ev.target!==$('query'))closeDetail();
  if(!ev.target.closest('.row')||!['ArrowDown','ArrowUp'].includes(ev.key))return;
  ev.preventDefault();
  const r=visible[visible.indexOf(rowRef(ev.target.closest('.row').dataset.id))+(ev.key==='ArrowDown'?1:-1)];
  if(r){navigate(r);$('pick-'+r.id).focus({preventScroll:true})}
});
function fromHash(){
  const r=rowRef(location.hash.slice(8));
  if(r&&visible.includes(r))openRow(r,true);else reset(r);
  if(r&&!mobile.matches)$('pick-'+r.id).scrollIntoView({block:'nearest'});
}
window.addEventListener('popstate',fromHash);
mobile.addEventListener('change',()=>{main.querySelector('.desk').append(detail); openRow(current)});
fromHash();
printable(D.rows.map(r=>'<section><h3>'+e(r.group)+' · '+e(r.form)+'</h3>'+detailHTML(r)+'</section>').join(''));
