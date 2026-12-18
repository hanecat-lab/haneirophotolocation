const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
require('../../lib/puyo-reel-filters.js');
const {stripOffset,stripBlur}=globalThis.PuyoReelFilters;

// The film strip's grain and dust (drawn in Vlog-Studio) must sit exactly on
// the frames PuyoCollage draws, so both must place the strip the same way.
const html=fs.readFileSync(path.join(__dirname,'../../PuyoCollage.html'),'utf8');
const start=html.indexOf('const FILM_PULL=');
const end=html.indexOf('\nlet filmStripLayer=null;');
const {filmStripOffset,filmStripBlur}=new Function(html.slice(start,end)+'\nreturn {filmStripOffset,filmStripBlur};')();

const plans=[{interval:2.5,count:12,shape:'peek'},{interval:1.6,count:5,shape:'full'},{interval:.4,count:3,shape:'peek'},{interval:2,photoIds:[4,5,6,7],shape:'peek'}];

test('stripOffset and stripBlur match PuyoCollage',()=>{
  for(const plan of plans){
    for(let t=0;t<12;t+=0.013){
      assert.deepEqual(stripOffset(plan,t),filmStripOffset(plan,t),`interval ${plan.interval} t ${t}`);
      assert.equal(stripBlur(plan,t,720),filmStripBlur(plan,t,720),`blur interval ${plan.interval} t ${t}`);
    }
  }
});

test('the strip does not jump when it stops or starts moving',()=>{
  for(const plan of plans){
    const len=plan.interval*(plan.count||plan.photoIds.length)*2;
    let prev=stripOffset(plan,0);
    for(let t=.001;t<len;t+=.001){
      const cur=stripOffset(plan,t);
      // 1px at 1080 is about 0.0006 frames; one step may move at most the claw's speed.
      assert.ok(Math.abs(cur.offset-prev.offset)<.02,`offset jump at ${t}`);
      assert.ok(Math.abs(cur.x-prev.x)<.2,`x jump at ${t}`);
      assert.ok(Math.abs(cur.rot-prev.rot)<.02,`rot jump at ${t}`);
      prev=cur;
    }
  }
});

test('stop errors repeat on every loop and blur is zero while standing',()=>{
  const plan=plans[0],loop=plan.interval*plan.count;
  for(let t=.3;t<loop;t+=.5){
    assert.ok(Math.abs(stripOffset(plan,t+loop).x-stripOffset(plan,t).x)<1e-9);
    assert.equal(Math.round((stripOffset(plan,t+loop).offset-stripOffset(plan,t).offset)*1e9)/1e9,plan.count);
  }
  assert.equal(stripBlur(plan,1,720),0);
  assert.ok(stripBlur(plan,2.5-.36+.01,720)>8&&stripBlur(plan,2.5-.36+.01,720)<=16*720/1080+1e-9);
});
