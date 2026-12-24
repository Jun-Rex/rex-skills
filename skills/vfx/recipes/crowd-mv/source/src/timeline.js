// 时间轴：全部由 params.json 推出来。帧号 0 = 第一帧。
export function makeTimeline(P){ // P 是 tools/arrange.mjs 按歌的速度排出来的
  const fpb = P.fps*60/P.bpm;            // 每拍多少帧（可为小数）
  const list=[]; let beat=0; const secs={};
  for(const s of P.sections){
    secs[s.id]={start:beat,name:s.name,feel:s.feel};
    for(const [id,len,map] of s.shots){ list.push({id,sec:s.id,start:beat,len,map:map||[[0,0],[len,len]],f0:Math.round(beat*fpb),f1:Math.round((beat+len)*fpb)}); beat+=len; }
    secs[s.id].end=beat; secs[s.id].f0=Math.round(secs[s.id].start*fpb); secs[s.id].f1=Math.round(beat*fpb);
  }
  const total=Math.round(beat*fpb);
  // 镜头里的动作按「动作拍」写（每分钟 designBpm 拍），map 把歌的拍换成动作拍：[[歌第几拍,动作第几拍],...]，中间匀速
  const conv=(M,x,i,o)=>{let k=0;while(k<M.length-2&&x>=M[k+1][i]-1e-9)k++;const a=M[k],b=M[k+1];return {v:a[o]+(x-a[i])*(b[o]-a[o])/(b[i]-a[i]),r:(b[o]-a[o])/(b[i]-a[i])}};
  const toAct=(s,x)=>conv(s.map,x,0,1).v, toSong=(s,b)=>conv(s.map,b,1,0).v;
  const at=(F)=>{ // 正片帧 -> {shot, b 动作拍, rate 每帧走多少动作拍}
    let s=list[0]; if(F>=total) s=list[list.length-1]; else for(const x of list) if(F>=x.f0) s=x;
    const c=conv(s.map,Math.max(F<0?-1e9:0,(F+.5)/fpb-s.start),0,1); return {shot:s, b:c.v, rate:c.r/fpb};
  };
  const barBeat=(b)=>{ const bb=P.beatsPerBar; b+=(bb-(P.pickupBeats||0)%bb)%bb; return {bar:Math.floor(b/bb+1e-6)+1, beat:+((b-Math.floor(b/bb+1e-6)*bb)+1).toFixed(2)}; };
  return {P,fpb,list,secs,total,totalBeats:beat,at,barBeat,toAct,toSong,spb:60/P.bpm,actSpb:60/(P.designBpm||P.bpm)};
}
