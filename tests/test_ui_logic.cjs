// Execute the actual UI script in Node with a minimal DOM double. Not a browser test.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {test}=require('node:test');
const path=require('node:path');
const root=path.join(__dirname,'..');
const fixtures=path.join(root,'tests/fixtures');
const read=(name)=>JSON.parse(fs.readFileSync(path.join(fixtures,name),'utf8'));
const src=fs.readFileSync(path.join(root,'dashboard/static/app.js'),'utf8');
const context=vm.createContext({console});
vm.runInContext(src.slice(0,src.indexOf("$('solve').onclick")),context);
const f=vm.runInContext('({normalizeImport,integerTicks,comparisonRow})',context);
const canonical=x=>JSON.parse(JSON.stringify(x));
const project=read('project.json');
const result=read('synthetic_result.json');
test('synthetic project round trip preserves definition',()=>assert.deepEqual(canonical(f.normalizeImport(project)),{kind:'project',project}));
test('synthetic result JSON recovers exactly the original project',()=>assert.deepEqual(canonical(f.normalizeImport(result)),{kind:'result',project}));
test('result recovery ignores stored schedule and status',()=>{const r=structuredClone(result);r.status='fabricated';r.starts={};r.makespan=0;assert.deepEqual(canonical(f.normalizeImport(r).project),project)});
test('incomplete result activity is rejected',()=>{const r=structuredClone(result);delete r.activities[2].predecessors;assert.throws(()=>f.normalizeImport(r),/incomplete/)});
test('invalid project is rejected without changing source',()=>{const p=structuredClone(project);p.tasks[0].demands=[4,1];const before=JSON.stringify(p);assert.throws(()=>f.normalizeImport(p),/demand/);assert.equal(JSON.stringify(p),before)});
test('duplicate predecessors rejected',()=>{const p=structuredClone(project);p.tasks[4].predecessors=['C','C'];assert.throws(()=>f.normalizeImport(p),/predecessor/)});
test('cycle rejected',()=>{const p=structuredClone(project);p.tasks[0].predecessors=['E'];assert.throws(()=>f.normalizeImport(p),/cycle/)});
test('unknown predecessor rejected',()=>{const p=structuredClone(project);p.tasks[0].predecessors=['missing'];assert.throws(()=>f.normalizeImport(p),/predecessor/)});
test('integer axis ticks include endpoints',()=>{for(const n of [0,1,3,8,13,2000]){const t=f.integerTicks(n);assert.equal(t[0],0);assert.equal(t.at(-1),n);assert.ok(t.every(Number.isInteger));assert.equal(new Set(t).size,t.length)}});
test('comparison keeps analytical bound separate from solver bound',()=>assert.deepEqual(canonical(f.comparisonRow('cp-sat',result,null)),['cp-sat','OPTIMAL',13,12,13,'PASS','']));
test('comparison preserves missing-solver error without invented values',()=>assert.deepEqual(canonical(f.comparisonRow('cp-sat',null,'No fallback executed')),['cp-sat','ERROR','—','—','—','—','No fallback executed']));
test('unknown solver result does not invent feasible schedule',()=>assert.deepEqual(canonical(f.comparisonRow('cp-sat',{status:'UNKNOWN',analytical_lower_bound:12},null)),['cp-sat','UNKNOWN','—',12,'—','—','']));

// Exercise the actual invalidation function with DOM doubles, not a real browser.
test('invalidate clears stale schedule, comparison, charts and downloads',()=>{
 const els={};
 for(const id of ['comparison','comparison-rows','status','metrics','downloads','result-note','gantt','usage'])els[id]={hidden:false,textContent:'stale',children:['stale'],replaceChildren(){this.children=[];this.textContent=''},classList:{add(){}}};
 context.document={getElementById:id=>els[id]};
 vm.runInContext('result={status:"OPTIMAL"}; invalidate()',context);
 assert.equal(vm.runInContext('result',context),null);
 assert.equal(els.status.textContent,'NOT RUN');
 assert.equal(els.comparison.hidden,true);assert.equal(els.downloads.hidden,true);
 assert.deepEqual(els.metrics.children,[]);assert.deepEqual(els['comparison-rows'].children,[]);
 assert.equal(els.gantt.textContent,'No schedule to display.');assert.equal(els.usage.textContent,'No resource usage to display.');
});
