const {test}=require('node:test');
const assert=require('node:assert/strict');
require('../../lib/puyo-reel-filters.js');
require('../../lib/puyo-reel-moods.js');
const filters=globalThis.PuyoReelFilters;

test('all seven color recipes stay distinct and bounded',()=>{
  assert.equal(filters.recipes.length,7);
  const inputs=[[.1,.2,.35],[.7,.35,.22],[.2,.7,.3],[.95,.9,.8]];
  const outputs=filters.recipes.map((r,p)=>{
    const before=inputs.map(c=>filters.sample(c,p));
    assert.ok(before.flat().every(v=>v>=0&&v<=1));
    return before.flat().map(v=>v.toFixed(3)).join(',');
  });
  assert.equal(new Set(outputs).size,7);
});

test('LUT interpolation agrees with the recipe at grid points and preserves neutral interpolation',()=>{
  for(let p=0;p<7;p++)for(const rgb of [[0,0,0],[1,1,1],[.25,.5,.75],[1,0,.5]]){
    const expected=filters.grade(rgb,p),actual=filters.sample(rgb,p);
    actual.forEach((v,k)=>assert.ok(Math.abs(v-expected[k])<=.5/255+1e-8));
  }
});

test('recommendations remain separate from manual settings and legacy IDs are not aliases',()=>{
  assert.deepEqual(filters.recommended('tealOrange'),{grain:34,vignette:22,leak:0,dust:0});
  assert.deepEqual(filters.recommended('none','reel_film'),{grain:20,vignette:0,leak:30,dust:20});
  assert.deepEqual(filters.recommended('vintage'),{grain:0,vignette:0,leak:30,dust:20});
  assert.deepEqual(filters.normalize({grain:130,vignette:-10}),{grain:100,vignette:0,leak:0,dust:0});
  assert.deepEqual(filters.normalize({grain:5,vignette:5,leak:140,dust:30}),{grain:5,vignette:5,leak:100,dust:30});
  assert.equal(filters.normalize(null),null);
  assert.equal(filters.find('dark-cinema'),undefined);assert.equal(filters.find('faded'),undefined);
});

test('manual texture, including zero, replaces the film mood grain instead of stacking it',()=>{
  let fills=0;
  const ctx={save(){},restore(){},translate(){},scale(){},fillRect(){fills++;}};
  const settings={id:'reel_film',texture:{grain:0,vignette:0}};
  globalThis.PuyoReelMoods.frame(ctx,100,200,settings,1,3,()=>true);
  assert.equal(fills,0);
  globalThis.PuyoReelMoods.frame(ctx,100,200,{id:'reel_film'},1,3,()=>true);
  assert.equal(fills,90);
});

// Exercise the actual studio parser and CPU fallback, not a second implementation.
const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../../Vlog-Studio.html'),'utf8');
const between=(a,b)=>source.slice(source.indexOf(a),source.indexOf(b,source.indexOf(a)));
const context=vm.createContext({PuyoReelFilters:filters});
vm.runInContext(`const vlogDarkCinemaMix=.9;\n${between('const vlogFilterKinds=','const createVlogFilterRenderer=')}\nglobalThis.apply=(rgb,id,strength)=>{const data=Uint8ClampedArray.from([...rgb,255]);vlogFilterColor(data,0,parseVlogFilter('url(#vlog-recipe-'+id+'-'+strength*100+')'));return Array.from(data);};`,context);

test('studio CPU fallback parses all recipes and strength zero restores the original pixels',()=>{
  for(let p=0;p<7;p++){
    const input=[168,91,50];
    assert.deepEqual(Array.from(context.apply(input,p,0)),[...input,255]);
    const full=Array.from(context.apply(input,p,100)),half=Array.from(context.apply(input,p,50));
    const expected=filters.sample(input.map(v=>v/255),p).map(v=>Math.round(v*255));
    assert.deepEqual(full,[...expected,255]);
    half.slice(0,3).forEach((v,k)=>assert.ok(Math.abs(v-(input[k]+full[k])/2)<=1));
  }
});
