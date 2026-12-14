/* Select photos for a reel with a fixed running time. */
(function(root){
  'use strict';

  function plan(duration,interval,mode,cells,batch){
    if(!Number.isFinite(duration) || duration<1 || duration>60 ||
        !Number.isFinite(interval) || interval<.5 || interval>10) return null;
    const total=Math.round(duration*10), spacing=Math.round(interval*10);
    const spans=Array(Math.floor(total/spacing)).fill(spacing);
    const tail=total%spacing;
    if(tail && tail<5 && spans.length){
      const pair=spans.pop()+tail;
      spans.push(Math.floor(pair/2),Math.ceil(pair/2));
    }else if(tail) spans.push(tail);
    const count=mode==='shuffle' ? cells+(spans.length-1)*batch : spans.length*cells;
    return {duration:total/10,interval:spacing/10,spans:spans.map(span=>span/10),count,cells,batch};
  }

  function select(pool,count,order,locked=[],random=Math.random){
    const fixed=[...new Set(locked)].filter(index=>index>=0 && index<pool.length);
    if(fixed.length>count || pool.length<count) return null;
    const kept=new Set(fixed);
    if(order==='random'){
      const free=pool.map((_,index)=>index).filter(index=>!kept.has(index));
      const chosen=[...fixed];
      while(chosen.length<count){
        const index=Math.floor(random()*free.length);
        chosen.push(free[index]);
        free[index]=free.at(-1);
        free.pop();
      }
      for(let i=chosen.length-1;i>0;i--){
        const j=Math.floor(random()*(i+1));
        [chosen[i],chosen[j]]=[chosen[j],chosen[i]];
      }
      return chosen;
    }
    // Pool indices are already sorted by capture date. Sample across its full span.
    const available=[];
    for(let i=0;i<count;i++){
      const start=Math.floor(i*pool.length/count),end=Math.floor((i+1)*pool.length/count);
      if(!fixed.some(index=>index>=start && index<end)) available.push([start,end]);
    }
    const remaining=count-fixed.length;
    for(let i=0;i<remaining;i++){
      const [start,end]=available[Math.floor((i+.5)*available.length/remaining)];
      kept.add(start+Math.floor(random()*(end-start)));
    }
    return [...kept].sort((a,b)=>a-b);
  }

  root.PuyoReelTimed={plan,select};
})(globalThis);
