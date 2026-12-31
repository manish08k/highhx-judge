import { execFileSync } from 'node:child_process';
import { mkdir, readdir, copyFile, cp, rm } from 'node:fs/promises';

// Fail closed if authored TypeScript and checked-in deployment artifacts differ.
execFileSync(process.execPath, ['node_modules/typescript/bin/tsc', '-p', 'tsconfig.json'], {stdio:'inherit'});
execFileSync(process.execPath, ['scripts/render-pages.mjs', '--check'], {stdio:'inherit'});

await import('./editor-build.mjs');

await rm('public-build', { recursive: true, force: true });
await mkdir('public-build');

for (const file of await readdir('.')) {
    if (/\.(html|css|js|svg|webmanifest|txt)$/.test(file) && file !== 'monaco-entry.js') {
        await copyFile(file, 'public-build/' + file);
    }
}

await cp('editor-dist', 'public-build/editor-dist', {
    recursive: true
});

console.log('Production build completed with Monaco Editor');

await cp('alternative-dist','public-build/alternative-dist',{recursive:true});

const key = process.env.HIGHH_INDEXNOW_KEY;
if (key && /^[A-Za-z0-9-]{8,128}$/.test(key)) {
    const {writeFile} = await import('node:fs/promises');
    await writeFile(`public-build/${key}.txt`, key);
}

// Bundle the SDK: browsers cannot resolve bare npm imports.
try {
    const {build} = await import('vite');
    await build({configFile:false,build:{outDir:'public-build/analytics-dist',lib:{entry:'analytics.js',formats:['es'],fileName:()=> 'analytics.js'}}});
} catch (error) { console.warn('Optional analytics build failed', error); }
