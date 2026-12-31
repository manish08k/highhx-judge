import {EditorManager} from './editor-manager.js';
const $=(id:string):any=>document.getElementById(id), editor=new EditorManager($('source'));editor.start('engineering');
let catalog=[],progress={},files={},current='',busy=false,loading=false,ready=false;
const session=()=>{try{return JSON.parse(localStorage.getItem('v5-session')||'null')}catch{return null}};
const controls=['project','save','test','run','add','remove','preview'];
const status=document.createElement('div');status.id='project-load-status';status.setAttribute('role','status');$('project').after(status);
function showStatus(message:string,retry?:boolean){status.replaceChildren();const p=document.createElement('p');p.textContent=message;status.append(p);if(retry){const b=document.createElement('button');b.type='button';b.textContent='Retry loading projects';b.onclick=initialize;status.append(b)}status.hidden=!message}
function toggleControls(){for(const id of controls)$(id).disabled=busy||!ready}

const key=()=> $('project').value;
async function api(path,body:any=undefined){
 const controller=new AbortController(),timer=body?null:setTimeout(()=>controller.abort(),65000);
 try{
  const token=session()?.token;
  const r=await fetch('/api/projects/'+path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},signal:controller.signal,...(body?{body:JSON.stringify(body)}:{})});
  if(!r.ok){let data;try{data=await r.json()}catch{}const error:any=Error(r.status===401?'Please sign in to save, test or run your project.':data?.error||'Project service unavailable ('+r.status+').');error.status=r.status;throw error}
  return await r.json();
 }catch(e){if(e.name==='AbortError')throw Error('The project service did not respond in time. Please retry.');if(e instanceof SyntaxError)throw Error('The project service returned an invalid response. Please retry.');throw e}
 finally{clearTimeout(timer)}
}
function snapshot(){if(current&&!loading)files[current]=editor.getValue();}
function persist(){snapshot();if(key())localStorage.setItem('engineering:'+key(),JSON.stringify(files));}
editor.onDidChangeModelContent(()=>{if(ready&&!loading){persist();milestones({});}});
function open(n){loading=true;current=n;$('filename').textContent=n;editor.language(({py:'python',js:'javascript',html:'html',css:'css',md:'markdown'})[n.split('.').pop()]||'plaintext');editor.setValue(files[n]);loading=false;renderFiles();}
function renderFiles(){$('files').replaceChildren(...Object.keys(files).map(n=>{const b=document.createElement('button');b.textContent=(n===current?'● ':'')+n;b.onclick=()=>{persist();open(n);};return b;}));}
function milestones(result){const p=catalog.find(p=>p.id===key());if(!p)return;$('milestones').replaceChildren(...p.milestones.map((m,i)=>{const d=document.createElement('p');d.textContent=(result.tests?.[i]?.passed?'✓ ': '○ ')+m;return d;}));}
function load(){const p=catalog.find(p=>p.id===key());if(!p)return;$('description').textContent=p.description;const local=localStorage.getItem('engineering:'+key());files=local?JSON.parse(local):structuredClone(progress[key()]?.files||p.starter);open(Object.keys(files)[0]);milestones(JSON.stringify(files)===JSON.stringify(progress[key()]?.files)?progress[key()].result:{});$('output').textContent='';$('frame').srcdoc='';}
$('project').onchange=load;
$('add').onclick=()=>{const n=prompt('Filename');if(!n||! /^[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}$/.test(n)||n in files)return;persist();files[n]='';open(n);persist();};
$('remove').onclick=()=>{if(Object.keys(files).length<2||!confirm('Delete '+current+'?'))return;delete files[current];open(Object.keys(files)[0]);persist();milestones({});};
async function task(fn){if(busy||!ready)return;busy=true;toggleControls();try{await fn();}catch(e){$('output').textContent=e.message;}finally{busy=false;toggleControls();}}
for(const action of ['save','test','run'])$(action).onclick=()=>task(async()=>{if(!session()?.token){$('output').textContent='Sign in to save, test or run your project.';return}persist();const sent=structuredClone(files);$('output').textContent='Working…';const r=await api(action,{project:key(),files:sent,file:current,stdin:$('stdin').value});$('output').textContent=JSON.stringify(r,null,2);if(action==='test'&&JSON.stringify(sent)===JSON.stringify(files))milestones(r);});
$('preview').onclick=()=>{persist();const policy="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'";const css=(files['style.css']||'').replace(/<\/style/gi,'<\\/style');const js=(files['app.js']||'').replace(/<\/script/gi,'<\\/script');$('frame').srcdoc=`<!doctype html><meta http-equiv="Content-Security-Policy" content="${policy}"><style>${css}</style>${files['index.html']||'<p>No index.html</p>'}<script>${js}</script>`;};
async function initialize(){
 if(busy)return;busy=true;ready=false;toggleControls();showStatus('Loading engineering projects…');
 try{
  const rows=await api('catalog');
  if(!Array.isArray(rows)||!rows.length)throw Error('No engineering projects are available yet.');
  catalog=rows;$('project').replaceChildren(...catalog.map(p=>new Option(p.title,p.id)));
  // Guests have no remote progress. Do not block the public catalog on a guaranteed 401.
  const token=session()?.token;
  if(token){
   showStatus('Loading your saved project progress…');
   try{const saved=await api('progress');progress=Object.fromEntries(saved.map(p=>[p.project,p]))}
   catch(e){
    if(e.status!==401||session()?.token!==token)throw e;
    localStorage.removeItem('v5-session');progress={};
   }
  }
  load();ready=true;showStatus(session()?.token?'':'You can explore and edit projects. Sign in to save, test or run them.');
 }catch(e){showStatus(e.message||'Could not load engineering projects.',true)}
 finally{busy=false;toggleControls()}
}
initialize();
