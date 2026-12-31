import {build} from 'vite';
await build({configFile:false,build:{outDir:'editor-dist',lib:{entry:'src/core/monaco-entry.ts',formats:['es'],cssFileName:'monaco-bundle',fileName:()=> 'monaco-bundle.js'},cssCodeSplit:false}});

await build({configFile:false,build:{outDir:'alternative-dist',lib:{entry:'src/core/alternative-entry.ts',formats:['es'],fileName:()=> 'alternative.js'}}});
