/** Shared browser state and request boundary, with no UI dependencies. */
export const KINDS = Object.freeze({discussion:'Discussion', question:'Question', project:'Project showcase', issue:'GitHub issue', profile:'Developer profile'});
export const CATEGORIES = Object.freeze(['Algorithms','Interview Experiences','Career','System Design','Projects','AI','Competitive Programming','General Discussions']);
export const TIMEOUT_MS = 75000;
export const SLOW_MS = 7000;

export type PostKind = keyof typeof KINDS;
export interface FilterInput { kind?: unknown; category?: unknown; q?: unknown; state?: unknown; saved?: unknown }
export interface Filters { kind: PostKind | ''; category: string; q: string; state: 'open' | 'resolved' | ''; saved: boolean }
function isKind(value: unknown): value is PostKind { return typeof value==='string' && Object.hasOwn(KINDS,value); }
export function normalizeFilters(input: FilterInput = {}): Filters {
  const kind = isKind(input.kind) ? input.kind : '';
  return {
    kind,
    category: typeof input.category==='string' && CATEGORIES.includes(input.category) ? input.category : '',
    q: typeof input.q === 'string' ? input.q.trim().slice(0,150) : '',
    state: (!kind || kind === 'question' || kind === 'issue') && (input.state==='open'||input.state==='resolved') ? input.state : '',
    saved: input.saved === true || input.saved === '1'
  };
}
export function feedParams(input: FilterInput, cursor: string | null = null) {
  const f = normalizeFilters(input);
  const p = new URLSearchParams();
  for (const key of ['kind','category','state','q'] as const) if(f[key]) p.set(key,f[key]);
  if (f.saved) p.set('saved','1');
  if (cursor) p.set('cursor',cursor);
  return p;
}
export interface EmptyFeed { type: 'saved' | 'filtered' | 'new'; title: string; description: string }
export function emptyFeed(input: FilterInput): EmptyFeed {
  const f = normalizeFilters(input);
  if (f.saved) return {type:'saved',title:'No saved posts',description:'Save useful discussions and projects to find them here later.'};
  if (f.category || f.state || f.q || f.kind)
    return {type:'filtered',title:'No matching discussions',description:'Try a different search or clear the filters to explore the community.'};
  return {type:'new',title:'Start the first conversation',description:'There are no public posts yet. Ask a question, share something you built, or get help with a GitHub issue.'};
}
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value==='object' && value!==null;
}
export interface Page<T = unknown> { items: T[]; next: string | null }
export function readPage(data: unknown): Page {
  if (!isRecord(data) || !Array.isArray(data.items) || !(data.next === null || typeof data.next === 'string'))
    throw Error('The community returned an unexpected response. Please retry.');
  return data as unknown as Page;
}
type Intent = { path: string; time: number } & ({action:'compose';kind:PostKind} | {action:'saved'|'reply'});
export function validIntent(value: unknown, path: string, now=Date.now()): Intent | null {
  if (!isRecord(value) || value.path !== path || typeof value.time!=='number' || !Number.isFinite(value.time)
      || value.time > now || now-value.time>15*60*1000) return null;
  if (value.action==='compose' && isKind(value.kind)) return value as Intent;
  if (value.action==='saved' && (path==='/community/' || /^\/community\/post\/[a-f0-9]{32}\/$/.test(path))) return value as Intent;
  if (value.action==='reply' && /^\/community\/post\/[a-f0-9]{32}\/$/.test(path)) return value as Intent;
  return null;
}
export class HTTPError extends Error {
  constructor(message:string, public readonly status:number) { super(message); }
}
interface RequestOptions { timeout?:number; fetcher?:typeof fetch }
// Caller aborts cancel superseded reads; the separate deadline also covers a
// stalled response body. Never retry mutating requests automatically.
export async function requestJSON(url: string, options: RequestInit = {}, {timeout=TIMEOUT_MS, fetcher=globalThis.fetch}: RequestOptions = {}): Promise<unknown> {
  const controller=new AbortController();
  const signal=options.signal;
  let timedOut=false;
  const abort=()=>controller.abort(signal?.reason);
  if(signal?.aborted) abort(); else signal?.addEventListener('abort',abort,{once:true});
  const timer=setTimeout(()=>{timedOut=true;controller.abort()},timeout);
  try {
    const response=await fetcher(url,{...options,signal:controller.signal,cache:'no-store'});
    let data: unknown;
    try{data=await response.json()}catch(e){
      if(controller.signal.aborted) throw e;
      throw new HTTPError(response.status===429?'Too many requests. Please try again shortly.':'The community service is temporarily unavailable. Please retry.',response.status);
    }
    if(!response.ok){
      const message=isRecord(data) && typeof data.error==='string' && data.error.length<=240 && response.status<500
        ? data.error : response.status===429?'Too many requests. Please try again shortly.':'The community service is temporarily unavailable. Please retry.';
      throw new HTTPError(message,response.status);
    }
    return data;
  }catch(error){
    if(timedOut) throw Error('The server is taking longer than expected. Please try again.');
    if(signal?.aborted) throw new DOMException('Request cancelled','AbortError');
    if(error instanceof TypeError) throw Error('Could not connect to the community. Check your connection and retry.');
    throw error;
  }finally{
    clearTimeout(timer);signal?.removeEventListener('abort',abort);
  }
}
