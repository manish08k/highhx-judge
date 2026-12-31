// Resolve repeated public user labels in bounded batches. Only non-sensitive
// handles are cached, never sessions, profiles, or private records.
type Handles = Record<string, unknown>;
interface LookupOptions { capacity?: number; ttl?: number; batchSize?: number; clock?: () => number }
export function createHandleLookup(fetchBatch: (names: string[]) => Promise<Handles | null>, {capacity=512,ttl=60000,batchSize=100,clock=Date.now}: LookupOptions = {}): (name: string) => Promise<string> {
    if (!Number.isInteger(batchSize) || batchSize < 1 || !Number.isInteger(capacity) || capacity < 0) throw new RangeError('Invalid cache bounds');
    const cache=new Map<string,{handle:string;until:number}>(), pending=new Map<string,{promise:Promise<string>;resolve:(value:string)=>void}>();
    let running=false;
    const remember=(name:string,handle:string)=>{
        cache.delete(name);
        cache.set(name,{handle,until:clock()+ttl});
        while(cache.size>capacity){const key=cache.keys().next().value;if(key===undefined)break;cache.delete(key)}
    };
    async function flush(){
        try{
            while(pending.size){
                const names=[...pending.keys()].slice(0,batchSize);
                let results: Handles | null=null;
                try{results=await fetchBatch(names)}catch{}
                for(const n of names){
                    const value=results&&Object.hasOwn(results,n)?results[n]:null;
                    const handle=typeof value==='string'?value:n;
                    if(results)remember(n,handle);
                    const entry=pending.get(n);pending.delete(n);entry?.resolve(handle);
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
        const existing=pending.get(name);if(existing)return existing.promise;
        let resolve!: (value:string)=>void;
        const promise=new Promise<string>(r=>resolve=r);
        pending.set(name,{promise,resolve});
        if(!running){running=true;queueMicrotask(flush)}
        return promise;
    };
}
