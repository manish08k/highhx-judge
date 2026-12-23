import http from 'k6/http';
import { check, sleep } from 'k6';
import { Trend, Rate } from 'k6/metrics';
const latency = new Trend('judge_completion_ms', true);
const success = new Rate('judge_success');
export const options = {vus: Number(__ENV.VUS || 1), duration: __ENV.DURATION || '30s', thresholds: {judge_success: ['rate>0.99']}};
export default function () {
  if (!__ENV.BASE_URL || !__ENV.TOKEN || !__ENV.PROBLEM_ID || !__ENV.CODE) throw new Error('Set BASE_URL, TOKEN, PROBLEM_ID, CODE for staging');
  const base = __ENV.BASE_URL.replace(/\/$/, '');
  const headers = {'Content-Type':'application/json', Authorization:`Bearer ${__ENV.TOKEN}`};
  const start = Date.now();
  const r = http.post(`${base}/api/submit`, JSON.stringify({problem_id:__ENV.PROBLEM_ID, language:__ENV.LANGUAGE || 'python', code:__ENV.CODE}), {headers});
  if (!check(r, {'submission queued': x=>x.status===200})) {success.add(false);sleep(1);return;}
  const job = r.json();
  for (let i=0;i<120;i++) {
    sleep(1);
    const p=http.get(`${base}/api/check/${encodeURIComponent(job.id)}/${encodeURIComponent(job.token)}`,{headers});
    if(p.status!==200){success.add(false);return;}
    const status=p.json('status');
    if(status==='queued'||status==='running')continue;
    latency.add(Date.now()-start);success.add(status==='accepted');return;
  }
  success.add(false);
}
