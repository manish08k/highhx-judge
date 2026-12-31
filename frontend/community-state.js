// Generated from src/core/community-state.ts; edit the TS and run npm run generate.
/** Shared browser state and request boundary, with no UI dependencies. */
export const KINDS = Object.freeze({ discussion: 'Discussion', question: 'Question', project: 'Project showcase', issue: 'GitHub issue', profile: 'Developer profile' });
export const CATEGORIES = Object.freeze(['Algorithms', 'Interview Experiences', 'Career', 'System Design', 'Projects', 'AI', 'Competitive Programming', 'General Discussions']);
export const TIMEOUT_MS = 75000;
export const SLOW_MS = 7000;
function isKind(value) { return typeof value === 'string' && Object.hasOwn(KINDS, value); }
export function normalizeFilters(input = {}) {
    const kind = isKind(input.kind) ? input.kind : '';
    return {
        kind,
        category: typeof input.category === 'string' && CATEGORIES.includes(input.category) ? input.category : '',
        q: typeof input.q === 'string' ? input.q.trim().slice(0, 150) : '',
        state: (!kind || kind === 'question' || kind === 'issue') && (input.state === 'open' || input.state === 'resolved') ? input.state : '',
        saved: input.saved === true || input.saved === '1'
    };
}
export function feedParams(input, cursor = null) {
    const f = normalizeFilters(input);
    const p = new URLSearchParams();
    for (const key of ['kind', 'category', 'state', 'q'])
        if (f[key])
            p.set(key, f[key]);
    if (f.saved)
        p.set('saved', '1');
    if (cursor)
        p.set('cursor', cursor);
    return p;
}
export function emptyFeed(input) {
    const f = normalizeFilters(input);
    if (f.saved)
        return { type: 'saved', title: 'No saved posts', description: 'Save useful discussions and projects to find them here later.' };
    if (f.category || f.state || f.q || f.kind)
        return { type: 'filtered', title: 'No matching discussions', description: 'Try a different search or clear the filters to explore the community.' };
    return { type: 'new', title: 'Start the first conversation', description: 'There are no public posts yet. Ask a question, share something you built, or get help with a GitHub issue.' };
}
function isRecord(value) {
    return typeof value === 'object' && value !== null;
}
export function readPage(data) {
    if (!isRecord(data) || !Array.isArray(data.items) || !(data.next === null || typeof data.next === 'string'))
        throw Error('The community returned an unexpected response. Please retry.');
    return data;
}
export function validIntent(value, path, now = Date.now()) {
    if (!isRecord(value) || value.path !== path || typeof value.time !== 'number' || !Number.isFinite(value.time)
        || value.time > now || now - value.time > 15 * 60 * 1000)
        return null;
    if (value.action === 'compose' && isKind(value.kind))
        return value;
    if (value.action === 'saved' && (path === '/community/' || /^\/community\/post\/[a-f0-9]{32}\/$/.test(path)))
        return value;
    if (value.action === 'reply' && /^\/community\/post\/[a-f0-9]{32}\/$/.test(path))
        return value;
    return null;
}
export class HTTPError extends Error {
    status;
    constructor(message, status) {
        super(message);
        this.status = status;
    }
}
// Caller aborts cancel superseded reads; the separate deadline also covers a
// stalled response body. Never retry mutating requests automatically.
export async function requestJSON(url, options = {}, { timeout = TIMEOUT_MS, fetcher = globalThis.fetch } = {}) {
    const controller = new AbortController();
    const signal = options.signal;
    let timedOut = false;
    const abort = () => controller.abort(signal?.reason);
    if (signal?.aborted)
        abort();
    else
        signal?.addEventListener('abort', abort, { once: true });
    const timer = setTimeout(() => { timedOut = true; controller.abort(); }, timeout);
    try {
        const response = await fetcher(url, { ...options, signal: controller.signal, cache: 'no-store' });
        let data;
        try {
            data = await response.json();
        }
        catch (e) {
            if (controller.signal.aborted)
                throw e;
            throw new HTTPError(response.status === 429 ? 'Too many requests. Please try again shortly.' : 'The community service is temporarily unavailable. Please retry.', response.status);
        }
        if (!response.ok) {
            const message = isRecord(data) && typeof data.error === 'string' && data.error.length <= 240 && response.status < 500
                ? data.error : response.status === 429 ? 'Too many requests. Please try again shortly.' : 'The community service is temporarily unavailable. Please retry.';
            throw new HTTPError(message, response.status);
        }
        return data;
    }
    catch (error) {
        if (timedOut)
            throw Error('The server is taking longer than expected. Please try again.');
        if (signal?.aborted)
            throw new DOMException('Request cancelled', 'AbortError');
        if (error instanceof TypeError)
            throw Error('Could not connect to the community. Check your connection and retry.');
        throw error;
    }
    finally {
        clearTimeout(timer);
        signal?.removeEventListener('abort', abort);
    }
}
