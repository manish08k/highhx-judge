import {createHandleLookup} from '../frontend/public-build/public-handles.js';
import assert from 'node:assert/strict';
let now=0,calls=[];
const lookup=createHandleLookup(async names=>{
 calls.push(names);
 return Object.fromEntries(names.map(n=>[n,'handle-'+n]));
},{capacity:3,ttl:100,batchSize:2,clock:()=>now});
assert.deepEqual(await Promise.all(['a','b','a','c','d'].map(lookup)),['handle-a','handle-b','handle-a','handle-c','handle-d']);
assert.deepEqual(calls,[['a','b'],['c','d']]);
await lookup('d');assert.equal(calls.length,2);
await lookup('a');assert.equal(calls.length,3); // LRU eviction
now=101;await lookup('a');assert.equal(calls.length,4); // TTL expiry
let failed=0;const retry=createHandleLookup(async()=>{failed++;throw Error('network')});
assert.equal(await retry('a'),'a');assert.equal(await retry('a'),'a');assert.equal(failed,2);
console.log('Public handle batching, deduplication, LRU, TTL and retry passed.');
