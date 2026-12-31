import { readFileSync } from 'node:fs';
export const routes = Object.freeze(JSON.parse(readFileSync(new URL('../routes.json', import.meta.url),'utf8')));
export const pages = Object.freeze(Object.keys(routes));
