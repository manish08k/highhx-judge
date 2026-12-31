import { useEffect, useRef, useState } from 'react';
import { requestJSON } from '../core/community-state.js';

interface Contest { id: string; title: string }

function contestsFrom(value: unknown): Contest[] {
  if (!Array.isArray(value)) throw new Error('Invalid contest response');
  return value.flatMap((item: unknown) => {
    if (typeof item !== 'object' || item === null || !('id' in item) || !('title' in item)
        || typeof item.id !== 'string' || typeof item.title !== 'string') return [];
    return [{ id: item.id, title: item.title }];
  });
}
function message(error: unknown): string {
  return error instanceof Error ? error.message : 'Request failed. Please retry.';
}

/** React owns this panel exclusively; existing legacy scripts are not loaded here. */
export function ArenaPanel() {
  const [contests, setContests] = useState<Contest[]>([]);
  const [contest, setContest] = useState('');
  const [key, setKey] = useState('');
  const [result, setResult] = useState('');
  const [pending, setPending] = useState(false);
  const [loadVersion, setLoadVersion] = useState(0);
  const operation = useRef<AbortController | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    void requestJSON('/api/platform/contests', { signal: controller.signal })
      .then(value => {
        if (controller.signal.aborted) return;
        const rows = contestsFrom(value);
        setContests(rows);
        setContest(rows[0]?.id ?? '');
        if (!rows.length) setResult('No contests available.');
      })
      .catch((error: unknown) => { if (!controller.signal.aborted) setResult(message(error)); });
    return () => controller.abort();
  }, [loadVersion]);
  useEffect(() => () => operation.current?.abort(), []);
  async function load(action: 'standings' | 'integrity') {
    if (!contest || pending) return;
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    setPending(true);
    setResult('Loading…');
    try {
      const response = await requestJSON('/api/arena/' + action + '/' + encodeURIComponent(contest), {
        signal: controller.signal,
        headers: action === 'integrity' ? { 'x-admin-key': key } : {}
      });
      if (!controller.signal.aborted) setResult(JSON.stringify(response, null, 2));
    } catch (error) {
      if (!controller.signal.aborted) setResult(message(error));
    } finally {
      if (!controller.signal.aborted) setPending(false);
    }
  }
  return (
    <>
      <select id="contest" aria-label="Contest" value={contest} disabled={pending}
        onChange={event => setContest(event.currentTarget.value)}>
        {contests.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}
      </select>
      <button id="standings" disabled={pending || !contest} onClick={() => void load('standings')}>Load standings</button>
      {!contest && result && <button type="button" onClick={() => { setResult(''); setLoadVersion(x => x + 1); }}>Retry contests</button>}
      <p>
        <input id="key" type="password" placeholder="Admin key" value={key} autoComplete="off"
          onChange={event => setKey(event.currentTarget.value)} />
        <button id="integrity" disabled={pending || !contest} onClick={() => void load('integrity')}>Review similarity</button>
      </p>
      <pre id="result" aria-live="polite" style={{ whiteSpace: 'pre-wrap' }}>{result}</pre>
    </>
  );
}
