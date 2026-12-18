function chapter(c){
  const max=Math.max(0,...(c.chart||[]).map(v=>v.value));
  const chart=c.chart?'<figure><figcaption>'+e(c.caption||c.unit)+'</figcaption>'+c.chart.map(v=>'<div class="bar"><span>'+e(v.name)+'</span><i><b style="width:'+(max?v.value/max*100:0)+'%"></b></i><strong>'+fmt(v.value)+' '+e(c.unit)+'</strong></div>').join('')+'</figure>':'';
  return '<article><h2>'+e(c.title)+'</h2><p class="lead">'+e(c.lead)+'</p>'+chart+(c.body||[]).map(n=>note(n.title,n.text)).join('')+'<footer>'+sources(c.sources)+'</footer></article>';
}
main.innerHTML='<nav aria-label="章节">'+D.chapters.map((c,i)=>'<a href="#part-'+(i+1)+'">'+e(c.title)+icon('next')+'</a>').join('')+'</nav><div id="chapter" tabindex="-1"></div>';
function showChapter(){
  const idx=Number(location.hash.match(/^#part-(\d+)$/)?.[1])-1;
  const i=D.chapters[idx]?idx:0;
  main.querySelectorAll('nav a').forEach((a,n)=>a.setAttribute('aria-current',n===i?'page':'false'));
  $('chapter').innerHTML=chapter(D.chapters[i]);
  if(location.hash&&window.innerWidth<780)focusTop($('chapter'));
}
window.addEventListener('hashchange',showChapter);
showChapter();
printable(D.chapters.map(chapter).join(''));
