import http from 'k6/http';
import { check } from 'k6';
export const options = { vus: Number(__ENV.VUS || 10), duration: __ENV.DURATION || '30s', thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<1000'] } };
export default function () { check(http.get(`${__ENV.BASE_URL}/health`), {'healthy': r => r.status === 200}); }
