import http from 'k6/http';
import { check, sleep } from 'k6';
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';
const tokens = new SharedArray('staging accounts', () => JSON.parse(open(__ENV.TOKENS_FILE || './tokens.json'))); 
import { Trend, Rate } from 'k6/metrics';
const latency = new Trend('judge_completion_ms', true);
const success = new Rate('judge_success');
export const options = {scenarios:{submissions:{executor:'per-vu-iterations',vus:Number(__ENV.VUS || 1),iterations:1,maxDuration:__ENV.DURATION || '30m'}}, thresholds: {judge_success: ['rate>0.99']}};
export function setup(){if (__ENV.STAGING_ACK !== 'yes' || tokens.length < Number(__ENV.VUS || 1) || new Set(tokens).size !== tokens.length) throw new Error('Use authorized staging and unique tokens for every VU');}
export default function () {
  if (!__ENV.BASE_URL || !__ENV.PROBLEM_ID || !__ENV.CODE) throw new Error('Set BASE_URL, TOKEN, PROBLEM_ID, CODE for staging');
  const base = __ENV.BASE_URL.replace(/\/$/, '');
  const headers = {'Content-Type':'application/json', Authorization:`Bearer ${tokens[exec.vu.idInTest-1]}`};
  const start = Date.now();
  const r = http.post(`${base}/api/submit`, JSON.stringify({problem_id:__ENV.PROBLEM_ID, language:__ENV.LANGUAGE || 'python', code:__ENV.CODE}), {headers});
  if (!check(r, {'submission queued': x=>x.status===200})) {success.add(false);sleep(1);return;}
  const job = r.json();
  for (let i=0;i<Number(__ENV.POLL_LIMIT || 900);i++) {
    sleep(1);
    const p=http.get(`${base}/api/check/${encodeURIComponent(job.id)}/${encodeURIComponent(job.token)}`,{headers});
    if(p.status!==200){success.add(false);return;}
    const status=p.json('status');
    if(status==='queued'||status==='running')continue;
    latency.add(Date.now()-start);success.add(status==='accepted');return;
  }
  success.add(false);
}
