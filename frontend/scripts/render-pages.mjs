import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { readdir, readFile, writeFile } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'vite';
import { pages, typedModules } from './page-manifest.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const check = process.argv.includes('--check');
const buildDir = resolve(root, '.tsx-build');
const differences = [];
async function publish(file, contents) {
    const path = resolve(root,file);
    if (check) {
        const existing = await readFile(path, 'utf8').catch(error => {
            if (error.code !== 'ENOENT') throw error;
            return null;
        });
        if (existing !== contents) differences.push(file);
    } else await writeFile(path, contents);
}
const expected = pages.map(name=>name+'.tsx').sort();
const actual = (await readdir(resolve(root,'src/pages'))).filter(name=>name.endsWith('.tsx')).sort();
if (JSON.stringify(actual)!==JSON.stringify(expected)) throw new Error('Page manifest and TSX sources disagree');
for (const name of pages) {
    const { default: Page } = await import(pathToFileURL(resolve(buildDir,'pages',name+'.js')).href);
    const document = renderToStaticMarkup(createElement(Page));
    const html = '<!doctype html>\n<!-- Generated from src/pages/'+name+'.tsx; edit the TSX and run npm run generate. -->\n'+document+'\n';
    await publish(name+'.html',html);
}
for (const name of typedModules) {
    const js = await readFile(resolve(buildDir,'core',name+'.js'),'utf8');
    await publish(name+'.js','// Generated from src/core/'+name+'.ts; edit the TS and run npm run generate.\n'+js);
}
// Only the migrated interactive Arena loads React in the browser. All other
// static page shells remain compatible with their existing DOM-owning scripts.
await build({
    configFile:false,
    root,
    logLevel:'warn',
    mode:'production',
    define:{'process.env.NODE_ENV':JSON.stringify('production')},
    build:{
        outDir:resolve(buildDir,'client-dist'),
        emptyOutDir:true,
        sourcemap:false,
        target:'es2022',
        minify:'esbuild',
        rollupOptions:{input:resolve(root,'src/client/arena.tsx'),output:{format:'es',entryFileNames:'arena-react.js',inlineDynamicImports:true}}
    }
});
const bundle = await readFile(resolve(buildDir,'client-dist','arena-react.js'),'utf8');
const notices = await Promise.all(['react','react-dom','scheduler'].map(async name =>
    name + '\n' + await readFile(resolve(root,'node_modules',name,'LICENSE'),'utf8')));
await publish('REACT-NOTICES.txt', notices.join('\n\n'));
await publish('arena-react.js','// Generated React client; edit src/client/arena.tsx and run npm run generate.\n'+bundle);
if (differences.length) {
    throw new Error('Generated files are stale: '+differences.join(', ')+'. Run npm run generate and commit the outputs.');
}
console.log((check?'Verified':'Generated')+' '+pages.length+' HTML documents, '+typedModules.length+' typed JS modules and the React Arena client.');
