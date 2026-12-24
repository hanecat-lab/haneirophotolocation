const {test}=require('node:test');
const assert=require('node:assert/strict');
require('../../lib/puyo-reel-timed.js');
const {plan,select}=globalThis.PuyoReelTimed;

test('plans count the initial frame and preserve the requested total in all modes',()=>{
  for(const [mode,cells,batch,count] of [['slideshow',1,1,8],['collage',4,1,32],['shuffle',4,2,18]]){
    const result=plan(15,2,mode,cells,batch);
    assert.deepEqual(result.spans,[2,2,2,2,2,2,2,1]);
    assert.equal(result.count,count);
  }
  assert.deepEqual(plan(4.1,2,'slideshow',1,1).spans,[2,1,1.1]);
  assert.deepEqual(plan(1,2,'slideshow',1,1).spans,[1]);
  assert.equal(plan(15,0,'shuffle',4,1),null);
});

test('chronological selection samples across the pool and retains clustered fixed photos',()=>{
  const pool=Array.from({length:120},(_,i)=>i);
  assert.deepEqual(select(pool,8,'time',[],()=>0),[0,15,30,45,60,75,90,105]);
  const withFixed=select(pool,8,'time',[1,2,3],()=>0);
  assert.equal(withFixed.length,8);
  assert.deepEqual(withFixed.slice(0,3),[1,2,3]);
  assert.ok(withFixed.at(-1)>=100);
  assert.deepEqual([...new Set(withFixed)],withFixed.slice().sort((a,b)=>a-b));
});

test('random selection never repeats a photo and keeps the fixed picks',()=>{
  const pool=Array.from({length:12},(_,i)=>i);
  const selected=select(pool,10,'random',[3,5],()=>.4);
  assert.equal(new Set(selected).size,10);
  assert.ok(selected.includes(3) && selected.includes(5));
  assert.equal(select(pool,13,'random'),null);
});
