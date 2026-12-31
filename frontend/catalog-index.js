// Catalog indexes retain original order and substring semantics. No user data
// is persisted in this module; replacing a catalog discards all old indexes.
export class CatalogIndex {
    constructor(rows = []) {
        this.rows = rows;
        this.byId = new Map();
        this.positions = new Map();
        this.facets = {category: new Map(), topic: new Map(), difficulty: new Map()};
        this.text = [];
        const add = (map, key, index) => {
            if (!map.has(key)) map.set(key, []);
            map.get(key).push(index);
        };
        rows.forEach((p, index) => {
            // find() used to return the first duplicate, if malformed data slipped in.
            if (!this.byId.has(p.id)) {
                this.byId.set(p.id, p);
                this.positions.set(p.id, index);
            }
            const topics = p.topics || [];
            add(this.facets.category, p.category || 'Algorithms', index);
            add(this.facets.difficulty, String(p.difficulty).toLowerCase(), index);
            for (const t of new Set(topics)) add(this.facets.topic, t, index);
            this.text.push([p.id, p.title, ...topics, index + 1].join(' ').toLowerCase());
        });
    }

    get(id) { return this.byId.get(id); }
    position(id) { return this.positions.get(id) ?? -1; }

    match({category = '', topic = '', difficulty = '', status = '', rating = '',
        query = '', reviewOnly = false} = {}, progress = emptyProgress) {
        const {solved, attempted} = progress;
        query = query.trim().toLowerCase();
        difficulty = difficulty.toLowerCase();
        const bounds = rating ? rating.split(':').map(Number) : null;
        const lists = [];
        for (const [key, value] of Object.entries({category, topic, difficulty})) {
            if (value) lists.push(this.facets[key].get(value) || []);
        }
        // Enumerate the smallest posting list, not the entire catalog.
        // Check the other predicates directly, keeping the original ordering.
        const candidates = lists.sort((a,b) => a.length - b.length)[0];
        const result = [];
        const count = candidates ? candidates.length : this.rows.length;
        for (let i = 0; i < count; i++) {
            const index = candidates ? candidates[i] : i;
            const p = this.rows[index];
            if (category && (p.category || 'Algorithms') !== category ||
                topic && !(p.topics || []).includes(topic) ||
                difficulty && String(p.difficulty).toLowerCase() !== difficulty ||
                query && !this.text[index].includes(query)) continue;
            const state = solved.has(p.id) ? 'solved' : attempted.has(p.id) ? 'attempted' : 'unsolved';
            if (status && state !== status || reviewOnly && state === 'solved') continue;
            if (bounds && (p.rating == null || !(Number(p.rating) >= bounds[0] && Number(p.rating) <= bounds[1]))) continue;
            result.push(p);
        }
        return result;
    }
}

export function submissionProgress(history) {
    const solved = new Set(), attempted = new Set();
    let count = 0;
    for (const r of history) {
        if (!r.submit || r.status === 'queued' || r.status === 'running') continue;
        count++;
        attempted.add(r.problem);
        if (r.status === 'accepted') solved.add(r.problem);
    }
    return {solved, attempted, count};
}
const emptyProgress = submissionProgress([]);
