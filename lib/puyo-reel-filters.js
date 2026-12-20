/* Shared color recipes and texture rendering for PuyoReel preview and export. */
(function(root){
  'use strict';
  const recipes=[
    {id:'neon',name:'ネオンカラー',cat:'エモい',dot:'⚡',short:'暗部を締めて鮮烈に',colors:['#0f2118','#f04b9a'],exp:-.25,lift:-18,con:.35,sat:.35,temp:0,shadow:['#0F2118',.38],hue:{green:[-28,.65],red:[-30,.55],magenta:[0,.65],blue:[0,-.50]},grain:.16,vig:.32},
    {id:'earth',name:'アースカラー',cat:'くすみ',dot:'🌿',short:'オリーブと土の温もり',colors:['#3f3b2f','#deb07c'],exp:0,lift:8,con:.10,sat:-.16,temp:.14,shadow:['#3F3B2F',.28],mid:['#95613B',.22],high:['#DEB07C',.24],hue:{green:[-35,-.45],cyan:[-20,-.50],blue:[0,-.55],orange:[0,.22],yellow:[-10,.18]},grain:.20,vig:.18},
    {id:'tealOrange',name:'ティール＆オレンジ',cat:'シネマ',dot:'🎞️',short:'青緑の影と橙の光',colors:['#003d42','#ff5324'],exp:-.10,lift:-12,con:.26,sat:-.08,temp:-.04,shadow:['#003D42',.40],mid:['#003D42',.12],high:['#FF5324',.18],satGate:.8,hue:{orange:[-8,.45],red:[-5,.40],cyan:[-12,.35],blue:[-25,.20],green:[0,-.40]},grain:.34,vig:.22},
    {id:'twilight',name:'トワイライトカラー',cat:'エモい',dot:'🌆',short:'青紫と桃色の夕暮れ',colors:['#606c90','#f5bca2'],exp:.05,lift:26,con:-.20,sat:-.18,temp:-.02,shadow:['#606C90',.32],mid:['#BE98A5',.22],high:['#F5BCA2',.26],hue:{blue:[15,-.10],purple:[0,.10],orange:[-10,-.10]},grain:.30,vig:.12},
    {id:'bordeaux',name:'ボルドー',cat:'シネマ',dot:'🍷',short:'深いワインレッド',colors:['#340a0f','#942723'],exp:-.35,lift:-8,con:.22,sat:-.24,temp:.08,shadow:['#340A0F',.38],mid:['#5F0E17',.30],high:['#942723',.20],hue:{red:[0,.18],orange:[-15,-.25],yellow:[-20,-.50],green:[0,-.70],cyan:[0,-.75],blue:[0,-.70]},grain:.15,vig:.38},
    {id:'turquoise',name:'ターコイズブルー',cat:'クリア',dot:'🫧',short:'透明感のある青緑',colors:['#025454','#209580'],exp:.05,lift:-6,con:.16,sat:.12,temp:-.08,shadow:['#025454',.30],mid:['#017B78',.22],high:['#209580',.08],hue:{cyan:[-12,.50],green:[45,.35],blue:[-35,-.25],yellow:[0,-.20],orange:[0,-.15]},grain:.10,vig:.10},
    {id:'pastel',name:'パステルカラー',cat:'くすみ',dot:'🎨',short:'青みの影と淡い桃色',colors:['#a8b4cf','#f8d2c6'],exp:.12,lift:34,con:-.30,sat:-.30,temp:.03,shadow:['#A8B4CF',.24],mid:['#DCADAA',.16],high:['#F8D2C6',.24],hue:{},grain:.26,vig:.08}
  ];
  const clamp=v=>Math.max(0,Math.min(1,Number(v)||0));
  const find=id=>recipes.find(r=>r.id===id);
  const rgb=hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255);
  const centers={red:0,orange:30,yellow:60,green:120,cyan:180,blue:240,purple:270,magenta:300};
  const prepared=recipes.map(r=>({...r,tones:['shadow','mid','high'].map(key=>r[key]&&[rgb(r[key][0]),r[key][1]])}));
  function grade(input,index){
    const r=prepared[index];
    let c=input.map(v=>clamp(((v*2**r.exp-.5)*(1+r.con)+.5)+r.lift/255*(1-v)));
    const max=Math.max(...c),min=Math.min(...c),d=max-min,l=(max+min)/2;
    const s=d===0?0:d/(1-Math.abs(2*l-1));
    let h=d===0?0:max===c[0]?((c[1]-c[2])/d+6)%6:max===c[1]?(c[2]-c[0])/d+2:(c[0]-c[1])/d+4;
    h*=60;
    let shift=0,sat=0;
    for(const [name,[dh,ds]] of Object.entries(r.hue)){
      const dist=Math.abs(((h-centers[name]+540)%360)-180);
      const weight=Math.max(0,1-dist/60);shift+=dh*weight;sat+=ds*weight;
    }
    const hh=((h+shift+360)%360)/60,ss=clamp(s*(1+sat)*(1+r.sat));
    const chroma=(1-Math.abs(2*l-1))*ss,x=chroma*(1-Math.abs(hh%2-1)),m=l-chroma/2;
    c=(hh<1?[chroma,x,0]:hh<2?[x,chroma,0]:hh<3?[0,chroma,x]:hh<4?[0,x,chroma]:hh<5?[x,0,chroma]:[chroma,0,x]).map(v=>v+m);
    c[0]+=r.temp*.10;c[2]-=r.temp*.10;
    const lum=clamp(c[0]*.213+c[1]*.715+c[2]*.072);
    const weights=[(1-lum)**2,4*lum*(1-lum),lum**2];
    // Protect already saturated colors when the recipe requests a saturation gate.
    const gate=1-(r.satGate||0)*s;
    r.tones.forEach((tone,i)=>{if(tone){const a=tone[1]*weights[i]*gate;c=c.map((v,k)=>v+(tone[0][k]-v)*a);}});
    return c.map(clamp);
  }
  const size=17,width=size*size,height=size*recipes.length;
  let atlas;
  function lut(){
    if(atlas)return atlas;
    atlas=new Uint8Array(width*height*4);
    for(let p=0;p<recipes.length;p++)for(let b=0;b<size;b++)for(let g=0;g<size;g++)for(let r=0;r<size;r++){
      const c=grade([r/16,g/16,b/16],p),i=((p*size+g)*width+b*size+r)*4;
      atlas[i]=Math.round(c[0]*255);atlas[i+1]=Math.round(c[1]*255);atlas[i+2]=Math.round(c[2]*255);atlas[i+3]=255;
    }
    return atlas;
  }
  function sample(input,profile){
    const data=lut(),at=input.map(v=>clamp(v)*16),lo=at.map(Math.floor),f=at.map((v,i)=>v-lo[i]);
    const out=[0,0,0];
    for(let b=0;b<2;b++)for(let g=0;g<2;g++)for(let r=0;r<2;r++){
      const weight=(r?f[0]:1-f[0])*(g?f[1]:1-f[1])*(b?f[2]:1-f[2]);
      const i=((profile*size+Math.min(16,lo[1]+g))*width+Math.min(16,lo[2]+b)*size+Math.min(16,lo[0]+r))*4;
      for(let k=0;k<3;k++)out[k]+=data[i+k]/255*weight;
    }
    return out;
  }
  const glsl=`uniform sampler2D colorLut;
    vec3 recipeGrade(vec3 c,float profile){
      vec3 at=clamp(c,0.0,1.0)*16.0;float blue=floor(at.b);
      vec2 a=vec2(blue*17.0+at.r+.5,profile*17.0+at.g+.5)/vec2(${width}.0,${height}.0);
      vec2 b=vec2(min(16.0,blue+1.0)*17.0+at.r+.5,profile*17.0+at.g+.5)/vec2(${width}.0,${height}.0);
      return mix(texture2D(colorLut,a).rgb,texture2D(colorLut,b).rgb,fract(at.b));
    }`;
  function recommended(id,mood){
    const r=find(id);
    const film=id==='vintage' || mood==='reel_film';
    return {grain:Math.round((r?.grain??(mood==='reel_film'?.20:0))*100),vignette:Math.round((r?.vig||0)*100),
      leak:Math.round((r?.leak??(film?.30:0))*100),dust:Math.round((r?.dust??(film?.20:0))*100),halation:film?70:0,grainSize:'standard'};
  }
  const normalize=t=>t?{grain:Math.round(clamp(t.grain/100)*100),vignette:Math.round(clamp(t.vignette/100)*100),
    leak:Math.round(clamp(t.leak/100)*100),dust:Math.round(clamp(t.dust/100)*100),halation:Math.round(clamp(t.halation/100)*100),
    grainSize:['fine','standard','coarse'].includes(t.grainSize)?t.grainSize:'standard',
    leakType:['baked','flare','both'].includes(t.leakType)?t.leakType:undefined}:null;
  // H.264 encoding crushes fine grain, so exports draw the grain stronger than
  // the preview by a factor that grows as the bitrate drops. Calibrated with
  // encoded chart measurements: at grain 20 the encoded strength lands on the
  // preview strength near boost 2.0 (2.8 Mbps) and 1.5 (5 Mbps). Very dense
  // fine grain at low bitrates still collapses; coarse grain survives there.
  // Photo-base re-measurement (2026-12-17): the needed boost also depends on
  // amount and size — coarse grain needs less (x0.75), dense standard/fine
  // grain needs more (x1.4 at amount>=60), light grain slightly less (x0.85
  // at amount<=30). At 2.8 Mbps this lands grain 100 coarse at 0.96x and
  // grain 100 standard near 1.19x of preview, vs 1.35x / 0.54x before.
  function exportBoost(bitrate,amount,size){
    const b=Number(bitrate)||0;
    let boost=1.8;
    if(b>=5000000)boost=1.5;
    else if(b>=3500000)boost=1.8;
    else if(b>=2800000)boost=2.0;
    else if(b>0)boost=2.4;
    const a=Number(amount)||0;
    if(size==='coarse')boost*=.75;
    else if(a>=60)boost*=1.4;
    else if(a>0&&a<=30)boost*=.85;
    return Math.round(boost*100)/100;
  }
  // Film texture changes on the same 24 Hz film clock as the gate weave and depends
  // only on the time, so seeking and export draw the same frame.
  const filmTick=(time,rate=24)=>Math.max(0,Math.floor((Number(time)||0)*rate+1e-6));
  const hash=(a,b)=>{let h=Math.imul(a^0x9e3779b9,0x85ebca6b)^Math.imul(b+0x632be5ab,0xc2b2ae35);h^=h>>>15;h=Math.imul(h,0x27d4eb2f);return ((h^h>>>13)>>>0)/4294967296;};
  function clipSlots(ctx,canvas,slots){
    if(!slots?.length)return;
    ctx.beginPath();for(const s of slots)ctx.roundRect(s.left*canvas.width,s.top*canvas.height,s.width*canvas.width,s.height*canvas.height,(s.radius||0)*canvas.width);ctx.clip();
  }
  // Film strip (PuyoCollage filmstrip mode): where each film frame is on
  // screen at a given strip time, so grain and dust can sit on the film and
  // travel with it. Everything from FILM_PULL to filmStripBlur is a copy of
  // PuyoCollage's code and must stay identical
  // (tests/puyo-reel/strip-texture.test.cjs checks this).
  // Pulldown and registration, sized for a 1080x1920 frame: pixel values are
  // scaled to the output width (W/1080) where they are drawn; times, angles
  // and opacities are not scaled. The motion takes pre+pull+settle seconds at
  // the end of every frame interval and the rest of the interval stands still.
  const FILM_PULL={
    pre:.04,back:2,          // the claw takes up slack: 2px backwards
    pull:.26,                // sudden start, then slows down
    settle:.10,overMin:6,overMax:10, // runs 6-10px past and settles back
    stopX:2,stopY:3,stopRot:.15,     // per-frame registration error, fixed per frame
    wobble:3,                // sideways wander during the pull, fading out at the stop
    blurMax:16               // motion blur at the fastest point of the pull
  };
  // Repeatable per-frame random value in 0..1.
  function filmStripHash(n,c){
    let x=Math.imul((n|0)^Math.imul(c|0,0x27d4eb2d),0x9e3779b1);
    x^=x>>>15;x=Math.imul(x,0x85ebca6b);x^=x>>>13;x=Math.imul(x,0xc2b2ae35);x^=x>>>16;
    return (x>>>0)/4294967296;
  }
  function filmStripOffset(plan,time){
    const P=FILM_PULL,interval=plan.interval;
    const count=Math.max(1,plan.count||plan.photoIds?.length||1);
    // Film frame pitch in 1080-basis pixels, to turn pixel moves into frames.
    const pitch1080=plan.shape==='full'?1920:1920*.88;
    const ft=Math.max(0,time||0);
    const index=Math.floor(ft/interval);
    const local=ft-index*interval;
    // Each frame stops with its own small error, the same on every loop; the
    // strip moves from one frame's error to the next during the pull, so it
    // never jumps when it stops.
    const wrap=k=>((k%count)+count)%count;
    const stop=k=>({x:(filmStripHash(wrap(k),1)*2-1)*P.stopX,y:(filmStripHash(wrap(k),2)*2-1)*P.stopY,rot:(filmStripHash(wrap(k),3)*2-1)*P.stopRot});
    const a=stop(index);
    const total=P.pre+P.pull+P.settle,squeeze=Math.min(1,interval/total);
    const pre=P.pre*squeeze,pull=P.pull*squeeze,settle=P.settle*squeeze;
    const u=local-(interval-total*squeeze);
    if(u<0){const o=index+a.y/pitch1080;return {offset:o,registered:o,pulldown:false,x:a.x,rot:a.rot};}
    const b=stop(index+1);
    const back=P.back/pitch1080;
    const over=(P.overMin+(P.overMax-P.overMin)*filmStripHash(wrap(index),4))/pitch1080;
    let move,mix;
    if(u<pre){const s=u/pre;move=-back*s*s*(3-2*s);mix=0;}
    else if(u<pre+pull){const e=1-Math.pow(1-(u-pre)/pull,3);move=-back+(1+over+back)*e;mix=e;}
    else{const s=Math.min(1,(u-pre-pull)/settle);move=1+over*(1+Math.cos(Math.PI*s))/2;mix=1;}
    let wobble=0;
    if(u>=pre){
      const q=Math.min(1,(u-pre)/(pull+settle));
      wobble=P.wobble*Math.min(1,q/.15)*Math.pow(1-q,2)*Math.sin(2*Math.PI*(1.5*q+filmStripHash(wrap(index),5)));
    }
    const o=index+move+(a.y+(b.y-a.y)*mix)/pitch1080;
    return {offset:o,registered:o,pulldown:true,x:a.x+(b.x-a.x)*mix+wobble,rot:a.rot+(b.rot-a.rot)*mix};
  }
  // Motion blur length in pixels: proportional to the strip's speed, at most
  // blurMax (1080 basis) at the claw's start, near zero as it stops.
  function filmStripBlur(plan,time,W){
    const oA=filmStripOffset(plan,Math.max(0,time-1/240)).offset;
    const oB=filmStripOffset(plan,time+1/240).offset;
    const speed=Math.abs(oB-oA)*120;
    return FILM_PULL.blurMax*Math.min(1,speed/(3/FILM_PULL.pull))*W/1080;
  }
  const stripOffset=filmStripOffset;
  // Visible film frames: k is the frame's place on the film, band is the
  // whole film width over one frame pitch (picture, gaps and sprocket band),
  // pic is the picture area. Same geometry as PuyoCollage drawStripScene.
  function stripFrames(w,h,strip){
    const plan=strip?.plan;
    if(!(plan?.interval>0)) return null;
    const sprocketW=Math.round(w*.075),frameW=w-2*sprocketW;
    let frameH,pitch;
    if(plan.shape==='full'){pitch=h;frameH=h-Math.round(h*.014);}
    else{frameH=Math.round(h*.86);pitch=frameH+Math.round(h*.02);}
    const offset=stripOffset(plan,strip.time).offset,gap=pitch-frameH,frames=[];
    for(let k=Math.floor(offset)-1;k<=Math.ceil(offset)+1;k++){
      const top=h/2+(k-offset)*pitch-frameH/2;
      if(top+frameH+gap<0||top-gap>h) continue;
      frames.push({k,band:{x:0,y:top-gap/2,w,h:pitch},pic:{x:sprocketW,y:top,w:frameW,h:frameH}});
    }
    // Motion blur length during the pulldown, the same as the photo's in
    // PuyoCollage, so dust smears as far as the photo does.
    const blur=filmStripBlur(plan,strip.time,w);
    frames.blur=blur>=1?blur:0;
    return frames;
  }
  // Evenly spaced offsets across the blur, about 8px apart (3 to n copies).
  const blurSteps=(blur,max)=>{const n=Math.max(3,Math.min(max,Math.ceil(blur/8)+1));return Array.from({length:n},(_,i)=>Math.round(-blur/2+blur*i/(n-1)));};
  let noise;
  const scaledNoise=new Map();
  // The grain tile is scaled with the output width, so 720 and 1080 exports
  // show the same grain size on screen. Coarser grain survives H.264 encoding
  // better than fine grain at the same strength.
  const grainSizeScale={fine:.75,standard:1,coarse:2};
  function noiseTile(width,size){
    if(!noise){
      noise=document.createElement('canvas');noise.width=noise.height=128;
      const image=noise.getContext('2d').createImageData(128,128);let seed=1951;
      for(let i=0;i<image.data.length;i+=4){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const v=seed>>>24;image.data.set([v,v,v,255],i);}
      noise.getContext('2d').putImageData(image,0,0);
    }
    const factor=grainSizeScale[size]||1;
    const scale=Math.round(Math.max(.5,Math.min(3,Math.max(.75,Math.min(2,width/720))*factor))*4)/4;
    if(scale===1) return noise;
    if(!scaledNoise.has(scale)){
      const tile=document.createElement('canvas');
      tile.width=tile.height=Math.round(128*scale);
      const tctx=tile.getContext('2d');tctx.imageSmoothingEnabled=false;
      tctx.drawImage(noise,0,0,tile.width,tile.height);
      scaledNoise.set(scale,tile);
    }
    return scaledNoise.get(scale);
  }
  // time is optional: without it the grain stays still, as callers before the moving grain expect.
  // opts: {size:'fine'|'standard'|'coarse', boost:number} — boost is the export
  // compensation factor from exportBoost(); preview passes no boost.
  function grain(canvas,amount,slots,time,opts){
    if(!(amount>0))return;
    const tile=noiseTile(canvas.width,opts?.size);
    const frames=stripFrames(canvas.width,canvas.height,opts?.strip);
    if(frames){
      // Grain belongs to the film: each frame keeps its own pattern while it
      // stands still and carries it along during the pulldown.
      const ctx=canvas.getContext('2d');ctx.save();ctx.filter='none';
      ctx.globalCompositeOperation='overlay';
      ctx.globalAlpha=Math.min(.92,clamp(amount/100)*.35*(Number(opts?.boost)>0?Number(opts.boost):1));
      // The grain is not stretched during the pulldown; it only travels.
      ctx.fillStyle=ctx.createPattern(tile,'repeat');
      for(const f of frames){
        const ox=Math.floor(hash(f.k,1)*tile.width),oy=Math.floor(hash(f.k,2)*tile.height);
        const bx=f.band.x,by=Math.round(f.band.y);
        ctx.save();ctx.translate(bx-ox,by-oy);ctx.fillRect(ox,oy,f.band.w,f.band.h);ctx.restore();
      }
      ctx.restore();return;
    }
    const ctx=canvas.getContext('2d');ctx.save();ctx.filter='none';
    clipSlots(ctx,canvas,slots);
    // Overlay keeps the grain in the midtones and lets it fade in the highlights,
    // like silver grain, instead of laying the same density everywhere.
    ctx.globalCompositeOperation='overlay';
    ctx.globalAlpha=Math.min(.92,clamp(amount/100)*.35*(Number(opts?.boost)>0?Number(opts.boost):1));
    ctx.fillStyle=ctx.createPattern(tile,'repeat');
    if(time===undefined){ctx.fillRect(0,0,canvas.width,canvas.height);ctx.restore();return;}
    // Grain steps at 12 fps: each pattern holds for two film frames and is
    // replaced with a snap, instead of changing smoothly every frame.
    const tick=filmTick(time,12),ox=Math.floor(hash(tick,1)*tile.width),oy=Math.floor(hash(tick,2)*tile.height);
    ctx.translate(ox,oy);ctx.fillRect(-ox,-oy,canvas.width,canvas.height);ctx.restore();
  }
  // Exposure flicker for the film mood: a slow brightness drift on the 24 Hz film
  // clock, uncorrelated with the gate weave. Strength follows the weave strength.
  // Baked-in leak for stills and slideshows: the leak belongs to the photo
  // (frame index), so it stays fixed to that photo while it is shown. The
  // frame's overall brightness rides with the leak strength, the way a
  // leaked frame also exposes a little hotter.
  function drawBakedLeak(canvas,slots,profile,index,amount){
    const a=clamp((Number(amount)||0)/100);
    if(!a || !profile?.frames?.length) return;
    const w=canvas.width,h=canvas.height,size=Math.max(w,h);
    const frame=profile.frames[((Math.round(index)||0)%profile.count+profile.count)%profile.count];
    const temp=frame.temp||0;
    const r=Math.max(0,Math.min(255,profile.color[0]+temp*18));
    const g=profile.color[1];
    const b=Math.max(0,Math.min(255,profile.color[2]-temp*22));
    const ctx=canvas.getContext('2d');ctx.save();ctx.filter='none';
    // The film base is exposed too: the black bands outside the photo
    // slots lift warmly at about 30% of the photo-side strength.
    if(frame.peak>0){
      ctx.save();
      ctx.beginPath();ctx.rect(0,0,w,h);
      if(slots?.length){for(const s of slots) ctx.rect(s.left*w,s.top*h,s.width*w,s.height*h);}
      ctx.clip('evenodd');
      ctx.globalCompositeOperation='screen';
      let bx,by;
      if(profile.edge==='left'){bx=-w*.02;by=frame.pos*h;}
      else if(profile.edge==='right'){bx=w*1.02;by=frame.pos*h;}
      else if(profile.edge==='top'){bx=frame.pos*w;by=-h*.02;}
      else{bx=frame.pos*w;by=h*1.02;}
      const radius=size*frame.radius;
      const bandGrad=ctx.createRadialGradient(bx,by,0,bx,by,radius);
      const bandA=Math.min(1,frame.peak*a)*.3;
      bandGrad.addColorStop(0,`rgba(${r},${g},${b},${bandA})`);
      bandGrad.addColorStop(frame.soft||.55,`rgba(${r},${g},${b},${bandA*.45})`);
      bandGrad.addColorStop(1,`rgba(${r},${g},${b},0)`);
      ctx.fillStyle=bandGrad;ctx.fillRect(0,0,w,h);
      ctx.restore();
    }
    clipSlots(ctx,canvas,slots);
    ctx.globalCompositeOperation='screen';
    // Faint edge burn on every frame.
    const burnAlpha=profile.edgeBurn*a*1.6;
    if(burnAlpha>0){
      let grad;
      if(profile.edge==='left'){grad=ctx.createLinearGradient(0,0,w*.16,0);}
      else if(profile.edge==='right'){grad=ctx.createLinearGradient(w,0,w*.84,0);}
      else if(profile.edge==='top'){grad=ctx.createLinearGradient(0,0,0,h*.12);}
      else{grad=ctx.createLinearGradient(0,h,0,h*.88);}
      grad.addColorStop(0,`rgba(${r},${g},${b},${burnAlpha})`);grad.addColorStop(1,`rgba(${r},${g},${b},0)`);
      ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);
    }
    // Roll head/tail bottom burn.
    if(frame.burn>0){
      const grad=ctx.createLinearGradient(0,h,0,h*.78);
      grad.addColorStop(0,`rgba(${r},${g},${b},${frame.burn*a*.55})`);grad.addColorStop(1,`rgba(${r},${g},${b},0)`);
      ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);
    }
    // Main blob at the reel's main edge.
    if(frame.peak>0){
      let x,y;
      if(profile.edge==='left'){x=-w*.02;y=frame.pos*h;}
      else if(profile.edge==='right'){x=w*1.02;y=frame.pos*h;}
      else if(profile.edge==='top'){x=frame.pos*w;y=-h*.02;}
      else{x=frame.pos*w;y=h*1.02;}
      const radius=size*frame.radius;
      const grad=ctx.createRadialGradient(x,y,0,x,y,radius);
      grad.addColorStop(0,`rgba(${r},${g},${b},${Math.min(1,frame.peak*a)})`);
      grad.addColorStop(frame.soft||.55,`rgba(${r},${g},${b},${Math.min(1,frame.peak*a)*.45})`);
      grad.addColorStop(1,`rgba(${r},${g},${b},0)`);
      ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);
    }
    // Brightness coupling: strong frames expose slightly hotter overall.
    const coupling=(frame.peak-.16)*.05*a*3;
    if(Math.abs(coupling)>.001){
      const v=Math.max(-.04,Math.min(.04,coupling));
      const gray=v>0?Math.round(v*255):Math.round((1+v)*255);
      ctx.globalCompositeOperation=v>0?'screen':'multiply';
      ctx.fillStyle=`rgb(${gray},${gray},${gray})`;ctx.fillRect(0,0,w,h);
    }
    ctx.restore();
  }
  function flicker(canvas,mood,slots,time,suppress,opts={}){
    if(suppress || mood?.id!=='reel_film' || mood.animate===false) return;
    let value=root.PuyoReelMoods?.flickerValue?.(time,mood.weaveSeed,mood.weaveStrength)||0;
    // When the projection flare pulses, the whole frame brightness rides
    // with it, like a projector lamp breathing.
    if(opts.flare){
      const level=leakLevel(time,opts.leakSeed??mood.leakSeed??mood.weaveSeed);
      value+=(level-.35)*.02*(clamp((Number(opts.leakAmount)||0)/100)*3||1);
    }
    if(!value) return;
    const ctx=canvas.getContext('2d');ctx.save();ctx.filter='none';
    clipSlots(ctx,canvas,slots);
    // Brightness only: gray screen/multiply keeps the hue and the color
    // temperature fixed within the frame.
    const g=value>0?Math.round(value*255):Math.round((1+value)*255);
    ctx.globalCompositeOperation=value>0?'screen':'multiply';
    ctx.globalAlpha=1;ctx.fillStyle=`rgb(${g},${g},${g})`;
    ctx.fillRect(0,0,canvas.width,canvas.height);ctx.restore();
  }
  // Dust, scratches and hairs on the material, kept occasional like real
  // film: a white speck that lasts one frame now and then, a thin vertical
  // scratch that runs for a few frames every several seconds.
  function dust(canvas,amount,slots,time,opts){
    if(!(amount>0))return;
    const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height,a=clamp(amount/100);
    const frames=stripFrames(w,h,opts?.strip);
    if(frames){
      // Dust on the film: decided per frame, fixed to it while it stands
      // still, and carried along during the pulldown. A held frame shows its
      // dust for the whole dwell, so the per-frame chance stays low (about a
      // quarter of frames at full amount).
      ctx.save();ctx.filter='none';ctx.globalCompositeOperation='source-atop';
      // During the pulldown dust smears over the blur length: a speck
      // becomes a faint streak (same total light), a hair is laid at spaced
      // offsets, and a scratch already runs along the travel.
      const blur=frames.blur;
      for(const f of frames){
        const k=f.k,p=f.pic;
        if(hash(k,207)<a*.15){
          const n=1+(hash(k,208)<.25?1:0);
          for(let i=0;i<n;i++){
            const x=p.x+hash(k,240+i)*p.w,y=p.y+hash(k,270+i)*p.h,r=Math.max(.6,w*(.002+hash(k,300+i)*.004));
            const dark=hash(k,330+i)<.2;
            if(blur){
              ctx.globalAlpha=(dark?.35:.55)*(2*r)/(blur+2*r);ctx.strokeStyle=dark?'#1a1410':'#fffaf0';
              ctx.lineWidth=2*r;ctx.lineCap='round';
              ctx.beginPath();ctx.moveTo(x,y-blur/2);ctx.lineTo(x,y+blur/2);ctx.stroke();
              continue;
            }
            ctx.globalAlpha=dark?.35:.55;ctx.fillStyle=dark?'#1a1410':'#fffaf0';
            ctx.beginPath();ctx.ellipse(x,y,r,r*(.6+hash(k,360+i)*.6),hash(k,390+i)*Math.PI,0,Math.PI*2);ctx.fill();
          }
        }
        // A scratch runs along the film over the whole frame and its gaps.
        if(hash(k,203)<.08*a){
          const x=p.x+hash(k,206)*p.w;
          ctx.globalAlpha=.22+.3*hash(k,209);ctx.strokeStyle='#fffaf0';
          ctx.lineWidth=Math.max(.7,w/1000);ctx.lineCap='round';
          ctx.beginPath();ctx.moveTo(x,f.band.y);ctx.lineTo(x+(hash(k,210)-.5)*3,f.band.y+f.band.h);ctx.stroke();
        }
        if(hash(k,205)<a*.05){
          const x=p.x+hash(k,211)*p.w,y=p.y+hash(k,212)*p.h,len=w*(.04+hash(k,213)*.08),bend=len*(hash(k,214)-.5);
          ctx.strokeStyle='#fffaf0';ctx.lineWidth=Math.max(.6,w/900);ctx.lineCap='round';
          const steps=blur?blurSteps(blur,12):[0];
          ctx.globalAlpha=.45/steps.length;
          for(const dy of steps){ctx.beginPath();ctx.moveTo(x,y+dy);ctx.quadraticCurveTo(x+len/2+bend,y+bend+dy,x+len,y+len*.3+dy);ctx.stroke();}
        }
      }
      ctx.restore();return;
    }
    const t=Math.max(0,Number(time)||0),tick=filmTick(t);
    ctx.save();ctx.filter='none';clipSlots(ctx,canvas,slots);ctx.globalCompositeOperation='source-atop';
    if(hash(tick,7)<a*.04){
      const n=1+(hash(tick,8)<.25?1:0);
      for(let i=0;i<n;i++){
        const x=hash(tick,40+i)*w,y=hash(tick,70+i)*h,r=Math.max(.6,w*(.002+hash(tick,100+i)*.004));
        const dark=hash(tick,130+i)<.2;
        ctx.globalAlpha=dark?.35:.55;ctx.fillStyle=dark?'#1a1410':'#fffaf0';
        ctx.beginPath();ctx.ellipse(x,y,r,r*(.6+hash(tick,160+i)*.6),hash(tick,190+i)*Math.PI,0,Math.PI*2);ctx.fill();
      }
    }
    const bucket=Math.floor(t/5);
    for(let b=bucket-1;b<=bucket;b++){
      if(b<0 || hash(b^0x5c4a,3)>=.1+.6*a) continue;
      const start=b*5+hash(b,4)*3.4,dur=(3+hash(b,5)*6)/24;
      if(t<start||t>start+dur) continue;
      const x=hash(b,6)*w+(hash(tick,9)-.5)*1.5;
      ctx.globalAlpha=.22+.3*hash(b,7);ctx.strokeStyle='#fffaf0';
      ctx.lineWidth=Math.max(.7,w/1000);ctx.lineCap='round';
      ctx.beginPath();ctx.moveTo(x,-2);ctx.lineTo(x+(hash(b,10)-.5)*3,h+2);ctx.stroke();
    }
    if(hash(tick,5)<a*.02){
      const x=hash(tick,6)*w,y=hash(tick,7)*h,len=w*(.04+hash(tick,8)*.08),bend=len*(hash(tick,9)-.5);
      ctx.globalAlpha=.45;ctx.strokeStyle='#fffaf0';ctx.lineWidth=Math.max(.6,w/900);ctx.lineCap='round';
      ctx.beginPath();ctx.moveTo(x,y);ctx.quadraticCurveTo(x+len/2+bend,y+bend,x+len,y+len*.3);ctx.stroke();
    }
    ctx.restore();
  }
  // Warm light leaking in like an old projector: a glow appears at a seeded
  // random edge or corner, breathes with a little flicker, then fades while
  // the next one starts elsewhere. Deterministic from time, so seeking and
  // exporting reproduce the same leaks.
  // The leak schedule is generated event by event from the seed, with the
  // gap between events bounded, so leaks spread evenly over the whole reel
  // instead of clustering in one half by chance. Positions run continuously
  // around the frame perimeter, and peak strength varies widely.
  const leakSchedules=new Map();
  function leakEvents(seed,until){
    const sd=(Number(seed)>>>0)||0x1eac5eed;
    let sch=leakSchedules.get(sd);
    if(!sch){sch={events:[],next:.3+hash(sd,101)*1.5,index:0};leakSchedules.set(sd,sch);}
    const colors=['255,105,40','255,150,55','255,190,100','245,85,45','255,170,80'];
    while(sch.next<=until){
      const i=sch.index++;
      const dur=.9+hash(sd^i,23)*1.8;
      const strong=hash(sd^i,73)<.15;
      sch.events.push({
        start:sch.next,dur,
        u:hash(sd^i,37),
        r:.22+hash(sd^i,59)*.28,
        color:colors[Math.floor(hash(sd^i,61)*colors.length)%colors.length],
        peak:strong?1.0+hash(sd^i,67)*.3:.35+hash(sd^i,67)*.55
      });
      sch.next+=dur+.2+hash(sd^i,83)*1.6;
    }
    return sch.events;
  }
  function leakBlobs(w,h,time,seed){
    const t=Math.max(0,Number(time)||0),size=Math.max(w,h);
    const sd=(Number(seed)>>>0)||0x1eac5eed;
    const blobs=[];
    const perimeter=2*(w+h);
    for(const ev of leakEvents(sd,t)){
      if(t<ev.start||t>ev.start+ev.dur) continue;
      const p=(t-ev.start)/ev.dur;
      const env=Math.min(1,p/.18)*Math.min(1,(1-p)/.3);
      if(env<=0) continue;
      const d=ev.u*perimeter;
      let x,y;
      if(d<w){x=d;y=-h*.02;}
      else if(d<w+h){x=w*1.02;y=d-w;}
      else if(d<2*w+h){x=2*w+h-d;y=h*1.02;}
      else{x=-w*.02;y=perimeter-d;}
      // Projection flare: fixed to the screen and wavering slowly on its
      // own, independent of the frames passing through the gate.
      const waver=.85+.3*Math.sin(t*1.7+ev.u*37);
      const flick=(.82+.36*hash(sd^Math.floor(t*24),53))*waver;
      blobs.push({x:x+Math.sin(t*.9+ev.u*21)*w*.02,y:y+Math.cos(t*.7+ev.u*17)*h*.015,
        r:size*ev.r,color:ev.color,alpha:ev.peak*env*flick});
    }
    return blobs;
  }
  // How strong the leak is right now (0..1), so the film strip can wash its
  // sprocket holes and edge print down while a leak is on screen.
  function leakLevel(time,seed){
    let level=0;
    for(const b of leakBlobs(720,1280,time,seed)) level=Math.max(level,b.alpha);
    return Math.min(1,level);
  }
  function leak(ctx,w,h,amount,time,seed){
    if(!(amount>0))return;
    const a=clamp(amount/100);
    const blobs=leakBlobs(w,h,time,seed);
    if(!blobs.length) return;
    ctx.save();ctx.filter='none';ctx.globalCompositeOperation='screen';ctx.globalAlpha=1;
    for(const b of blobs){
      const g=ctx.createRadialGradient(b.x,b.y,0,b.x,b.y,b.r),alpha=Math.max(0,b.alpha)*a;
      g.addColorStop(0,`rgba(${b.color},${alpha})`);g.addColorStop(.45,`rgba(${b.color},${alpha*.5})`);g.addColorStop(1,`rgba(${b.color},0)`);
      ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
    }
    ctx.restore();
  }
  function vignette(ctx,w,h,amount){
    if(!(amount>0))return;
    ctx.save();ctx.filter='none';ctx.globalAlpha=1;
    ctx.translate(w/2,h/2);ctx.scale(w/2,h/2);
    const shade=ctx.createRadialGradient(0,0,.25,0,0,1.42);
    shade.addColorStop(0,'rgba(0,0,0,0)');shade.addColorStop(1,`rgba(0,0,0,${clamp(amount/100)*.85})`);
    ctx.fillStyle=shade;ctx.fillRect(-1,-1,2,2);ctx.restore();
  }
  // Halation: very bright parts spill a red-orange glow into the darker picture
  // around them, like light scattered back through the film base. Only inside
  // the slots, so white collage frames and gaps do not glow onto the photos.
  // Everything stays on the GPU (no pixel read-back, which stalls on iPhone):
  // the bright parts are picked by multiplying a 1/8 copy with itself four times
  // (x^16 per channel), tinted, blurred by scaling down and back up (no canvas
  // filter, so every device draws the same glow), and the light itself is taken
  // back out so only the spill remains.
  const halationSurfaces={};
  function halationSurface(key,w,h){
    const c=halationSurfaces[key]||(halationSurfaces[key]=root.document.createElement('canvas'));
    if(c.width!==w||c.height!==h){c.width=w;c.height=h;}
    return c;
  }
  function halation(canvas,amount,slots){
    if(!(amount>0)||!root.document)return;
    const a=clamp(amount/100),w=canvas.width,h=canvas.height;
    const sw=Math.max(8,Math.round(w/8)),sh=Math.max(8,Math.round(h/8));
    let src=halationSurface('a',sw,sh),dst=halationSurface('b',sw,sh);
    const first=src.getContext('2d');
    first.save();first.filter='none';first.globalAlpha=1;first.globalCompositeOperation='copy';first.imageSmoothingEnabled=true;
    first.drawImage(canvas,0,0,sw,sh);first.restore();
    for(let i=0;i<4;i++){
      const dx=dst.getContext('2d');
      dx.globalCompositeOperation='copy';dx.drawImage(src,0,0);
      dx.globalCompositeOperation='multiply';dx.drawImage(src,0,0);
      [src,dst]=[dst,src];
    }
    const sx=src.getContext('2d');
    sx.globalCompositeOperation='multiply';sx.fillStyle='rgb(255,78,34)';sx.fillRect(0,0,sw,sh);
    if(slots?.length){
      // Keep only light inside the slots, one small pixel in from their edges.
      sx.globalCompositeOperation='destination-in';sx.fillStyle='#000';sx.beginPath();
      for(const slot of slots){
        const x=slot.left*sw+1,y=slot.top*sh+1,rw=slot.width*sw-2,rh=slot.height*sh-2;
        if(rw>0&&rh>0) sx.rect(x,y,rw,rh);
      }
      sx.fill();
    }
    sx.globalCompositeOperation='source-over';
    // Wide glow: halve twice and scale back up (about 32px at 720 wide).
    const hw=Math.max(2,Math.round(sw/2)),hh=Math.max(2,Math.round(sh/2)),qw=Math.max(2,Math.round(sw/4)),qh=Math.max(2,Math.round(sh/4));
    const half=halationSurface('half',hw,hh),quarter=halationSurface('quarter',qw,qh);
    const hx=half.getContext('2d'),qx=quarter.getContext('2d');
    hx.globalCompositeOperation='copy';hx.drawImage(src,0,0,hw,hh);
    qx.globalCompositeOperation='copy';qx.drawImage(half,0,0,qw,qh);
    const glow=halationSurface('glow',sw,sh),gx=glow.getContext('2d');
    gx.save();gx.imageSmoothingEnabled=true;gx.globalAlpha=1;gx.globalCompositeOperation='copy';gx.drawImage(src,0,0);
    gx.globalCompositeOperation='lighter';gx.globalAlpha=.6;gx.drawImage(quarter,0,0,sw,sh);
    // The light itself stays white: take the light back out so only the spill remains.
    gx.globalAlpha=1;gx.globalCompositeOperation='difference';gx.drawImage(src,0,0);gx.restore();
    const ctx=canvas.getContext('2d');ctx.save();ctx.filter='none';
    clipSlots(ctx,canvas,slots);
    ctx.globalCompositeOperation='screen';ctx.globalAlpha=a;ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
    ctx.drawImage(glow,0,0,w,h);ctx.restore();
  }
  // Observation (PuyoReel ?diag=1): when the page sets PuyoReelMoods.stats, time each texture that is drawn.
  function measured(name,fn){
    const stats=root.PuyoReelMoods?.stats;
    if(!stats) return fn();
    const start=performance.now();
    try{return fn();}finally{
      const spent=performance.now()-start,entry=stats[name]||(stats[name]={count:0,ms:0,max:0});
      entry.count++;entry.ms+=spent;entry.max=Math.max(entry.max,spent);
    }
  }
  const timed=(name,fn,amountAt)=>(...args)=>args[amountAt]>0?measured(name,()=>fn(...args)):undefined;
  // Version stamp shown in PuyoReel's diagnostics (?diag=1); raise it with every change.
  const build='2026-12-19-d';
  root.PuyoReelFilters={build,recipes,find,grade,lut,sample,width,height,glsl,recommended,normalize,exportBoost,
    grain:timed('grain',grain,1),dust:timed('dust',dust,1),halation:timed('halation',halation,1),vignette:timed('vignette',vignette,3),leak:timed('leak',leak,3),leakLevel,flicker,drawBakedLeak,stripOffset,stripBlur:filmStripBlur};
})(globalThis);
