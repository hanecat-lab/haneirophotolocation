// 顔検出 YuNet（横顔・小さい顔・暗い場所に強い）。ONNX Runtime Web で動かす。中身を変える時はファイル名の番号も上げる（sw.js が保存した版を先に使うため）。
import * as ort from './ort-1.20.1.wasm.min.mjs';
const at=name=>new URL(name,import.meta.url).href,SIZE=640;
export async function createYunet(){
 ort.env.wasm.numThreads=1;
 ort.env.wasm.wasmPaths={mjs:at('./ort-1.20.1-simd-threaded.mjs'),wasm:at('./ort-1.20.1-simd-threaded.wasm')};
 const session=await ort.InferenceSession.create(at('./face_detection_yunet_2023mar.onnx'),{executionProviders:['wasm']});
 const canvas=document.createElement('canvas');canvas.width=canvas.height=SIZE;
 const ctx=canvas.getContext('2d',{willReadFrequently:true}),input=new Float32Array(3*SIZE*SIZE);
 let queue=Promise.resolve();
 // source の一部（region、省略時は全体）を縦横比のまま 640×640 に収めて調べる。返す位置は source の画素。
 async function run(source,region,minScore,mirror=false){
  const r=region||{x:0,y:0,w:source.width,h:source.height},k=SIZE/Math.max(r.w,r.h);
  ctx.fillStyle='#000';ctx.fillRect(0,0,SIZE,SIZE);
  if(mirror)ctx.setTransform(-1,0,0,1,SIZE,0);ctx.drawImage(source,r.x,r.y,r.w,r.h,0,0,r.w*k,r.h*k);ctx.setTransform(1,0,0,1,0,0);
  const d=ctx.getImageData(0,0,SIZE,SIZE).data,n=SIZE*SIZE;
  for(let i=0,j=0;i<n;i++,j+=4){input[i]=d[j+2];input[i+n]=d[j+1];input[i+2*n]=d[j]}
  const out=await session.run({[session.inputNames[0]]:new ort.Tensor('float32',input,[1,3,SIZE,SIZE])}),found=[];
  for(const s of [8,16,32]){
   const cls=out['cls_'+s].data,obj=out['obj_'+s].data,box=out['bbox_'+s].data,kps=out['kps_'+s].data,cols=SIZE/s;
   for(let i=0;i<cls.length;i++){
    const score=Math.sqrt(Math.min(1,Math.max(0,cls[i]))*Math.min(1,Math.max(0,obj[i])));if(score<minScore)continue;
    // 何も写っていない背景を画面いっぱいの顔とみなすことがある。大きい枠は確信度が高い時だけ採る。
    if(Math.max(box[i*4+2],box[i*4+3])>Math.log(SIZE*.4/s)&&score<.75)continue;
    const col=i%cols,row=Math.floor(i/cols),w=Math.exp(box[i*4+2])*s,h=Math.exp(box[i*4+3])*s,cx=(col+box[i*4])*s,cy=(row+box[i*4+1])*s;
    const p=q=>({x:r.x+(col+kps[i*10+q*2])*s/k,y:r.y+(row+kps[i*10+q*2+1])*s/k}),a=p(3),b=p(4);
    // 目・目・鼻・口の中央（MediaPipe の顔検出と同じ並び）
    found.push({x:r.x+(cx-w/2)/k,y:r.y+(cy-h/2)/k,w:w/k,h:h/k,score,landmarks:[p(0),p(1),p(2),{x:(a.x+b.x)/2,y:(a.y+b.y)/2}]});
   }
  }
  found.sort((a,b)=>b.score-a.score);const keep=[];
  for(const f of found)if(!keep.some(o=>{const iw=Math.min(o.x+o.w,f.x+f.w)-Math.max(o.x,f.x),ih=Math.min(o.y+o.h,f.y+f.h)-Math.max(o.y,f.y),i=iw>0&&ih>0?iw*ih:0;return i/(o.w*o.h+f.w*f.h-i)>.3}))keep.push(f);
  return keep;
 }
 // 1つの入力領域を使い回すため、呼び出しは順番に行う。
 const inOrder=work=>{const job=queue.then(work);queue=job.catch(()=>{});return job};
 return {
  detect(source,{region=null,minScore=.5}={}){return inOrder(()=>run(source,region,minScore))},
  // 見つけた顔を中央に置いて拡大し、そのままと左右反転の2回で調べ直した確信度。手や照明を顔と間違えた時は低くなる（ライブ映像の実測: 間違いは最大0.37）。
  check(source,face){return inOrder(async()=>{
   const s=Math.max(face.w,face.h),q=s*4,region={x:face.x+face.w/2-q/2,y:face.y+face.h/2-q/2,w:q,h:q},mid=q/2,out=[];
   // 反転した時の位置は region の中で左右が入れ替わるが、顔は中央にあるので中央からの距離だけで見る。
   for(const mirror of [false,true])out.push(Math.max(0,...(await run(source,region,.2,mirror)).filter(f=>Math.hypot(f.x+f.w/2-region.x-mid,f.y+f.h/2-region.y-mid)<.5*s).map(f=>f.score)));
   return out;
  })}
 };
}
