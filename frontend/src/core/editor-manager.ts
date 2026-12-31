interface EditorAdapter {
 getValue(): string; setValue(value:string):void; language(value:string):void;
 theme(value:string):void; keys?(value:string):void; layout():void;
 dispose():void; getAction?(key:string):any;
}
export class EditorManager {
 declare host:HTMLElement; declare value:string; declare lang:string; declare mode:string;
 declare listeners:Array<()=>void>; declare commands:Map<number,()=>void>;
 declare generation:number; declare active:EditorAdapter|null; declare name:string;
 declare keymode:string; declare stage:HTMLElement; declare muting:boolean;
 constructor(host:HTMLElement){this.host=host;this.value='';this.lang='python';this.mode='vs-dark';this.listeners=[];this.commands=new Map();this.generation=0;this.active=null;this.name='native';this.switchTo('native');host.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();this.commands.get(5|(e.shiftKey?2:0))?.()}},true)}
 getValue(){return this.active?.getValue()??this.value} setValue(v){this.value=v;this.active?.setValue(v)} getModel(){return this} layout(){this.active?.layout()} onDidChangeModelContent(f){this.listeners.push(f)} addCommand(k,f){this.commands.set(k,f)} getAction(k){return this.active?.getAction?.(k)}
 language(l){this.lang=l;this.active?.language(l)} theme(t){this.mode=t;this.active?.theme(t)} keys(k){this.keymode=k;this.active?.keys?.(k)}
 async start(workspace){const mobile=matchMedia('(pointer:coarse), (max-width: 700px)').matches;const primary=mobile||['practice','contest','battle'].includes(workspace)?'codemirror':'monaco';const order=[primary,primary==='monaco'?'codemirror':'monaco','ace','codejar','native'];for(const name of order){if(await this.switchTo(name))return true}return false}
 async switchTo(name){const generation=++this.generation;const stage=document.createElement('div');stage.className='editor-stage';stage.style.visibility='hidden';this.host.append(stage);let adapter:EditorAdapter;const change=()=>{if(this.active===adapter&&!this.muting){this.value=adapter.getValue();this.listeners.forEach(f=>f())}};
 try{if(name==='native'){const t=document.createElement('textarea');t.className='source-editor';t.spellcheck=false;t.setAttribute('aria-label','Source code');stage.append(t);t.addEventListener('input',change);adapter={getValue:()=>t.value,setValue:v=>t.value=v,language(){},theme(){},layout(){},dispose(){}}}else if(name==='monaco'){const m=await import('./editor-dist/monaco-bundle.js');if(!document.querySelector('#monaco-css')){const css=document.createElement('link');css.id='monaco-css';css.rel='stylesheet';css.href='/editor-dist/monaco-bundle.css';document.head.append(css)}const e=m.editor.create(stage,{language:this.lang,theme:this.mode,automaticLayout:true,minimap:{enabled:false}});e.onDidChangeModelContent(change);adapter={getValue:()=>e.getValue(),setValue:v=>e.setValue(v),language:l=>m.editor.setModelLanguage(e.getModel(),l),theme:t=>m.editor.setTheme(t),layout:()=>e.layout(),getAction:k=>e.getAction(k),dispose:()=>e.dispose()}}else{const m=await import('./alternative-dist/alternative.js');adapter=await m.createAlternative(name,stage,change)}
 if(generation!==this.generation){adapter.dispose();stage.remove();return false}const value=this.getValue();adapter.language(this.lang);adapter.theme(this.mode);adapter.keys?.(this.keymode);adapter.setValue(value);this.active?.dispose();this.stage?.remove();this.active=adapter;this.stage=stage;this.name=name;stage.style.visibility='';this.layout();return true;
 }catch(e){adapter?.dispose();stage.remove();if(generation===this.generation){console.warn('Editor unavailable',name,e);}return false}}
}
