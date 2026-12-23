const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../../PuyoCollage.html'),'utf8');
const source=html.match(/function reelSlotPicker\(count,random,seed\)\{[\s\S]*?\n\}/)?.[0];
assert.ok(source,'Use the production slot picker');
const picker=vm.runInNewContext(source+';reelSlotPicker');

test('random batches stay balanced, unique and within the feasible repeat limit',()=>{
  for(let count=2;count<=16;count++) for(let size=1;size<=Math.min(3,count);size++){
    for(let seed=0;seed<32;seed++){
      const pick=picker(count,true,seed),uses=Array(count).fill(0),runs=Array(count).fill(0);
      const limit=size<count?Math.max(2,Math.ceil(size/(count-size))):Infinity;
      for(let step=0;step<160;step++){
        const targets=Array.from(pick(size,size)),chosen=new Set(targets);
        const message=`slots=${count} batch=${size} seed=${seed} step=${step}`;
        assert.equal(targets.length,size,message);assert.equal(chosen.size,size,message);
        assert.ok(targets.every(i=>i>=0 && i<count),message);
        for(let i=0;i<count;i++){
          if(chosen.has(i)){uses[i]++;runs[i]++;}else runs[i]=0;
          assert.ok(runs[i]<=limit,message);
        }
        assert.ok(Math.max(...uses)-Math.min(...uses)<=1,message);
      }
    }
  }
});

test('ten single-photo changes across four slots produce counts 3,3,2,2',()=>{
  const pick=picker(4,true,123),counts=[0,0,0,0];
  for(let i=0;i<10;i++) counts[pick(1,1)[0]]++;
  assert.deepEqual(counts.sort(),[2,2,3,3]);
});

test('the seed reproduces a plan; other seeds provide different permutations',()=>{
  const plan=seed=>{const pick=picker(6,true,seed);return Array.from({length:30},()=>Array.from(pick(2,2)));};
  assert.deepEqual(plan(42),plan(42));
  assert.notDeepEqual(plan(42),plan(43));
  const singles=picker(5,true,42);
  const rounds=Array.from({length:8},()=>Array.from({length:5},()=>singles(1,1)[0]));
  rounds.forEach(round=>assert.equal(new Set(round).size,5));
  assert.ok(new Set(rounds.map(r=>r.join(','))).size>1);
});

test('reading order and the no-spares two-slot swap retain their original advance',()=>{
  const pick=picker(4,false,123);
  assert.deepEqual(Array.from(pick(2,1)),[0,1]);
  assert.deepEqual(Array.from(pick(2,1)),[1,2]);
  assert.deepEqual(Array.from(pick(2,1)),[2,3]);
  assert.deepEqual(Array.from(pick(2,1)),[3,0]);
});
