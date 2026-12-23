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

<<<<<<< ours
const key = process.env.HIGHH_INDEXNOW_KEY;
if (key && /^[A-Za-z0-9-]{8,128}$/.test(key)) {
    const {writeFile} = await import('node:fs/promises');
    await writeFile(`public-build/${key}.txt`, key);
=======
const key = process.env.HIGHH_INDEXNOW_KEY || '';
if (/^[A-Za-z0-9-]{8,128}$/.test(key)) {
    const { writeFile } = await import('node:fs/promises');
    await writeFile('public-build/'+key+'.txt',key);
>>>>>>> theirs
}
