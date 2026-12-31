import assert from 'node:assert/strict';
import { readdir,readFile,access } from 'node:fs/promises';
import { routes } from './page-manifest.mjs';
const root=new URL('../',import.meta.url);
const out=new URL('public-build/',root);
const config=JSON.parse(await readFile(new URL('vercel.json',root),'utf8'));
assert(!(await readdir(root)).some(f=>/\.(html|js)$/.test(f)),'Do not place generated HTML/JS in frontend source root');
for(const [name,route] of Object.entries(routes)){
    const html=await readFile(new URL('_pages/'+name+'.html',out),'utf8');
    assert(html.startsWith('<!doctype html>'));
    assert(!/\b(?:href|content)="(?:https:\/\/(?:www\.)?highh\.space)?\/[a-z0-9-]+\.html(?:[?"#]|$)/i.test(html),name+' contains a legacy page URL');
    assert(config.redirects.some(r=>r.source==='/'+name+'.html'&&r.destination===route&&r.permanent));
    if(name!=='404'&&name!=='index') assert(config.rewrites.some(r=>r.source===route&&r.destination==='/_pages/'+name+'.html'));
    for(const [,asset] of html.matchAll(/\b(?:src|href)="(\/[^"]+\.(?:js|css|svg|png|webmanifest))"/g)) await access(new URL(asset.slice(1),out));
}
console.log('Build contract: all '+Object.keys(routes).length+' pages, canonical routes, redirects and local assets verified.');
