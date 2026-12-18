const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
require('../../lib/puyo-reel-filters.js');
const {stripOffset}=globalThis.PuyoReelFilters;

// The film strip's grain and dust (drawn in Vlog-Studio) must sit exactly on
// the frames PuyoCollage draws, so both must place the strip the same way.
const html=fs.readFileSync(path.join(__dirname,'../../PuyoCollage.html'),'utf8');
const start=html.indexOf('function filmStripOffset(');
const end=html.indexOf('\nfunction drawFilmStripFrame(');
const filmStripOffset=new Function(html.slice(start,end)+'\nreturn filmStripOffset;')();

test('stripOffset matches PuyoCollage filmStripOffset',()=>{
  for(const plan of [{interval:2.4,dwell:.8,pulldownDur:0},{interval:1.6,dwell:.5,pulldownDur:0},{interval:2,dwell:.8,pulldownDur:.35},{interval:.6,dwell:.9,pulldownDur:.35}]){
    for(let t=0;t<12;t+=0.037){
      assert.deepEqual(stripOffset(plan,t),filmStripOffset(plan,t),`interval ${plan.interval} t ${t}`);
    }
  }
});
