// Reproducible catalog algorithm benchmark; pure JavaScript, not DOM/network.
// Run: node --expose-gc benchmarks/catalog.mjs
import { performance } from 'node:perf_hooks';
import { CatalogIndex, submissionProgress } from '../frontend/public-build/catalog-index.js';
import assert from 'node:assert/strict';

function summary(samples) {
 const sorted=[...samples].sort((a,b)=>a-b);
 const p=q=>+sorted[Math.min(sorted.length-1,Math.ceil(sorted.length*q)-1)].toFixed(3);
 return {p50:p(.50),p95:p(.95),p99:p(.99),samples:sorted.length};
}
function measure(fn,n=60) {
 const samples=[];let count=0;
 for(let i=0;i<5;i++)fn(i);
 for(let i=0;i<n;i++){const s=performance.now();count+=fn(i);samples.push(performance.now()-s)}
 return { ...summary(samples),count };
}
const output=[];
for(const n of [1000,10000,50000,100000]){
 const topics=['Arrays','Graphs','Trees','Dynamic Programming','Sorting','Strings','Hash map','Binary Search','Geometry','Number Theory'];
 const rows=Array.from({length:n},(_,i)=>({id:'perf-'+i,title:topics[i%10]+' challenge '+i,
  topics:[topics[i%10],topics[Math.floor(i/13)%10]],category:i%17?'Algorithms':'SQL',difficulty:['Easy','Medium','Hard'][i%3],rating:800+i%1800}));
 const history=rows.slice(0,n/10).map((p,i)=>({submit:true,problem:p.id,status:i%3?'wrong_answer':'accepted'}));
 const progress=submissionProgress(history);
 const filters=[
  {query:'graph',topic:'Graphs',difficulty:'Medium',category:'Algorithms'},
  {query:'challenge 123',status:'unsolved'},
  {query:'',category:'SQL',topic:'Trees',rating:'1200:1599'},
  {query:'Dynamic Programming',difficulty:'Hard'},
  {query:'ch',status:'solved'},
  {query:'missing'}
 ];
 function old(f){
  const submitted=history.filter(r=>r.submit&&!['queued','running'].includes(r.status));
  const solved=new Set(submitted.filter(r=>r.status==='accepted').map(r=>r.problem)),attempted=new Set(submitted.map(r=>r.problem));
  const query=(f.query||'').trim().toLowerCase(),bounds=(f.rating||'').split(':').map(Number);
  return rows.filter((p,i)=>{
   const topics=p.topics||[],state=solved.has(p.id)?'solved':attempted.has(p.id)?'attempted':'unsolved';
   return (!f.category||(p.category||'Algorithms')===f.category)&&(!f.topic||topics.includes(f.topic))&&
    (!f.difficulty||String(p.difficulty).toLowerCase()===f.difficulty.toLowerCase())&&(!f.status||state===f.status)&&
    (!f.rating||(p.rating!=null&&Number(p.rating)>=bounds[0]&&Number(p.rating)<=bounds[1]))&&
    (!query||[p.id,p.title,...topics,i+1].join(' ').toLowerCase().includes(query));
  });
 }
 global.gc?.();
 const heapBefore=process.memoryUsage().heapUsed;const start=performance.now();const index=new CatalogIndex(rows);const buildMs=performance.now()-start;
 global.gc?.();const extraHeap=process.memoryUsage().heapUsed-heapBefore;
 for(const f of filters)assert.deepEqual(index.match(f,progress),old(f));
 const before=measure(i=>old(filters[i%filters.length]).length);
 const after=measure(i=>index.match(filters[i%filters.length],progress).length);
 assert.equal(before.count,after.count);
 const ids=Array.from({length:100},(_,i)=>'perf-'+((i*9973+811)%n));
 const lookupBefore=measure(()=>ids.reduce((a,id)=>a+(rows.find(p=>p.id===id)?1:0),0),30);
 const lookupAfter=measure(()=>ids.reduce((a,id)=>a+(index.get(id)?1:0),0),30);
 output.push({n,buildMs:+buildMs.toFixed(2),extraHeapMiB:+(extraHeap/1048576).toFixed(2),filterBeforeMs:before,filterAfterMs:after,lookup100BeforeMs:lookupBefore,lookup100AfterMs:lookupAfter});
 global.gc?.();
}
console.log(JSON.stringify({node:process.version,output},null,2));
