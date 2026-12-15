/* Shared by PuyoReel's samples and Vlog-Studio's preview/export renderer. */
(function(root){
  'use strict';
  const moods=[
    {id:'reel_natural',name:'ナチュラル',icon:'🕊️',note:'静か・やさしいフェード',seconds:2.5,filter:'clean',filterIntensity:100,transition:'fade',duration:.5,motion:'still'},
    {id:'reel_archive',name:'きちっと記録',icon:'▦',note:'動かさず・きっぱりカット',seconds:1.5,filter:'faded',filterIntensity:85,transition:'none',duration:0,motion:'still'},
    {id:'reel_film',name:'フィルムの記憶',icon:'🎞️',note:'わずかな揺れ・粒子と光',seconds:3,filter:'vintage',filterIntensity:90,transition:'fade',duration:.65,motion:'film'},
    {id:'reel_night',name:'夜カフェ',icon:'🌙',note:'静かな陰影・ゆっくり溶け込む',seconds:3,filter:'dark-cinema',filterIntensity:85,transition:'fade',duration:.9,motion:'still'},
    {id:'reel_pop',name:'はじけるポップ',icon:'💖',note:'小さく跳ねる・元気に登場',seconds:1,filter:'vivid',filterIntensity:120,transition:'fade',duration:.38,motion:'still',bounce:'popMood'},
    {id:'reel_sunshine',name:'陽だまり',icon:'☀️',note:'暖かい色・軽く横へ流れる',seconds:2,filter:'warm',filterIntensity:85,transition:'slide-left',duration:.5,motion:'drift'},
    {id:'reel_slime',name:'ぷよっと',icon:'🫧',note:'横に伸びる・ぷにっと収まる',seconds:2,filter:'tokimeki',filterIntensity:85,transition:'fade',duration:.7,motion:'still',bounce:'slime'},
    {id:'reel_cinema',name:'余韻シネマ',icon:'🎬',note:'ゆっくり近づく・長い余韻',seconds:4,filter:'cinema',filterIntensity:90,transition:'fade',duration:1.2,motion:'zoom'}
  ];
  const aliases={photo_airy:'reel_natural',town_walk:'reel_natural',daily_log:'reel_natural',story_light:'reel_natural',photo_grid:'reel_archive',photo_film:'reel_film',travel_bookmark:'reel_film',night_cafe:'reel_night',oshi_event:'reel_pop',marche:'reel_sunshine'};
  const resolve=id=>moods.find(m=>m.id===(aliases[id]||id));
  const canonical=id=>id?(resolve(id)?.id||'reel_natural'):'';
  const sceneTransitions={
    auto:{label:'雰囲気に合わせる'},
    fade:{label:'フェード',type:'fade',duration:.5},
    flip:{label:'横にクルッ',type:'flip',duration:.7},
    zoom:{label:'ズーム',type:'zoom',duration:.6},
    black:{label:'暗転',type:'black',duration:.7},
    white:{label:'ホワイトアウト',type:'white',duration:.7},
    'slide-left':{label:'横スライド',type:'slide-left',duration:.5},
    'slide-up':{label:'縦スライド',type:'slide-up',duration:.5},
    page:{label:'ページめくり',type:'page',duration:.7},
    jelly:{label:'ぷよっと',type:'fade',duration:.7,bounce:'slime'},
    none:{label:'カット',type:'none',duration:0}
  };
  function boundary(mood,clip,next,index){
    const m=resolve(mood.id||mood);
    if(!m || !next || (clip.type==='photo' && clip.duration<=.3) || (next.type==='photo' && next.duration<=.3)) return {type:'none',duration:0};
    const animate=mood.animate!==false;
    const chosen=sceneTransitions[mood.sceneTransition];
    if(chosen && mood.sceneTransition!=='auto'){
      const type=animate || chosen.type==='none'?chosen.type:'fade';
      return {type,duration:type==='none'?0:Math.min(chosen.duration,clip.duration*.4,next.duration*.4),
        ...(animate && chosen.bounce?{reelBounce:chosen.bounce}:{})};
    }
    const type=!animate?(m.transition==='none'?'none':'fade'):m.id==='reel_film' && index%3===2?'lightleak':m.transition;
    return {type,duration:type==='none'?0:Math.min(m.duration,clip.duration*.4,next.duration*.4),...(animate && m.bounce?{reelBounce:m.bounce}:{})};
  }
  function frame(ctx,w,h,settings,time,duration,draw){
    const m=resolve(settings.id||settings);
    if(!m || settings.animate===false) return draw();
    const p=Math.max(0,Math.min(1,time/Math.max(.1,duration)));
    const small=settings.layout!=='slideshow';
    ctx.save();
    try{
      if(m.motion==='zoom'){
        const z=1+p*(small?.025:.10);ctx.translate(w/2,h/2);ctx.scale(z,z);ctx.translate(-w/2,-h/2);
      }else if(m.motion==='drift'){
        ctx.translate(w*(p-.5)*.012,0);ctx.translate(w/2,h/2);ctx.scale(1.015,1.015);ctx.translate(-w/2,-h/2);
      }else if(m.motion==='film'){
        ctx.translate(Math.sin(time*17)*w*.0015,Math.cos(time*13)*h*.001);ctx.translate(w/2,h/2);ctx.scale(1.006,1.006);ctx.translate(-w/2,-h/2);
      }
      const result=draw();
      if(m.motion==='film' && result!==false && !settings.texture){
        ctx.filter='none';ctx.globalAlpha=.10;ctx.fillStyle='#fff';
        // Deterministic grain: seeking and export produce the same frame.
        const tick=Math.floor(time*12);
        for(let i=0;i<90;i++){
          const x=((i*73+tick*31)%997)/997*w,y=((i*137+tick*47)%991)/991*h;
          ctx.fillRect(x,y,Math.max(1,w/400),Math.max(1,h/600));
        }
      }
      return result;
    }finally{ctx.restore();}
  }
  // Match PuyoCollage's horizontal flip: narrow the outgoing face, then open the next.
  function flip(ctx,w,h,progress,from,to){
    const p=Math.max(0,Math.min(1,progress));
    const width=Math.abs(Math.cos(Math.PI*p));
    if(width<=.03) return;
    ctx.save();
    try{
      ctx.translate(w/2,h/2);ctx.scale(width,1);ctx.translate(-w/2,-h/2);
      return p<.5?from():to();
    }finally{ctx.restore();}
  }
  function transition(ctx,w,h,p,bounce,from,to){
    const pulse=Math.sin(Math.PI*p);
    ctx.save();
    try{
      if(bounce==='slime'){
        ctx.translate(w/2+w*.025*pulse,h/2);ctx.scale(1+.16*pulse,1-.12*pulse);ctx.translate(-w/2,-h/2);
      }else if(bounce==='popMood'){
        const z=1+.045*Math.sin(2*Math.PI*p)*pulse;
        ctx.translate(w/2,h/2-h*.035*pulse);ctx.scale(z,z);ctx.translate(-w/2,-h/2);
      }
      from();to(p);
    }finally{ctx.restore();}
  }
  // Slideshow "stack": each photo is a print laid on top of the previous ones.
  // The pose (tilt in degrees, offset as a share of the frame) is fixed per photo
  // so preview, seeking and export draw the same frame.
  const stackPose=index=>({tilt:((index*7)%9)-4,x:(((index*5)%7)-3)*.03,y:(((index*3)%5)-2)*.022});
  function print(ctx,w,h,pose,scale,draw){
    const size=Math.min(w,h),s=.78*scale,pw=w*s,ph=h*s,border=size*.025;
    const {tilt=0,x=0,y=0}=pose||{};
    ctx.save();
    try{
      ctx.translate(w/2+x*w,h/2+y*h);ctx.rotate(tilt*Math.PI/180);
      ctx.shadowColor='rgba(0,0,0,.26)';ctx.shadowBlur=size*.035;ctx.shadowOffsetY=size*.012;
      ctx.fillStyle='#fff';ctx.fillRect(-pw/2-border,-ph/2-border,pw+border*2,ph+border*2);
      ctx.shadowColor='transparent';ctx.shadowBlur=0;ctx.shadowOffsetY=0;
      ctx.beginPath();ctx.rect(-pw/2,-ph/2,pw,ph);ctx.clip();
      ctx.scale(s,s);ctx.translate(-w/2,-h/2);
      return draw();
    }finally{ctx.restore();}
  }
  // below: older prints first, as {pose,draw}. progress 0..1 lays the current print down.
  function stack(ctx,w,h,below,current,progress){
    for(const layer of below) print(ctx,w,h,layer.pose,1,layer.draw);
    const p=Math.max(0,Math.min(1,progress)),eased=1-Math.pow(1-p,3);
    return print(ctx,w,h,current.pose,1+.14*(1-eased),current.draw);
  }
  root.PuyoReelMoods={moods,resolve,canonical,sceneTransitions,boundary,frame,flip,transition,stackPose,stack};
})(globalThis);
