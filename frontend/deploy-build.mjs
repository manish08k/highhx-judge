import { execFileSync } from 'node:child_process';
import { cp, writeFile } from 'node:fs/promises';
const tsc = args => execFileSync(process.execPath,['node_modules/typescript/bin/tsc',...args],{stdio:'inherit'});
tsc(['-p','tsconfig.json']);
tsc(['-p','tsconfig.controllers.json','--noEmit','false']);
execFileSync(process.execPath,['scripts/render-pages.mjs'],{stdio:'inherit'});
await import('./editor-build.mjs');
await cp('editor-dist','public-build/editor-dist',{recursive:true});
await cp('alternative-dist','public-build/alternative-dist',{recursive:true});
const key=process.env.HIGHH_INDEXNOW_KEY;
if(key&&/^[A-Za-z0-9-]{8,128}$/.test(key)) await writeFile('public-build/'+key+'.txt',key);
try {
    const {build}=await import('vite');
    await build({configFile:false,build:{outDir:'public-build/analytics-dist',lib:{entry:'src/core/analytics.ts',formats:['es'],fileName:()=> 'analytics.js'}}});
} catch (error) { console.warn('Optional analytics build failed',error); }
await import('./scripts/check-build.mjs');
console.log('Production build completed.');
