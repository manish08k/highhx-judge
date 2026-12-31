// Generated from src/core/public-handles.ts; edit the TS and run npm run generate.
export function createHandleLookup(fetchBatch, { capacity = 512, ttl = 60000, batchSize = 100, clock = Date.now } = {}) {
    if (!Number.isInteger(batchSize) || batchSize < 1 || !Number.isInteger(capacity) || capacity < 0)
        throw new RangeError('Invalid cache bounds');
    const cache = new Map(), pending = new Map();
    let running = false;
    const remember = (name, handle) => {
        cache.delete(name);
        cache.set(name, { handle, until: clock() + ttl });
        while (cache.size > capacity) {
            const key = cache.keys().next().value;
            if (key === undefined)
                break;
            cache.delete(key);
        }
    };
    async function flush() {
        try {
            while (pending.size) {
                const names = [...pending.keys()].slice(0, batchSize);
                let results = null;
                try {
                    results = await fetchBatch(names);
                }
                catch { }
                for (const n of names) {
                    const value = results && Object.hasOwn(results, n) ? results[n] : null;
                    const handle = typeof value === 'string' ? value : n;
                    if (results)
                        remember(n, handle);
                    const entry = pending.get(n);
                    pending.delete(n);
                    entry?.resolve(handle);
                }
            }
        }
        finally {
            running = false;
        }
    }
    return name => {
        const hit = cache.get(name);
        if (hit && hit.until > clock()) {
            cache.delete(name);
            cache.set(name, hit);
            return Promise.resolve(hit.handle);
        }
        cache.delete(name);
        const existing = pending.get(name);
        if (existing)
            return existing.promise;
        let resolve;
        const promise = new Promise(r => resolve = r);
        pending.set(name, { promise, resolve });
        if (!running) {
            running = true;
            queueMicrotask(flush);
        }
        return promise;
    };
}
