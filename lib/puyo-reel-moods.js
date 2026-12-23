/* Shared by PuyoReel's samples and Vlog-Studio's preview/export renderer. */
(function(root){
  'use strict';
  const moods=[
    {id:'reel_natural',name:'ナチュラル',icon:'🕊️',note:'静か・やさしいフェード',seconds:2.5,filter:'clean',filterIntensity:100,transition:'fade',duration:.5,motion:'still'},
    {id:'reel_archive',name:'きちっと記録',icon:'▦',note:'動かさず・きっぱりカット',seconds:1.5,filter:'faded',filterIntensity:85,transition:'none',duration:0,motion:'still'},
    {id:'reel_film',name:'フィルムの記憶',icon:'🎞️',note:'枠は固定して写真だけ揺れる・粒子と光。黒枠を消すとこの効果は見えません',seconds:3,filter:'vintage',filterIntensity:90,transition:'fade',duration:.65,motion:'film'},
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
    focus:{label:'ピント送り',type:'focus',duration:.8},
    // カットで切り替え、次の写真の頭で寄りながら一気にピントを合わせる（Vlog-Studio の withReelSnap）。
    snap:{label:'スナップピント',type:'none',duration:0},
    // カットで切り替え、次の写真の頭でぷよっとつぶれて弾む。ボケ＋弾みはスナップピントのぼけも重ねる。
    squish:{label:'ぷよ弾み',type:'none',duration:0},
    snapsquish:{label:'ボケ＋弾み',type:'none',duration:0},
    none:{label:'カット',type:'none',duration:0}
  };
  // Gate weave for "フィルムの記憶": the projector gate lets the film drift
  // mostly vertically, with occasional one-frame jumps that settle back.
  // Positions are quantized to 24 Hz and derived only from the frame number,
  // so preview, seeking and export all land on the same offset.
  // Gate weave targets at 720px width: horizontal drift within about
  // ±1.5px, vertical within about ±1px (jumps may exceed it briefly),
  // rotation within about ±0.12 degrees at the standard strength.
  const weaveStrengths={
    weak:{id:'weak',label:'弱',yRms:.20,xRms:.26,jumpMin:.4,jumpMax:.7,jumpMean:3.2,rotPeak:.06},
    standard:{id:'standard',label:'標準',yRms:.28,xRms:.38,jumpMin:.6,jumpMax:1.0,jumpMean:2.2,rotPeak:.12},
    strong:{id:'strong',label:'8mm強め',yRms:.38,xRms:.52,jumpMin:.9,jumpMax:1.4,jumpMean:1.5,rotPeak:.18}
  };
  const weaveStrength=id=>weaveStrengths[id]||weaveStrengths.standard;
  function weaveHash(seed,frame,channel){
    let x=(seed>>>0)^Math.imul(frame|0,0x9E3779B1)^Math.imul(channel|0,0x85EBCA6B);
    x=Math.imul(x^(x>>>16),0x7FEB352D);x=Math.imul(x^(x>>>15),0x846CA68B);
    return ((x^(x>>>16))>>>0)/4294967296;
  }
  function weaveGauss(seed,frame,channel){
    const u1=Math.max(weaveHash(seed,frame,channel*2+1),1e-9),u2=weaveHash(seed,frame,channel*2+2);
    return Math.sqrt(-2*Math.log(u1))*Math.cos(2*Math.PI*u2);
  }
  const weaveSoftClamp=(value,limit)=>limit*Math.tanh(value/limit);
  function weaveJump(seed,frame,strength){
    const p0=1/(24*strength.jumpMean);
    const p=p0/Math.pow(1-p0,8);
    if(weaveHash(seed,frame,31)>=p) return null;
    for(let k=1;k<=8;k++) if(weaveHash(seed,frame-k,31)<p) return null;
    const mag=strength.jumpMin+(strength.jumpMax-strength.jumpMin)*weaveHash(seed,frame,32);
    const y=(weaveHash(seed,frame,33)<.5?-1:1)*mag;
    const x=(weaveHash(seed,frame,35)<.5?-1:1)*mag*.25*weaveHash(seed,frame,34);
    return {x,y};
  }
  // Stepped gate weave for the film strip: registration error that snaps to
  // a new random offset 8-12 times a second instead of drifting smoothly,
  // so it reads stronger on the strip. Ranges at 720px: x ±1.5px, y ±1px.
  function steppedWeave(time,options,strength,seed,scale){
    const sf=Math.max(4,Math.min(24,Number(options.stepFps)||10));
    const sframe=Math.max(0,Math.floor((Number(time)||0)*sf+1e-6));
    const peakScale={weak:.6,standard:1,strong:1.4}[strength.id]||1;
    const rho=.45,terms=8;
    const norm=Math.sqrt((1-rho*rho)/(1-Math.pow(rho,2*terms)));
    const sigmaX=(1.5/2.2)*peakScale*norm,sigmaY=(1.0/2.2)*peakScale*norm;
    const rotPeak=strength.rotPeak||0,sigmaR=(rotPeak/2.2)*norm;
    let driftX=0,driftY=0,driftR=0,weight=1;
    for(let k=0;k<terms;k++){
      driftX+=weight*sigmaX*weaveGauss(seed,sframe-k,41);
      driftY+=weight*sigmaY*weaveGauss(seed,sframe-k,42);
      driftR+=weight*sigmaR*weaveGauss(seed,sframe-k,43);
      weight*=rho;
    }
    let jumpX=0,jumpY=0;
    if(!options.suppressJump){
      const p=1/(strength.jumpMean*sf);
      for(let age=0;age<2;age++){
        const f=sframe-age;
        if(weaveHash(seed,f,51)>=p) continue;
        if(weaveHash(seed,f-1,51)<p) continue;
        const mag=(strength.jumpMin+(strength.jumpMax-strength.jumpMin)*weaveHash(seed,f,52))*peakScale;
        const decay=Math.pow(.5,age);
        jumpY+=(weaveHash(seed,f,53)<.5?-1:1)*mag*decay;
        jumpX+=(weaveHash(seed,f,54)<.5?-1:1)*mag*.25*weaveHash(seed,f,55)*decay;
      }
    }
    const limitX=1.5*peakScale*1.05;
    const limitY=1.0*peakScale*1.15;
    return {
      x:weaveSoftClamp(driftX+jumpX,limitX)*scale,
      y:weaveSoftClamp(driftY+jumpY,limitY)*scale,
      rot:rotPeak?weaveSoftClamp(driftR,rotPeak*1.15):0,
      frame:Math.max(0,Math.floor((Number(time)||0)*24+1e-6)),scale,strength:strength.id,
      maxX:limitX*scale,maxY:limitY*scale,
      drift:{x:driftX*scale,y:driftY*scale},
      jump:{x:jumpX*scale,y:jumpY*scale}
    };
  }
  function gateWeave(time,options={}){
    const strength=weaveStrength(options.strength);
    const seed=(options.seed??0x51f15e)>>>0;
    const width=Number(options.width)||720,scale=width/720;
    if(options.stepFps) return steppedWeave(time,options,strength,seed,scale);
    const frame=Math.max(0,Math.floor((Number(time)||0)*24+1e-6));
    const rho=.84,terms=18;
    const sigmaY=strength.yRms*Math.sqrt((1-rho*rho)/(1-Math.pow(rho,2*terms)));
    const sigmaX=strength.xRms*Math.sqrt((1-rho*rho)/(1-Math.pow(rho,2*terms)));
    const rotPeak=strength.rotPeak||0,sigmaR=(rotPeak/2.6)*Math.sqrt((1-rho*rho)/(1-Math.pow(rho,2*terms)));
    let driftY=0,driftX=0,driftR=0,weight=1;
    for(let k=0;k<terms;k++){
      driftY+=weight*sigmaY*weaveGauss(seed,frame-k,11);
      driftX+=weight*sigmaX*weaveGauss(seed,frame-k,12);
      driftR+=weight*sigmaR*weaveGauss(seed,frame-k,13);
      weight*=rho;
    }
    const jitterY=(weaveHash(seed,frame,21)*2-1)*.12*(strength.yRms/.55);
    const jitterX=(weaveHash(seed,frame,22)*2-1)*.05*(strength.xRms/.24);
    let jumpX=0,jumpY=0;
    if(!options.suppressJump){
      for(let age=0;age<4;age++){
        const event=weaveJump(seed,frame-age,strength);
        if(event){const decay=Math.pow(.70,age);jumpX+=event.x*decay;jumpY+=event.y*decay;}
      }
    }
    const limitY=1.7*(strength.yRms/.55)+strength.jumpMax;
    const limitX=.7*(strength.xRms/.24)+strength.jumpMax*.25;
    return {
      x:weaveSoftClamp(driftX+jitterX+jumpX,limitX)*scale,
      y:weaveSoftClamp(driftY+jitterY+jumpY,limitY)*scale,
      rot:rotPeak?weaveSoftClamp(driftR,rotPeak*1.15):0,
      frame,scale,strength:strength.id,
      maxX:limitX*scale,maxY:limitY*scale,
      drift:{x:(driftX+jitterX)*scale,y:(driftY+jitterY)*scale},
      jump:{x:jumpX*scale,y:jumpY*scale}
    };
  }
  // Exposure flicker for "フィルムの記憶": a slow random drift of brightness on the
  // same 24 Hz film clock as the gate weave, uncorrelated with it. Strength follows
  // the weave strength; the value is a signed fraction (0.006 = 0.6%).
  // Brightness only, about ±2-3% at the standard strength; the color
  // temperature never changes within a frame.
  const flickerStrengths={weak:{rms:.008,cap:.018},standard:{rms:.012,cap:.028},strong:{rms:.017,cap:.040}};
  function flickerValue(time,seed,strength){
    const s=flickerStrengths[strength]||flickerStrengths.standard;
    const frame=Math.max(0,Math.floor((Number(time)||0)*24+1e-6)),rho=.72,terms=12;
    let sum=0,norm=0,weight=1;
    for(let k=0;k<terms;k++){sum+=weight*weaveGauss(((seed??0x51f15e)>>>0)^0xF11C,frame-k,71);norm+=weight*weight;weight*=rho;}
    return s.cap*Math.tanh(sum/Math.sqrt(norm)*s.rms/s.cap);
  }
  function drawFixedFrame(ctx,w,h,slots,style){
    if(!slots?.length || !style) return;
    const radius=Math.max(0,(style.radius||0)*w);
    ctx.save();
    try{
      ctx.filter='none';ctx.globalAlpha=1;ctx.fillStyle=style.bgColor||'#211a15';
      ctx.beginPath();ctx.rect(0,0,w,h);
      for(const slot of slots){
        const x=slot.left*w,y=slot.top*h,sw=slot.width*w,sh=slot.height*h;
        if(radius>0){
          const r=Math.min(radius,sw/2,sh/2);
          ctx.moveTo(x+r,y);ctx.lineTo(x+sw-r,y);ctx.quadraticCurveTo(x+sw,y,x+sw,y+r);
          ctx.lineTo(x+sw,y+sh-r);ctx.quadraticCurveTo(x+sw,y+sh,x+sw-r,y+sh);
          ctx.lineTo(x+r,y+sh);ctx.quadraticCurveTo(x,y+sh,x,y+sh-r);
          ctx.lineTo(x,y+r);ctx.quadraticCurveTo(x,y,x+r,y);
        }else ctx.rect(x,y,sw,sh);
      }
      ctx.fill('evenodd');
    }finally{ctx.restore();}
  }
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
    const baseTransform=ctx.getTransform?.();
    ctx.save();
    try{
      if(m.motion==='zoom'){
        const z=1+p*(small?.025:.10);ctx.translate(w/2,h/2);ctx.scale(z,z);ctx.translate(-w/2,-h/2);
      }else if(m.motion==='drift'){
        ctx.translate(w*(p-.5)*.012,0);ctx.translate(w/2,h/2);ctx.scale(1.015,1.015);ctx.translate(-w/2,-h/2);
      }else if(m.motion==='film' && !settings.weaveHandled){
        const weave=gateWeave(settings.timelineTime??time,{strength:settings.weaveStrength,seed:settings.weaveSeed,
          width:w,suppressJump:settings.suppressJump||time<.2});
        ctx.translate(w/2,h/2);ctx.rotate((weave.rot||0)*Math.PI/180);ctx.scale(1.02,1.02);ctx.translate(-w/2+weave.x,-h/2+weave.y);
      }
      const result=draw();
      if(m.motion==='film' && result!==false && !settings.texture){
        // Legacy grain steps at 12 fps like the texture grain; flicker stays
        // on the 24 Hz film clock. Both seeded like the weave, so seeking
        // and export produce the same frame.
        const seed=(settings.weaveSeed??0x51f15e)>>>0;
        const grainFrame=Math.max(0,Math.floor((settings.timelineTime??time)*12+1e-6));
        ctx.save();
        try{
          if(settings.slots?.length){
            ctx.beginPath();
            for(const slot of settings.slots) ctx.rect(slot.left*w,slot.top*h,slot.width*w,slot.height*h);
            ctx.clip();
          }
          ctx.filter='none';ctx.globalAlpha=.10;ctx.fillStyle='#fff';
          for(let i=0;i<90;i++){
            const x=weaveHash(seed,grainFrame,100+i)*w,y=weaveHash(seed,grainFrame,300+i)*h;
            ctx.fillRect(x,y,Math.max(1,w/400),Math.max(1,h/600));
          }
          if(!settings.suppressJump){
            const flicker=flickerValue(settings.timelineTime??time,seed,settings.weaveStrength);
            if(flicker){
              // Brightness only: gray screen/multiply keeps the hue and the
              // color temperature fixed within the frame.
              const g=flicker>0?Math.round(flicker*255):Math.round((1+flicker)*255);
              ctx.globalCompositeOperation=flicker>0?'screen':'multiply';
              ctx.globalAlpha=1;ctx.fillStyle=`rgb(${g},${g},${g})`;ctx.fillRect(0,0,w,h);
              ctx.globalCompositeOperation='source-over';
            }
          }
        }finally{ctx.restore();}
      }
      if(m.motion==='film' && result!==false && !settings.weaveHandled && settings.slots?.length && settings.frameStyle){
        if(baseTransform) ctx.setTransform(baseTransform.a,baseTransform.b,baseTransform.c,baseTransform.d,baseTransform.e,baseTransform.f);
        drawFixedFrame(ctx,w,h,settings.slots,settings.frameStyle);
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
  // Observation (PuyoReel ?diag=1): when a page sets PuyoReelMoods.stats, time these effects.
  function measured(name,fn){
    const stats=root.PuyoReelMoods?.stats;
    if(!stats) return fn();
    const start=performance.now();
    try{return fn();}finally{
      const spent=performance.now()-start,entry=stats[name]||(stats[name]={count:0,ms:0,max:0});
      entry.count++;entry.ms+=spent;entry.max=Math.max(entry.max,spent);
    }
  }
  // below: older prints first, as {pose,draw}. progress 0..1 lays the current print down.
  // drawBelow(paint), when given, decides how the prints below appear: it may paint them or reuse a copy.
  function stack(ctx,w,h,below,current,progress,drawBelow){
    return measured('stack',()=>stackNow(ctx,w,h,below,current,progress,drawBelow));
  }
  // Only the prints below (older first), for a page that prepares the next photo's lower layer ahead of time.
  function prints(ctx,w,h,below){for(const layer of below) print(ctx,w,h,layer.pose,1,layer.draw);}
  function stackNow(ctx,w,h,below,current,progress,drawBelow){
    const paint=()=>prints(ctx,w,h,below);
    if(drawBelow) drawBelow(paint); else paint();
    const p=Math.max(0,Math.min(1,progress)),eased=1-Math.pow(1-p,3);
    return print(ctx,w,h,current.pose,1+.14*(1-eased),current.draw);
  }
  // Defocus the whole canvas by 0..1. Built by scaling down and back up rather than
  // ctx.filter, so it looks the same where canvas filters are missing.
  const surfaces=new Map();
  function surface(key,w,h){
    let canvas=surfaces.get(key);
    if(!canvas){canvas=document.createElement('canvas');surfaces.set(key,canvas);}
    if(canvas.width!==w || canvas.height!==h){canvas.width=w;canvas.height=h;}
    const c=canvas.getContext('2d');c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
    return canvas;
  }
  // depth: how many halvings the full blur adds (default 4.2; the focus-pull transition asks for more).
  function defocus(ctx,w,h,amount,depth=4.2){
    const a=Math.max(0,Math.min(1,amount));
    if(a<.01 || typeof document==='undefined') return;
    return measured('defocus',()=>defocusNow(ctx,w,h,a,depth));
  }
  function defocusNow(ctx,w,h,a,depth){
    const eased=a*a*(3-2*a),level=1+eased*depth,deep=Math.floor(level),mix=level-deep;
    const size=k=>[Math.max(1,Math.round(w/2**k)),Math.max(1,Math.round(h/2**k))];
    const down=[];
    let previous=ctx.canvas;
    for(let k=1;k<=deep+1;k++){
      const [sw,sh]=size(k),next=surface('d'+k,sw,sh);
      next.getContext('2d').drawImage(previous,0,0,sw,sh);
      down.push(next);previous=next;
    }
    ctx.save();
    try{
      ctx.setTransform(1,0,0,1,0,0);ctx.filter='none';ctx.globalCompositeOperation='source-over';
      ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
      for(const [k,alpha] of [[deep,1],[deep+1,mix]]){
        if(alpha<.01) continue;
        // Scale back up in halves so the blur stays round instead of blocky.
        let up=down[k-1];
        for(let j=k-1;j>=1;j--){
          const [sw,sh]=size(j),next=surface('u'+j,sw,sh);
          next.getContext('2d').drawImage(up,0,0,sw,sh);up=next;
        }
        ctx.globalAlpha=alpha;ctx.drawImage(up,0,0,w,h);
      }
    }finally{ctx.restore();}
  }
  // Baked-in light leak profile: one main edge per reel, strong leaks on
  // about 30% of frames (never twice in a row; the next frame keeps a weak
  // remainder at the same edge), weak leaks on about 60%, a faint edge burn
  // on every frame, and a bottom burn on the first and last frames.
  // Deterministic from (seed, count) so preview and export agree.
  const bakedLeakColors=[[255,166,88],[255,120,64],[255,196,110],[244,96,72],[255,150,120]];
  function bakedLeakProfile(seed,count){
    const sd=(seed??0x1eac5eed)>>>0;
    const n=Math.max(1,Math.round(Number(count)||1));
    const edges=['left','right','top','bottom'];
    const edge=edges[Math.floor(weaveHash(sd,0,401)*4)%4];
    const basePos=.28+weaveHash(sd,0,402)*.44;
    const color=bakedLeakColors[Math.floor(weaveHash(sd,0,407)*bakedLeakColors.length)%bakedLeakColors.length];
    const frames=[];let lastStrong=-9,lastStrongPos=basePos,wander=0;
    for(let k=0;k<n;k++){
      const r=weaveHash(sd,k,403);let cls,peak,pos;
      // The leak centre wanders slowly along the roll instead of jumping
      // independently per frame, and each frame varies in size, colour
      // temperature and falloff so the leak never reads as a stamp.
      wander=wander*.55+(weaveHash(sd,k,408)-.5)*.30;
      const framePos=basePos+wander+(weaveHash(sd,k,405)-.5)*.08;
      if(k-lastStrong===1){cls='tail';peak=.16+weaveHash(sd,k,404)*.08;
        // The remainder sits at the same place as the strong frame before it.
        pos=lastStrongPos+(weaveHash(sd,k,405)-.5)*.05;}
      else if(r<.45&&k-lastStrong>=2){cls='strong';peak=.45+weaveHash(sd,k,404)*.23;lastStrong=k;
        pos=framePos;lastStrongPos=pos;}
      else if(r<.92){cls='weak';peak=.13+weaveHash(sd,k,404)*.17;pos=framePos;}
      else {cls='none';peak=0;pos=framePos;}
      frames.push({cls,peak,
        pos:Math.max(.06,Math.min(.94,pos)),
        radius:.185*(.7+weaveHash(sd,k,406)*.6),
        temp:weaveHash(sd,k,409)-.5,
        soft:.4+weaveHash(sd,k,410)*.3,
        burn:0});
    }
    frames[0].burn=.3;if(n>1)frames[1].burn=.17;
    frames[n-1].burn=Math.max(frames[n-1].burn,.3);if(n>2)frames[n-2].burn=Math.max(frames[n-2].burn,.17);
    return {edge,color,frames,edgeBurn:.03,count:n};
  }
  root.PuyoReelMoods={moods,resolve,canonical,sceneTransitions,boundary,frame,flip,transition,stackPose,stack,prints,defocus,weaveStrengths,gateWeave,flickerValue,bakedLeakProfile};
})(globalThis);
