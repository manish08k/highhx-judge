import assert from 'node:assert/strict';
import {normalizeFilters,feedParams,emptyFeed,readPage,validIntent,requestJSON} from '../frontend/public-build/community-state.js';

const initial = normalizeFilters();
assert.deepEqual(initial,{kind:'',category:'',q:'',state:'',saved:false});
assert.equal(emptyFeed(initial).type,'new');
assert.match(emptyFeed(initial).title,/first conversation/);
for (const input of [{kind:'question'},{category:'Algorithms'},{q:'search'},{state:'resolved'}])
  assert.equal(emptyFeed(input).type,'filtered');
assert.equal(emptyFeed({saved:'1'}).type,'saved');
assert.deepEqual(normalizeFilters({kind:'project',state:'open',category:'unknown',q:'  hello  ',saved:'no'}),{kind:'project',state:'',category:'',q:'hello',saved:false});
assert.equal(normalizeFilters({q:'a'.repeat(170)}).q.length,150);
assert.deepEqual(Object.fromEntries(feedParams({kind:'issue',state:'resolved',category:'Projects',q:'x+y & z',saved:true},'123:abc')),
  {kind:'issue',category:'Projects',state:'resolved',q:'x+y & z',saved:'1',cursor:'123:abc'});
assert.equal(feedParams({kind:'constructor',category:'unknown',state:'invalid'}).toString(),'');
assert.deepEqual(readPage({items:[],next:null}),{items:[],next:null});
for(const bad of [null,{},[],{items:[],next:1},{items:'fake',next:null}])assert.throws(()=>readPage(bad),/unexpected response/);

const path='/community/',now=1000000,compose={path,time:now-100,action:'compose',kind:'project'};
assert.equal(validIntent(compose,path,now),compose);
assert.equal(validIntent({...compose,kind:'__proto__'},path,now),null);
assert.equal(validIntent({...compose,time:now-16*60*1000},path,now),null);
assert.equal(validIntent({...compose,time:now+1},path,now),null);
assert.equal(validIntent({...compose,action:'publish'},path,now),null);
assert.equal(validIntent(compose,'/other/',now),null);
const thread='/community/post/'+'a'.repeat(32)+'/';
assert.equal(validIntent({path:thread,time:now,action:'reply'},thread,now).action,'reply');
assert.equal(validIntent({path:thread,time:now,action:'saved'},thread,now).action,'saved');
assert.equal(validIntent({path,time:now,action:'reply'},path,now),null);

const response=(status,data)=>({ok:status>=200&&status<300,status,json:async()=>data});
assert.deepEqual(await requestJSON('/api/feed',{},{fetcher:async(url,opts)=>{assert.equal(opts.cache,'no-store');return response(200,{items:[],next:null})}}),{items:[],next:null});
await assert.rejects(requestJSON('/api/feed',{},{fetcher:async()=>response(401,{error:'Sign in first'})}),e=>e.status===401&&e.message==='Sign in first');
await assert.rejects(requestJSON('/api/feed',{},{fetcher:async()=>response(502,{error:'private traceback'})}),/temporarily unavailable/);
await assert.rejects(requestJSON('/api/feed',{},{fetcher:async()=>({status:503,ok:false,json:async()=>{throw SyntaxError('html')}})}),/temporarily unavailable/);
await assert.rejects(requestJSON('/api/feed',{},{fetcher:async()=>{throw TypeError('fetch failed')}}),/Could not connect/);
const hanging=(_url,{signal})=>new Promise((_,reject)=>{if(signal.aborted)reject(signal.reason);else signal.addEventListener('abort',()=>reject(signal.reason),{once:true})});
await assert.rejects(requestJSON('/api/feed',{},{timeout:10,fetcher:hanging}),/longer than expected/);
const aborter=new AbortController();
const pending=requestJSON('/api/feed',{signal:aborter.signal},{timeout:1000,fetcher:hanging});aborter.abort();
await assert.rejects(pending,e=>e.name==='AbortError');
const hungBody=(_url,{signal})=>Promise.resolve({ok:true,status:200,json:()=>new Promise((_,reject)=>signal.addEventListener('abort',()=>reject(signal.reason),{once:true}))});
await assert.rejects(requestJSON('/api/feed',{},{timeout:10,fetcher:hungBody}),/longer than expected/);
console.log('Community UI state: empty/filtered/saved states, filters, intent validation, deadlines, cancellation, response handling passed.');
