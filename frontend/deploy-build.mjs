import { mkdir, readdir, copyFile, cp, rm } from 'node:fs/promises';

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
