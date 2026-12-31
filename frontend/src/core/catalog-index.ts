// Catalog indexes retain original order and substring semantics. No user data
// is persisted in this module; replacing a catalog discards all old indexes.
export interface ProblemSummary {
    id: string;
    title: string;
    difficulty: string;
    category?: string;
    topics?: string[];
    rating?: number | string | null;
}
export interface CatalogFilters {
    category?: string; topic?: string; difficulty?: string; status?: string;
    rating?: string; query?: string; reviewOnly?: boolean;
}
export interface SubmissionSummary { submit?: boolean; status: string; problem: string }
export interface SubmissionProgress { solved: Set<string>; attempted: Set<string>; count: number }

export class CatalogIndex<T extends ProblemSummary = ProblemSummary> {
    readonly rows: T[];
    readonly byId: Map<string, T>;
    readonly positions: Map<string, number>;
    readonly facets: Record<"category" | "topic" | "difficulty", Map<string, number[]>>;
    readonly text: string[];
    constructor(rows: T[] = []) {
        this.rows = rows;
        this.byId = new Map();
        this.positions = new Map();
        this.facets = {category: new Map(), topic: new Map(), difficulty: new Map()};
        this.text = [];
        const add = (map: Map<string, number[]>, key: string, index: number) => {
            const existing = map.get(key);
            if (existing) existing.push(index);
            else map.set(key, [index]);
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

    get(id: string) { return this.byId.get(id); }
    position(id: string) { return this.positions.get(id) ?? -1; }

    match({category = '', topic = '', difficulty = '', status = '', rating = '',
        query = '', reviewOnly = false}: CatalogFilters = {}, progress: SubmissionProgress = emptyProgress): T[] {
        const {solved, attempted} = progress;
        query = query.trim().toLowerCase();
        difficulty = difficulty.toLowerCase();
        const bounds = rating ? rating.split(':').map(Number) : null;
        const lists: number[][] = [];
        for (const [key, value] of [["category", category], ["topic", topic], ["difficulty", difficulty]] as const) {
            if (value) lists.push(this.facets[key].get(value) || []);
        }
        // Enumerate the smallest posting list, not the entire catalog.
        // Check the other predicates directly, keeping the original ordering.
        const candidates = lists.sort((a,b) => a.length - b.length)[0];
        const result: T[] = [];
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

export function submissionProgress(history: readonly SubmissionSummary[]): SubmissionProgress {
    const solved = new Set<string>(), attempted = new Set<string>();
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
