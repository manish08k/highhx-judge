import {mkdir, readdir, copyFile, cp, rm} from 'node:fs/promises';
await rm('public-build',{recursive:true,force:true});
await mkdir('public-build');
for(const file of await readdir('.')) if(/\.(html|css|js)$/.test(file)&&file!=='monaco-entry.js') await copyFile(file,'public-build/'+file);
try { await cp('editor-dist','public-build/editor-dist',{recursive:true}); } catch(e) { if(e.code!=='ENOENT') throw e; }
