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
  for(const sceneTransition of ['slide-up','zoom','page','jelly']){
    const result=boundary({id:'reel_pop',sceneTransition,animate:false},photo(2),photo(2),0);
    assert.equal(result.type,'fade');assert.equal(result.reelBounce,undefined);
  }
  assert.equal(boundary({id:'reel_pop',sceneTransition:'none',animate:false},photo(2),photo(2),0).type,'none');
});
