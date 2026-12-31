// Resolve repeated public user labels in bounded batches. Only non-sensitive
// handles are cached, never sessions, profiles, or private records.
export function createHandleLookup(fetchBatch,{capacity=512,ttl=60000,batchSize=100,clock=Date.now}={}) {
    const cache=new Map(), pending=new Map();
    let running=false;
    const remember=(name,handle)=>{
        cache.delete(name);
        cache.set(name,{handle,until:clock()+ttl});
        while(cache.size>capacity)cache.delete(cache.keys().next().value);
    };
    async function flush(){
        try{
            while(pending.size){
                const names=[...pending.keys()].slice(0,batchSize);
                let results=null;
                try{results=await fetchBatch(names)}catch{}
                for(const n of names){
                    const handle=results&&Object.hasOwn(results,n)&&typeof results[n]==='string'?results[n]:n;
                    if(results)remember(n,handle);
                    const entry=pending.get(n);pending.delete(n);entry.resolve(handle);
                }
            }
        }finally{running=false}
    }
    return name=>{
        const hit=cache.get(name);
        if(hit&&hit.until>clock()){
            cache.delete(name);cache.set(name,hit);
            return Promise.resolve(hit.handle);
        }
        cache.delete(name);
        if(pending.has(name))return pending.get(name).promise;
        let resolve;
        const promise=new Promise(r=>resolve=r);
        pending.set(name,{promise,resolve});
        if(!running){running=true;queueMicrotask(flush)}
        return promise;
    };
}
