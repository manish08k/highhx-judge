import {build} from 'vite';
await build({configFile:false,build:{outDir:'editor-dist',lib:{entry:'monaco-entry.js',formats:['es'],cssFileName:'monaco-bundle',fileName:()=> 'monaco-bundle.js'},cssCodeSplit:false}});
