const {test}=require('node:test');
const assert=require('node:assert/strict');
require('../../lib/puyo-reel-moods.js');
const {boundary}=globalThis.PuyoReelMoods;
const photo=duration=>({type:'photo',duration});

test('automatic film leaks remain automatic, but an explicit fade replaces them',()=>{
  assert.equal(boundary({id:'reel_film'},photo(4),photo(4),2).type,'lightleak');
  const manual=boundary({id:'reel_film',sceneTransition:'fade'},photo(4),photo(4),2);
  assert.equal(manual.type,'fade');assert.equal(manual.reelBounce,undefined);
});

test('manual choices override the mood, including a motionless archive and a cinematic fade',()=>{
  assert.equal(boundary({id:'reel_archive',sceneTransition:'slide-left'},photo(4),photo(4),0).type,'slide-left');
  const slime=boundary({id:'reel_natural',sceneTransition:'jelly'},photo(4),photo(4),0);
  assert.equal(slime.type,'fade');assert.equal(slime.reelBounce,'slime');
  const cut=boundary({id:'reel_cinema',sceneTransition:'none'},photo(4),photo(4),0);
  assert.deepEqual(cut,{type:'none',duration:0});
});

test('short-photo cuts do not erase the chosen effect, which returns at longer durations',()=>{
  const settings={id:'reel_slime',sceneTransition:'page'};
  assert.equal(boundary(settings,photo(.15),photo(2),0).type,'none');
  assert.equal(settings.sceneTransition,'page');
  const restored=boundary(settings,photo(2),photo(2),0);
  assert.equal(restored.type,'page');assert.ok(restored.duration<2);
  assert.equal(boundary(settings,photo(2),undefined,0).type,'none');
});

test('reduced motion replaces movement with fades while keeping explicit cuts',()=>{
  for(const sceneTransition of ['slide-up','zoom','page','jelly','flip','black','white']){
    const result=boundary({id:'reel_pop',sceneTransition,animate:false},photo(2),photo(2),0);
    assert.equal(result.type,'fade');assert.equal(result.reelBounce,undefined);
  }
  assert.equal(boundary({id:'reel_pop',sceneTransition:'none',animate:false},photo(2),photo(2),0).type,'none');
});


test('requested choices map to supported transitions in both layouts',()=>{
  const choices={flip:'横にクルッ',zoom:'ズーム',black:'暗転',white:'ホワイトアウト'};
  for(const layout of ['collage','slideshow'])for(const [type,label] of Object.entries(choices)){
    assert.equal(globalThis.PuyoReelMoods.sceneTransitions[type].label,label);
    const result=boundary({id:'reel_archive',layout,sceneTransition:type},photo(2),photo(2),0);
    assert.equal(result.type,type);assert.ok(result.duration>0 && result.duration<=.8);
    assert.equal(boundary({id:'reel_archive',layout,sceneTransition:type},photo(.15),photo(2),0).type,'none');
  }
});

test('horizontal flip swaps faces only at the narrow edge, without mirroring the next face',()=>{
  const {flip}=globalThis.PuyoReelMoods;
  let depth=0,scales=[],faces=[];
  const ctx={save(){depth++;},restore(){depth--;},translate(){},scale(x,y){scales.push([x,y]);}};
  const from=()=>faces.push('from'),to=()=>faces.push('to');
  flip(ctx,100,200,0,from,to);flip(ctx,100,200,.25,from,to);
  flip(ctx,100,200,.5,from,to);flip(ctx,100,200,.75,from,to);flip(ctx,100,200,1,from,to);
  assert.deepEqual(faces,['from','from','to','to']);assert.equal(depth,0);
  assert.equal(scales.length,4);assert.equal(scales[0][0],1);assert.equal(scales[3][0],1);
  assert.ok(scales.every(([x,y])=>x>0 && x<=1 && y===1));
  assert.throws(()=>flip(ctx,100,200,.2,()=>{throw Error('draw failed');},to));assert.equal(depth,0);
});
