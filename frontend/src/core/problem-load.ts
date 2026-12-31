/** Public problem reads: no credentials, no persistent data or embargo cache. */
type Summary = { id: string };
export type ProblemDetail = Summary & { title: string; [key: string]: unknown };

export async function fetchProblemDetail(p: Summary, signal?: AbortSignal, fetcher: typeof fetch = globalThis.fetch): Promise<ProblemDetail> {
  let response: Response;
  try {
    response = await fetcher('/api/problem-detail/' + encodeURIComponent(p.id), { signal, cache: 'no-store', credentials: 'omit' });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw Error('Unable to reach the problem service. Check your connection and retry.');
  }
  if (!response.ok) {
    throw Error(response.status === 404 ? 'Problem not found' : response.status === 429
      ? 'Too many requests. Please try again.'
      : 'Problem service unavailable (' + response.status + '). Please try again.');
  }
  let detail: unknown;
  try { detail = await response.json(); }
  catch (error) {
    if (signal?.aborted) throw error;
    throw Error('The problem service returned an invalid response. Please retry.');
  }
  if (!detail || typeof detail !== 'object' || !('id' in detail) || detail.id !== p.id
      || !('title' in detail) || typeof detail.title !== 'string') {
    throw Error('The problem service returned invalid data. Please retry.');
  }
  return detail as ProblemDetail;
}

export function problemDeadline(timeout = 65000) {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; controller.abort(); }, timeout);
  return { controller, get timedOut() { return timedOut; },
    finish() { clearTimeout(timer); },
    cancel() { clearTimeout(timer); controller.abort(); } };
}
