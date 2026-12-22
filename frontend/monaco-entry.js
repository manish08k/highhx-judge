import * as monaco from 'monaco-editor';
import EditorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker&inline';
import TsWorker from 'monaco-editor/esm/vs/language/typescript/ts.worker?worker&inline';
self.MonacoEnvironment={getWorker(_,label){return label==='typescript'||label==='javascript'?new TsWorker():new EditorWorker()}};
export const {editor,KeyMod,KeyCode}=monaco;
