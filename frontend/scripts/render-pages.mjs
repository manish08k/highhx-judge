import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { readdir, readFile, writeFile, copyFile, mkdir, rm } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'vite';
import { pages } from './page-manifest.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const buildDir = resolve(root, '.tsx-build');
const output = resolve(root, 'public-build');
const expected = pages.map(name=>name+'.tsx').sort();
const actual = (await readdir(resolve(root,'src/pages'))).filter(name=>name.endsWith('.tsx')).sort();
if (JSON.stringify(actual)!==JSON.stringify(expected)) throw new Error('Page manifest and TSX sources disagree');

await rm(output,{recursive:true,force:true});
await mkdir(resolve(output,'_pages'),{recursive:true});
async function publish(file, contents) { await writeFile(resolve(output,file),contents); }
for (const name of pages) {
    const { default: Page } = await import(pathToFileURL(resolve(buildDir,'pages',name+'.js')).href);
    const html = '<!doctype html>\n'+renderToStaticMarkup(createElement(Page))+'\n';
    await publish('_pages/'+name+'.html',html);
    if (name==='index'||name==='404') await publish(name+'.html',html);
}
const bundled = new Set(['monaco-entry','alternative-entry','analytics']);
const controllers = (await readdir(resolve(root,'src/core'))).filter(n=>n.endsWith('.ts')&&!n.endsWith('.d.ts')).map(n=>n.slice(0,-3));
for (const name of controllers) {
    if (bundled.has(name)) continue;
    let js = await readFile(resolve(buildDir,'core',name+'.js'),'utf8');
    // Theme runs synchronously as a classic script, before the page paints.
    if (name==='theme') js=js.replace(/\nexport \{\};\s*$/, '\n');
    await publish(name+'.js',js);
}
for (const file of await readdir(root)) {
    if (/\.(css|svg|png|webmanifest|txt)$/.test(file)) await copyFile(resolve(root,file),resolve(output,file));
}
await build({
    configFile:false, root, logLevel:'warn', mode:'production',
    define:{'process.env.NODE_ENV':JSON.stringify('production')},
    build:{
        outDir:resolve(buildDir,'client-dist'), emptyOutDir:true, sourcemap:false,
        target:'es2022', minify:'esbuild',
        rollupOptions:{input:resolve(root,'src/client/arena.tsx'),output:{format:'es',entryFileNames:'arena-react.js',inlineDynamicImports:true}}
    }
});
const notices = await Promise.all(['react','react-dom','scheduler'].map(async name =>
    name+'\n'+await readFile(resolve(root,'node_modules',name,'LICENSE'),'utf8')));
await publish('REACT-NOTICES.txt',notices.join('\n\n'));
await copyFile(resolve(buildDir,'client-dist','arena-react.js'),resolve(output,'arena-react.js'));
console.log('Generated '+pages.length+' React/TSX pages and '+controllers.length+' TypeScript controller sources (including bundled editor/analytics entries).');
