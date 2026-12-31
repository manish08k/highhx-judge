import assert from 'node:assert/strict';
import {CatalogIndex, submissionProgress} from '../frontend/public-build/catalog-index.js';
import fs from 'node:fs';

const rows = JSON.parse(fs.readFileSync(new URL('../frontend/highh-first-page.txt',import.meta.url))).concat(
  JSON.parse(fs.readFileSync(new URL('../frontend/highh-rest.txt',import.meta.url))));
const history = rows.slice(0,62).map((p,i)=>({problem:p.id,submit:true,status:['queued','running','accepted','wrong_answer','error'][i%5]}));
const progress=submissionProgress(history);
const index=new CatalogIndex(rows);
function reference(f) {
 const query=(f.query||'').trim().toLowerCase(), bounds=(f.rating||'').split(':').map(Number);
 return rows.filter((p,i)=>{
  const topics=p.topics||[], state=progress.solved.has(p.id)?'solved':progress.attempted.has(p.id)?'attempted':'unsolved';
  return (!f.category||(p.category||'Algorithms')===f.category)&&(!f.topic||topics.includes(f.topic))&&
    (!f.difficulty||String(p.difficulty).toLowerCase()===f.difficulty.toLowerCase())&&
    (!f.status||state===f.status)&&(!f.reviewOnly||state!=='solved')&&
    (!f.rating||(p.rating!=null&&Number(p.rating)>=bounds[0]&&Number(p.rating)<=bounds[1]))&&
    (!query||[p.id,p.title,...topics,i+1].join(' ').toLowerCase().includes(query));
 });
}
let count=0;
for(const category of ['', 'Algorithms','SQL','missing'])for(const difficulty of ['','Easy','mEDIUM','Hard'])
for(const topic of ['','Arrays','Binary Search','not-a-topic'])for(const query of ['','  sum ','1','seaRch','a b'])
for(const status of ['','solved','attempted','unsolved']) {
  const f={category,difficulty,topic,query,status,rating:count%3?'':'1200:1599',reviewOnly:count%7===0};
  assert.deepEqual(index.match(f,progress),reference(f),JSON.stringify(f));count++;
}
rows.forEach((p,i)=>{assert.equal(index.get(p.id),p);assert.equal(index.position(p.id),i)});
assert.equal(index.position('missing'),-1);
assert.deepEqual(new CatalogIndex().match(),[]);
assert.deepEqual(index.match({query:'a title that does not exist'}),[]);
assert.equal(progress.count,history.filter(r=>!['queued','running'].includes(r.status)).length);
console.log('Catalog regression:',count,'filter combinations; all',rows.length,'ID/position lookups passed.');
