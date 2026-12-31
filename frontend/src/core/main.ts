// Guests may browse; validate existing sessions without redirecting.
if (!/^\/developer\/?$/.test(location.pathname)) {
 let session;try{session=JSON.parse(localStorage.getItem('v5-session'))}catch{}
 if(session?.token){fetch('/api/platform/me',{headers:{Authorization:'Bearer '+session.token}}).then(response=>{if(response.status===401){try{if(JSON.parse(localStorage.getItem('v5-session'))?.token===session.token)localStorage.removeItem('v5-session')}catch{}}}).catch(()=>{})}
}
// Native editor adapter; optional Monaco can be restored in a later build.
function showNotice(message){let n=document.getElementById('notice');if(!n){n=document.createElement('div');n.id='notice';n.setAttribute('role','status');document.body.append(n)}n.textContent=message;n.hidden=false;setTimeout(()=>n.hidden=true,6000)}
import {EditorManager} from './editor-manager.js';
import {CatalogIndex, submissionProgress} from './catalog-index.js';
import {createHandleLookup} from './public-handles.js';
import {fetchProblemDetail as problemDetail,problemDeadline} from './problem-load.js';
import {problemTabs, problemPath, parseProblemRoute, isSlug, updateLocation} from './workspace-routes.js';
const homeTitle=document.title, canonicalLink=document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
const homeCanonical=canonicalLink?.href;
let routeTab='description', selectingRouteTab=false, routeReady=false;
const monaco={KeyMod:{CtrlCmd:1,Shift:2},KeyCode:{Enter:4},editor:{setModelLanguage:(m,l)=>m.language(l),setTheme:t=>editor.theme(t)}};
const $=(id:string):any=>document.getElementById(id), read=(k,d)=>{try{return JSON.parse(localStorage.getItem(storageKey(k)))??d}catch{return d}},store=(k,v)=>localStorage.setItem(storageKey(k),JSON.stringify(v));
function storageKey(k){if(k==='v5-session')return k;let n;try{n=JSON.parse(localStorage.getItem('v5-session'))?.name}catch{}return 'account:'+ (n||'guest')+':'+k;}
let activeContest=null,contestOpening=false;
let runnable=null;fetch('/api/languages').then(r=>r.ok?r.json():null).then(list=>{if(Array.isArray(list))runnable=list}).catch(()=>{});
let problems=[],current=null,editing=null,cases=[],custom=false,bookmarks=read('bookmarks',[]),history=[],onlySaved=false,busy=false,reviewOnly=false;
let catalogIndex=new CatalogIndex(), progressIndex=submissionProgress(history);
const editor=new EditorManager($('editor'));
editor.keys('default');let editorStarted=false,loadingPracticeCode=false;

async function api(path,options:any={}){const token=read('v5-session',null)?.token;const r=await fetch('/api/'+path,{...options,headers:{'Content-Type':'application/json',Authorization:'Bearer '+(read('v5-session',null)?.token||''),...(/^\/developer\/?$/.test(location.pathname)?{'x-admin-key':$('key').value}:{}),...options.headers}});const data=await r.json();
if(r.status===401){
    if(read('v5-session',null)?.token===token)localStorage.removeItem('v5-session');
    throw Error('Please sign in to use this feature.');
}
if(r.status===402){const e:any=Error(data.error||'Pro required');e.status=402;throw e}if(!r.ok){const e:any=Error(data.error||`Request failed (${r.status})`);e.status=r.status;throw e}return data}
let show = function(id:string){if(routeReady&&id!=='workspace'){invalidateProblemOpen();if(parseProblemRoute(location))updateLocation('/');document.title=homeTitle;if(canonicalLink)canonicalLink.href=homeCanonical;clearRouteError()}for(const x of ['dashboard','workspace','admin'])$(x).hidden=x!==id;editor.layout();if(id==='workspace'&&!editorStarted){editorStarted=true;editor.start('practice')}}
function el(tag:string,text?:any,cls?:string):any{const e=document.createElement(tag);e.textContent=text??'';if(cls)e.className=cls;return e}
function button(text,fn){const b=el('button',text);b.type='button';b.onclick=fn;return b}
let render = function(){const solved=new Set(history.filter(x=>x.status==='accepted'&&x.submit).map(x=>x.problem));$('stats').replaceChildren(...[catalogLoaded?`${problems.length} problems${catalogComplete?'':' · loading more…'}`:'Loading problems…',`${solved.size} solved`,`${history.length} submissions`].map(x=>el('div',x)));$('rows').replaceChildren();for(const p of problems.filter(p=>(!$('categoryFilter')?.value||(p.category||'Algorithms')===$('categoryFilter').value)&&(!onlySaved||bookmarks.includes(p.id))&&(!reviewOnly||!solved.has(p.id))&&(!$('topic')?.value||(p.topics||[]).includes($('topic').value))&&(!$('filter').value||p.difficulty===$('filter').value)&&`${p.id} ${p.title} ${p.topics}`.toLowerCase().includes($('search').value.toLowerCase()))){const tr=el('tr');const name=el('td');name.append(button((solved.has(p.id)?'✓ ':'')+p.title,()=>open(p)));const mark=el('td',String(p.rating??'—'));tr.append(name,el('td',p.difficulty,p.difficulty),el('td',(p.topics||[]).join(', ')),mark);$('rows').append(tr)}}
let catalogLoaded=false,catalogRequest=null,openRevision=0,pendingProblem=null;
let catalogComplete=false,lastCatalogSync=0,historyRequest=null,historyToken=null,catalogETag=null;
function updateProgress(){
 const next=submissionProgress(history);
 const equal=(a,b)=>a.size===b.size&&[...a].every(x=>b.has(x));
 if(next.count!==progressIndex.count||!equal(next.solved,progressIndex.solved)||!equal(next.attempted,progressIndex.attempted))progressIndex=next;
}
async function syncHistory(force=false){
 const token=read('v5-session',null)?.token;
 if(!token){history=[];updateProgress();return}
 if(historyRequest&&historyToken===token){if(!force)return historyRequest;await historyRequest.catch(()=>{});return syncHistory(false)}
 historyToken=token;
 const request=api('v18/submission-index').catch(e=>{if(e.status===404)return api('v18/submissions');throw e}).then(rows=>{
  if(read('v5-session',null)?.token!==token)return;
  history=rows.map(r=>({...r,submit:true,title:catalogIndex.get(r.problem)?.title||r.problem,date:new Date(r.created*1000).toLocaleString()}));
  updateProgress();
 }).finally(()=>{if(historyRequest===request)historyRequest=null});
 historyRequest=request;
 return request;
}
function acceptCatalog(rows,complete){
 if(!Array.isArray(rows)||!rows.every(p=>p&&typeof p.id==='string'&&typeof p.title==='string'))throw Error('Invalid problem catalog');
 problems=rows;catalogIndex=new CatalogIndex(rows);catalogLoaded=true;catalogComplete=complete;
 if($('topic')){const v=$('topic').value;$('topic').replaceChildren(new Option('All topics',''),...[...catalogIndex.facets.topic.keys()].sort().map(t=>new Option(t,t)));$('topic').value=v;}
 render();
}
async function staticCatalog(name){const r=await fetch('/'+name);if(!r.ok)throw Error('Catalog unavailable');return r.json()}
async function refresh(){
 if(/^\/developer\/?$/.test(location.pathname))return;
 if(!catalogRequest&&(!catalogComplete||Date.now()-lastCatalogSync>60000)){
 catalogRequest=(async()=>{
  if(!catalogLoaded){
   try{const first=await staticCatalog('highh-first-page.txt');acceptCatalog(first,false);
    await new Promise(resolve=>setTimeout(resolve,50));
    const rest=await staticCatalog('highh-rest.txt');if(!Array.isArray(rest))throw Error('Invalid remaining catalog');acceptCatalog(first.concat(rest),true);
   }catch(e){/* Live API remains the fallback. */}
  }
  try{const r=await fetch('/api/problem-index',{headers:catalogETag?{'If-None-Match':catalogETag}:{}});
   if(r.status!==304){if(!r.ok)throw Error('Catalog request failed ('+r.status+')');acceptCatalog(await r.json(),true);catalogETag=r.headers.get('ETag');}
   else if(!catalogComplete)throw Error('Unexpected unchanged catalog');
   lastCatalogSync=Date.now();}
  catch(e){if(!catalogLoaded){$('stats').replaceChildren(el('div',e.message),button('Retry',refresh));}}
 })().finally(()=>{catalogRequest=null});
 }
 const pendingHistory=syncHistory().then(()=>{if(catalogLoaded)render()}).catch(()=>{});
 await Promise.all([catalogRequest,pendingHistory]);
}
function functionStarter(p,lang){if(p?.mode!=='function')return '';if(lang==='typescript')return p.starter?.javascript||'';return '// Read the JSON argument array from stdin and print the JSON result to stdout.\n';}
function draftKey(){return `draft:${current?.id}:${$('lang').value}`}
function loadCode(){const prior=loadingPracticeCode;loadingPracticeCode=true;try{monaco.editor.setModelLanguage(editor.getModel(),$('lang').value==='c'?'cpp':$('lang').value);editor.setValue(read(draftKey(),current?.starter?.[$('lang').value]||functionStarter(current,$('lang').value)))}finally{loadingPracticeCode=prior}}
let draftStorageWarned=false;editor.onDidChangeModelContent(()=>{if(current&&!loadingPracticeCode){try{store(draftKey(),editor.getValue());draftStorageWarned=false}catch{if(!draftStorageWarned){draftStorageWarned=true;showNotice('Browser storage is full or unavailable. Copy your code before leaving this page.')}}}});
function clearRouteError(){document.getElementById('problem-route-error')?.remove()}
function clearProblemStatus(){document.getElementById('problem-open-status')?.remove()}
function invalidateProblemOpen(){
 openRevision++;
 if(pendingProblem){pendingProblem.deadline.cancel();clearTimeout(pendingProblem.slow);pendingProblem=null}
 clearProblemStatus();clearRouteError();
}
function showRouteError(message:string,retry:()=>unknown=restoreProblemRoute){
 clearRouteError();const notice=el('div','','problem-open-panel');notice.id='problem-route-error';notice.setAttribute('role','alert');
 notice.append(el('strong','Could not open problem'),el('p',message),button('Retry problem',retry),button('Back to problems',()=>$('home').click()));document.body.append(notice)
}
function startProblemOpen(p,tab,direct){
 invalidateProblemOpen();const deadline=problemDeadline(),revision=openRevision;
 const panel=el('div','','problem-open-panel');panel.id='problem-open-status';panel.setAttribute('role','status');
 const label=el('strong','Opening '+(p.title||'problem')+'…'),description=el('p','Loading problem details and public examples.');
 panel.append(label,description,button('Cancel',()=>{invalidateProblemOpen();if(direct)$('home').click()}));document.body.append(panel);
 const request={id:p.id,tab,deadline,revision,slow:undefined as ReturnType<typeof setTimeout>|undefined};
 request.slow=setTimeout(()=>{description.textContent='The problem service is taking longer than expected. You can wait or cancel.'},1800);
 pendingProblem=request;return request;
}
function finishProblemOpen(request){
 request.deadline.finish();clearTimeout(request.slow);
 if(pendingProblem===request){pendingProblem=null;clearProblemStatus()}
}
function applyProblemTab(tab,mode){routeTab=tab;updateLocation(problemPath(current.id,tab),mode);document.title=current.title+' · '+tab[0].toUpperCase()+tab.slice(1)+' | HIGHH';if(canonicalLink&&isSlug(current.id))canonicalLink.href=new URL('/problems/'+current.id+'/',homeCanonical).href}
function selectProblemTab(tab,mode){selectingRouteTab=true;try{applyProblemTab(tab,mode);$(problemTabs[tab]).click()}finally{selectingRouteTab=false}}
async function restoreProblemRoute(){
 const route=parseProblemRoute(location);
 if(busy){if(current&&!$('workspace').hidden)applyProblemTab(routeTab,'replace');showNotice('Wait for the current run to finish.');return}
 if(!route){invalidateProblemOpen();if(routeReady)$('home').click();return}
 if(current?.id===route.id&&!$('workspace').hidden){invalidateProblemOpen();selectProblemTab(route.tab,'replace');return}
 await open({id:route.id},{tab:route.tab,routeMode:'replace',direct:true});
}
let open: (p:any, options?:{tab?:any,routeMode?:any,direct?:boolean})=>boolean|Promise<boolean> = async function(p,{tab='description',routeMode='push',direct=false}={}){
 if(busy){showNotice('Wait for the current run to finish.');return false}
 if(pendingProblem?.id===p.id&&pendingProblem.tab===tab)return false;
 const target=p,request=startProblemOpen(p,tab,direct);
 try{p=await problemDetail(p,request.deadline.controller.signal)}
 catch(e){
  if(request.revision!==openRevision)return false;
  finishProblemOpen(request);
  const message=request.deadline.timedOut?'The problem service did not respond in time. Please retry.':e instanceof SyntaxError?'The problem service returned an invalid response. Please retry.':e.message||'Unable to reach the problem service. Please retry.';
  if(direct){const saved=routeReady;routeReady=false;try{show('dashboard')}finally{routeReady=saved}document.title='Problem unavailable | HIGHH';if(canonicalLink)canonicalLink.href=homeCanonical}
  showRouteError(message,()=>open(target,{tab,routeMode,direct}));return false;
 }
 finally{finishProblemOpen(request)}
 if(request.revision!==openRevision||busy)return false;
 window.scrollTo(0,0);current=p;if($('notesText')){$('notesText').value=read('notes:'+p.id,'');$('verdict').textContent='';}show('workspace');$('problemTitle').textContent=p.title;for(const opt of $('lang').options)opt.disabled=p.languages?.length?!p.languages.includes(opt.value):p.mode==='function'?!['python','javascript','typescript','c','cpp','java','rust','go'].includes(opt.value):['sql','shell'].includes(opt.value);for(const opt of $('lang').options){if(runnable&&!runnable.includes(opt.value))opt.disabled=true;opt.hidden=false}const usable=[...$('lang').options].find(o=>!o.disabled);$('run').disabled=$('submit').disabled=!usable;if(!usable){$('lang').selectedIndex=0;$('verdict').textContent='Running this problem is not available yet.'}else if(!$('lang').selectedOptions[0]||$('lang').selectedOptions[0].disabled)$('lang').value=usable.value;loadCode();$('caseTabs').replaceChildren();(p.cases||[]).forEach((c,i)=>$('caseTabs').append(button(`Case ${i+1}`,()=>{custom=false;$('stdin').value=c.input;$('stdin').readOnly=true;$('expected').textContent='Expected: '+c.output})));if($('caseTabs').firstChild)$('caseTabs').firstChild.click();else $('custom').click();$('result').textContent='';selectProblemTab(tab,routeMode);return true}
$('descTab').onclick=()=>{$('problemText').textContent=`${current.difficulty}\n\n${current.description}`};$('editorialTab').onclick=()=>{$('problemText').textContent=current.editorial||'No editorial yet.'};$('subTab').onclick=()=>{$('problemText').textContent=history.filter(x=>x.problem===current.id).map(x=>`${x.date}  ${x.language}  ${x.status}`).join('\n')||'No submissions yet.'};$('lang').onchange=loadCode;$('reset').onclick=()=>{if(confirm('Reset code?'))editor.setValue(current.starter?.[$('lang').value]||functionStarter(current,$('lang').value))};$('custom').onclick=()=>{custom=true;$('stdin').readOnly=false;$('stdin').value='';$('expected').textContent='Custom input (no expected output)'};
function renderJudgeResult(r){
 const host=$('result');host.replaceChildren();
 if(!r.results){host.textContent=r.status+(r.total?` · ${r.completed||0}/${r.total} processed`:'');return;}
 const rows=r.results, passed=rows.filter(c=>['accepted','finished'].includes(c.status)).length;
 host.append(el('strong',`${passed}/${rows.length} test cases passed`));
 const details=el('details');details.append(el('summary','Test case details'));
 rows.forEach((c,i)=>{const row=el('div',`Case ${i+1}: ${c.status.replaceAll('_',' ')}${c.hidden?' · hidden':''}`);if(!c.hidden)row.append(el('div',`Output: ${c.output??''}\nExpected: ${c.expected??'—'}`));details.append(row)});host.append(details);
 if(r.status==='error')host.append(el('div','Judge service interrupted. Please retry.'));
}
async function execute(submit){if(busy)return;busy=true;$('run').disabled=$('submit').disabled=true;const p=current,language=$('lang').value,code=editor.getValue();try{const j=await api(submit?'submit':'run',{method:'POST',headers:submit&&globalThis.crypto?.randomUUID?{'Idempotency-Key':crypto.randomUUID()}:{},body:JSON.stringify({problem_id:p.id,language,code,contest:activeContest,stdin:$('stdin').value,custom})});for(let i=0;i<900;i++){const r=await api(`check/${j.id}/${j.token}`);if($('verdict')){$('verdict').textContent=r.status.replaceAll('_',' ').toUpperCase();$('verdict').dataset.status=r.status;} renderJudgeResult(r);if(!['queued','running'].includes(r.status)){if(submit){try{await syncHistory(true);render()}catch(e){showNotice('Submission completed; history refresh failed: '+e.message)}}if(r.error)showNotice(r.error);return}await new Promise(r=>setTimeout(r,Math.min(1000,150+i*100)))}throw Error('Polling timed out')}catch(e){$('result').textContent=e.message;if(e.status===402){const a=el('a',' View Pro plans');a.href='/pricing/';$('result').append(a)}}finally{busy=false;$('run').disabled=$('submit').disabled=false}}
$('run').onclick=()=>execute(false);$('submit').onclick=()=>execute(true);$('home').onclick=()=>{invalidateProblemOpen();show('dashboard');refresh()};$('all').onclick=()=>{onlySaved=false;reviewOnly=false;render();$('historyList').replaceChildren()};$('saved').onclick=()=>{onlySaved=true;reviewOnly=false;render()};$('history').onclick=()=>{$('historyList').replaceChildren(...history.map(x=>el('p',`${x.date} · ${catalogIndex.get(x.problem)?.title||x.title} · ${x.status}`)))};$('search').oninput=render;$('filter').onchange=render;$('theme').onclick=()=>{document.body.classList.toggle('light');monaco.editor.setTheme(document.body.classList.contains('light')?'vs':'vs-dark')};$('manage').onclick=()=>show('admin');
function drawCases(){$('caseEditor').replaceChildren();cases.forEach((c,i)=>{const box=el('div','','case');box.append(el('strong',`Case ${i+1}`));for(const k of ['input','output']){const l=el('label',k),t=el('textarea');t.value=c[k];t.oninput=()=>c[k]=t.value;l.append(t);box.append(l)}const l=el('label','Hidden '),ch=el('input');ch.type='checkbox';ch.checked=c.hidden;ch.onchange=()=>c.hidden=ch.checked;l.append(ch);box.append(l,button('Remove',()=>{cases.splice(i,1);drawCases()}));$('caseEditor').append(box)})}
function fill(p:any={}){editing=p.id||null;$('categoryEdit').value=p.category||'Algorithms';$('allowedLanguages').value=(p.languages||[]).join(',');for(const k of ['title','description','editorial','function'])$(k).value=p[k]||'';$('difficulty').value=p.difficulty||'Easy';$('topics').value=(p.topics||[]).join(',');$('mode').value=p.mode||'stdin';$('checker').value=p.checker||'exact';$('starter').value=JSON.stringify(p.starter||{},null,2);$('published').checked=p.published!==false;cases=structuredClone(p.cases||[{input:'',output:'',hidden:false}]);drawCases()}
function payload(){return {id:editing,category:$('categoryEdit').value,languages:$('allowedLanguages').value.split(',').map(x=>x.trim()).filter(Boolean),title:$('title').value,difficulty:$('difficulty').value,topics:$('topics').value.split(',').map(x=>x.trim()).filter(Boolean),description:$('description').value,editorial:$('editorial').value,mode:$('mode').value,function:$('function').value,checker:$('checker').value,starter:JSON.parse($('starter').value),published:$('published').checked,cases}}
async function adminLoad(){try{const ps=await api('admin/problems');$('adminList').replaceChildren(...ps.map(p=>button(p.title,()=>fill(p))));$('message').textContent=`${ps.length} problems loaded`}catch(e){$('message').textContent=e.message}}
$('load').onclick=adminLoad;$('new').onclick=()=>fill();$('addCase').onclick=()=>{cases.push({input:'',output:'',hidden:true});drawCases()};$('form').onsubmit=async e=>{e.preventDefault();try{const r=await api('admin/problems',{method:'POST',body:JSON.stringify(payload())});editing=r.id;await adminLoad();$('message').textContent='Saved';refresh()}catch(e){$('message').textContent=e.message}};$('delete').onclick=async()=>{if(editing&&confirm('Delete problem?'))try{await api('admin/problems/'+editing,{method:'DELETE'});fill();adminLoad();refresh()}catch(e){$('message').textContent=e.message}};$('export').onclick=()=>{try{const a=el('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(payload(),null,2)],{type:'application/json'}));a.download='problem.json';a.click();URL.revokeObjectURL(a.href)}catch(e){$('message').textContent=e.message}};$('import').onclick=()=>$('file').click();$('file').onchange=async()=>{try{const p=JSON.parse(await $('file').files[0].text());if(Array.isArray(p)){for(const item of p)await api('admin/problems',{method:'POST',body:JSON.stringify(item)});adminLoad()}else {await api('admin/problems',{method:'POST',body:JSON.stringify(p)});fill(p);await adminLoad();$('message').textContent='Imported successfully';}}catch(e){$('message').textContent=e.message}};
$('seed').onclick=()=>fill({title:'Two Sum',difficulty:'Easy',topics:['Arrays','Hash map'],description:'Find two distinct indices whose values sum to the target. Exactly one pair exists. Return the indices in any order.',mode:'function',function:'twoSum',checker:'unordered',starter:{python:'class Solution:\n    def twoSum(self, nums, target):\n        pass',javascript:'class Solution {\n  twoSum(nums, target) {\n  }\n}'},cases:[{input:'[[2,7,11,15],9]',output:'[0,1]',hidden:false},{input:'[[3,2,4],6]',output:'[1,2]',hidden:false},{input:'[[3,3],6]',output:'[0,1]',hidden:true}]});fill();refresh();const developer=/^\/developer\/?$/.test(location.pathname);if(developer){show('admin');adminLoad();}else{document.querySelector<HTMLElement>('#admin').removeAttribute('aria-live');setInterval(()=>{if(!document.hidden&&!$('dashboard').hidden && !document.querySelector<HTMLElement>('.catalog').hidden)refresh()},15000);window.addEventListener('focus',refresh);}

if ($('discussionTab')) {
 const showPosts=async(kind)=>{const id=current.id;const area=$('problemText');area.replaceChildren(el('h3',kind==='solution'?'Community solutions':'Discussion'));const list=el('div');area.append(list);const name=el('input');name.placeholder='Display name';const body=el('textarea');body.placeholder=kind==='solution'?'Share your approach and code':'Ask a question or share an idea';const status=el('p');area.append(name,body,button('Post',async()=>{try{await api('posts/'+id,{method:'POST',body:JSON.stringify({kind,name:name.value,body:body.value})});await showPosts(kind)}catch(e){status.textContent=e.message}}),status);try{const posts=await api('posts/'+id);if(current.id!==id)return;for(const post of posts.filter(p=>p.kind===kind)){const card=el('article','','post');card.append(el('strong',post.name),el('p',post.body),el('small',post.date));list.append(card)}if(!list.children.length)list.append(el('p','No posts yet. Start the conversation.'))}catch(e){status.textContent=e.message}};
 $('discussionTab').onclick=()=>showPosts('discussion');$('solutionsTab').onclick=()=>showPosts('solution');
 for(const [key,delta] of [['prevProblem',-1],['nextProblem',1]] as const)$(key).onclick=()=>{const i=catalogIndex.position(current.id);if(i<0)return showNotice('Problem list is still loading.');if(problems[i+delta])open(problems[i+delta])};
 document.querySelectorAll('.description .toolbar button').forEach(b=>b.addEventListener('click',()=>{if(b.id.endsWith('Tab')){document.querySelectorAll('.description .toolbar button').forEach(x=>x.classList.remove('active'));b.classList.add('active')}}));
}

if ($('topic')) {
 $('topic').onchange=render;
 $('random').onclick=()=>{if(problems.length)open(problems[Math.floor(Math.random()*problems.length)])};
 $('review').onclick=()=>{reviewOnly=true;onlySaved=false;render()};
 $('progress').onclick=()=>{const solved=new Set(history.filter(x=>x.submit&&x.status==='accepted').map(x=>x.problem));const submissions=history.filter(x=>x.submit);const area=$('insights');area.replaceChildren(el('h2','Your progress'),el('p',`${solved.size} solved · ${submissions.length} submissions · ${submissions.length?Math.round(100*submissions.filter(x=>x.status==='accepted').length/submissions.length):0}% acceptance`));for(const d of ['Easy','Medium','Hard']){const group=problems.filter(p=>p.difficulty===d);const n=group.filter(p=>solved.has(p.id)).length;const bar=el('progress');bar.max=group.length||1;bar.value=n;area.append(el('p',`${d}: ${n} / ${group.length}`),bar)}};
 $('notesToggle').onclick=()=>{$('notesPanel').hidden=!$('notesPanel').hidden};
 $('notesText').oninput=()=>{if(current)store('notes:'+current.id,$('notesText').value)};
 $('focusMode').onclick=()=>{$('workspace').classList.toggle('focus-mode');editor.layout()};
 editor.addCommand(monaco.KeyMod.CtrlCmd|monaco.KeyCode.Enter,()=>{if(current)execute(false)});
 editor.addCommand(monaco.KeyMod.CtrlCmd|monaco.KeyMod.Shift|monaco.KeyCode.Enter,()=>{if(current)execute(true)});
}

// Account and platform navigation, isolated from developer workspace.
if (!developer) {
 const session=()=>read('v5-session',null);
 const call=(path,body?:any)=>api('platform/'+path,{headers:{Authorization:'Bearer '+(session()?.token||'')},...(body===undefined?{}:{method:'POST',body:JSON.stringify(body)})});
 const panel=$('insights');
 const showPanel=async(fn)=>{show('dashboard');panel.replaceChildren();try{await fn()}catch(e){panel.append(el('p',e.message))}};
 const nav=document.querySelector<HTMLElement>('#dashboard aside');
 const add=(title,fn)=>nav.append(button(title,()=>showPanel(fn)));
 const line=(s)=>panel.append(el('p',s));
 add('Account',async()=>{if(session()){line('Signed in as '+session().name);panel.append(button('Sign out',async()=>{await call('logout',{});store('v5-session',null);location.reload()}));return}const n=el('input'),p=el('input'),email=el('input');email.type='email';email.placeholder='Email (Appwrite)';n.placeholder='Username';p.placeholder='Password (8+ characters)';p.type='password';panel.append(n,email,p);for(const a of ['login','register'])panel.append(button(a,async()=>{try{store('v5-session',await call(a,{name:n.value,email:email.value,password:p.value}));location.reload()}catch(e){line(e.message)}}))});
 add('Profile',async()=>{const r=await call('profile');line(`${r.name} · ${r.solved} solved · ${r.submissions} submissions`);for(const [d,n] of Object.entries(r.heatmap))line(`${d}: ${n} submissions`)});
 add('Server submissions',async()=>{for(const r of await call('submissions'))line(`${r.problem} · ${r.language} · ${r.status} · ${new Date(r.created*1000).toLocaleString()}`)});
 add('Leaderboard',async()=>{(await call('leaderboard')).forEach((r,i)=>line(`${i+1}. ${r.name} — ${r.solved} solved`))});
 add('Daily challenge',async()=>{const r=await call('daily');const p=catalogIndex.get(r.problem);if(p)open(p)});
 add('Study plans',async()=>{for(const topic of [...new Set(problems.flatMap(p=>p.topics))])panel.append(button(topic,()=>{$('topic').value=topic;$('all').click();render()}))});
 add('Collections',async()=>{const t=el('input');t.placeholder='Collection title';panel.append(t,button('Save bookmarked problems as public collection',async()=>{try{await call('collections',{title:t.value,problems:bookmarks,public:true});line('Saved')}catch(e){line(e.message)}}));for(const r of await call('collections')){line(r.title+' · '+r.owner);for(const id of r.problems){const p=catalogIndex.get(id);if(p)panel.append(button(p.title,()=>open(p)))}}});
 add('Contests',async()=>{for(const r of await call('contests')){line(`${r.title} · ${new Date(r.start*1000).toLocaleString()} · ${r.duration/60} minutes`);panel.append(button('Register / virtual entry',async()=>{try{const j=await call('join',{id:r.id});line(j.virtual?'Virtual entry registered':'Registered')}catch(e){line(e.message)}}))}});
}

// V6 workspace and network tools.
if(!developer){
 const extra=(path,p?:any)=>api('extras/'+path,p===undefined?{}:{method:'POST',body:JSON.stringify(p)});
 const safe=fn=>async()=>{try{await fn()}catch(e){showNotice(e.message)}};
 const tools=document.querySelector<HTMLElement>('.coding .toolbar');
 const restore=button('Code Restore',safe(async()=>{const local=history.find(x=>x.submit&&x.problem===current.id&&x.language===$('lang').value);let code=local?.code;if(read('v5-session',null)){const r=await extra('restore',{problem:current.id,language:$('lang').value});code=r.code??code;if(code==null){const rows=await api('v18/submissions');code=rows.find(x=>x.problem===current.id&&x.language===$('lang').value)?.code}}if(code==null)throw Error('No previous submission');if(confirm('Replace current draft?'))editor.setValue(code)}));tools.insertBefore(restore,$('reset'));$('reset').textContent='Reset Workspace';
 const clock=el('span','00:00','solve-time');clock.id='solveTime';clock.setAttribute('aria-label','Active practice time');tools.prepend(clock);
 let tracked=null,elapsed=0,started=null;
 const visible=()=>tracked&&current?.id===tracked&&!$('workspace').hidden&&!document.hidden;
 function updateClock(){const now=performance.now();if(started!==null){elapsed+=Math.max(0,now-started);started=null;}if(visible())started=now;const sec=Math.floor(elapsed/1000);clock.textContent=`${Math.floor(sec/60)}:${String(sec%60).padStart(2,'0')}`;clock.title=tracked?'Active practice time (pauses when hidden)':'Start manually';}
 function begin(){if(!current||$('workspace').hidden||tracked===current.id)return;tracked=current.id;elapsed=0;updateClock();startButton.hidden=true;}
 const startButton=button('Start',begin);startButton.id='solveStart';clock.after(startButton);
 const beforeOpen=open;open=function(p,options){if(busy)return false;tracked=null;elapsed=0;started=null;clock.textContent='0:00';startButton.hidden=false;loadingPracticeCode=true;try{return beforeOpen(p,options)}finally{loadingPracticeCode=false}};
 document.addEventListener('visibilitychange',updateClock);setInterval(updateClock,250);
 const file=el('input');file.type='file';file.hidden=true;file.onchange=safe(async()=>{if(file.files[0].size>65536)throw Error('File too large');editor.setValue(await file.files[0].text());file.value=''});tools.append(file,button('Source Upload',()=>file.click()));
 const testbar=document.querySelector<HTMLElement>('.tests .toolbar');testbar.append(button('Raw / structured',()=>{if(!current)return;const t=$('stdin');try{const v=JSON.parse(t.value);t.value=t.value.includes('\n')?JSON.stringify(v):JSON.stringify(v,null,2)}catch{alert('Structured view requires JSON input')}}));
 const panel=$('insights'),nav=document.querySelector<HTMLElement>('#dashboard aside');
 const add=(title,fn)=>nav.append(button(title,safe(async()=>{show('dashboard');panel.replaceChildren(el('h2',title));await fn(panel)})));
 add('Submission Stream',async p=>{for(const r of await extra('stream'))p.append(el('p',`${r.name} · ${r.problem} · ${r.language} · ${r.status}`))});
 add('Coding Network',async p=>{const r=await extra('network');for(const n of r.users){if(n===read('v5-session',null)?.name)continue;const following=r.following.includes(n);p.append(button(`${following?'Unfollow':'Follow'} ${n}`,safe(async()=>{await extra('network',{target:n,remove:following});alert('Updated');}))) }p.append(el('h3','Network Rankings'));for(const x of r.rankings)p.append(el('p',`${x.name} — ${x.solved} solved`))});
 add('Arena Archives & Bulletin',async p=>{for(const a of await extra('arena')){p.append(el('h3',a.title),el('p',`${a.tier} · ${a.kind} · ${new Date(a.start*1000).toLocaleString()}`),el('p',a.announcement));for(const id of a.problems){const q=catalogIndex.get(id);if(q)p.append(button(q.title,()=>open(q)))}}});
 add('Contest Builder',async p=>{const title=el('input');title.placeholder='Contest title';const tier=el('select');for(const t of ['Beginner','Intermediate','Advanced','Elite'])tier.add(new Option(t));const kind=el('select');for(const t of ['Competition','Learning round'])kind.add(new Option(t));const start=el('input');start.type='datetime-local';const duration=el('input');duration.type='number';duration.value='60';const announcement=el('textarea');announcement.placeholder='Announcement';p.append(title,tier,kind,start,el('p','Duration (minutes)'),duration,announcement,el('p','Uses bookmarked questions'));p.append(button('Publish arena',safe(async()=>{await extra('arena',{title:title.value,tier:tier.value,kind:kind.value,start:Math.floor(new Date(start.value).getTime()/1000),duration:Number(duration.value)*60,announcement:announcement.value,problems:bookmarks});alert('Published')})))});
 const perf=button('Runtime Insights',safe(async()=>{const r=await extra('performance',{problem:current.id,language:$('lang').value});const area=$('problemText');area.replaceChildren(el('h3','Accepted submission elapsed times'),el('p','Includes process startup and compilation; not a CPU benchmark.'));if(!r.elapsed_ms.length)area.append(el('p','No accepted submissions yet.'));const max=Math.max(1,...r.elapsed_ms);for(const n of r.elapsed_ms.slice(0,100)){const bar=el('progress');bar.max=max;bar.value=n;area.append(el('p',`${n} ms`),bar)}area.append(el('p','See Memory Insights for measured peak RSS.'))}));document.querySelector<HTMLElement>('.description .toolbar').append(perf);
 $('subTab').onclick=safe(async()=>{const area=$('problemText');area.replaceChildren();if(!read('v5-session',null)){area.append(el('p','Sign in for persistent submission journals.'));return}for(const r of (await api('platform/submissions')).filter(x=>x.problem===current.id)){area.append(el('p',`${r.language} · ${r.status} · ${new Date(r.created*1000).toLocaleString()}`));const note=el('textarea');note.value=(await extra('journal',{id:r.id})).note;area.append(note,button('Save journal',safe(async()=>{await extra('journal',{id:r.id,note:note.value})})));for(const c of r.results||[])if(!c.hidden&&c.status==='wrong_answer')area.append(button('Copy failed input',()=>navigator.clipboard.writeText(c.input)))}});
 const originalRender=render;render=function(){originalRender();for(const tr of $('rows').children){const p=problems.find(x=>tr.firstChild.textContent.replace(/^✓ /,'')===x.title);if(p)tr.children[1].append(el('small',` · ${p.rating}`))}};
}

if(!developer){
 const call=(a,p?:any)=>api('v7/'+a,p===undefined?{}:{method:'POST',body:JSON.stringify(p)});
 const safe=f=>async()=>{try{await f()}catch(e){showNotice(e.message)}};
 const area=$('problemText'),bar=document.querySelector<HTMLElement>('.description .toolbar');
 const info=(title,f)=>bar.append(button(title,safe(async()=>{area.replaceChildren(el('h3',title));await f()})));
 info('Memory Insights',async()=>{const r=await call('memory',{problem:current.id,language:$('lang').value});area.append(el('p','Peak child RSS, including interpreter overhead; not isolated memory accounting.'));if(!r.bytes.length)area.append(el('p','No measured accepted submissions yet.'));for(const n of r.bytes){const b=el('progress');b.max=Math.max(...r.bytes,1);b.value=n;area.append(el('p',`${(n/1048576).toFixed(2)} MiB`),b)}});
 info('Solution Explorer',async()=>{for(const r of await call('solutions',{problem:current.id})){area.append(el('p',`${r.owner} · ${r.language} · ${r.elapsed_ms} ms elapsed`),el('pre',r.code))}area.append(el('h4','Share your accepted submissions'));if(read('v5-session',null))for(const r of (await api('platform/submissions')).filter(x=>x.problem===current.id&&x.status==='accepted'))area.append(button(`Share ${r.language} ${r.id.slice(0,8)}`,safe(async()=>{await call('share',{id:r.id});alert('Shared')})),button('Unshare',safe(async()=>{await call('share',{id:r.id,remove:true});alert('Unshared')})))});
 info('Complexity Insights',async()=>{const r=await call('complexity',{language:$('lang').value,code:editor.getValue()});area.append(el('p',r.message));if(r.loop_depth!==undefined)area.append(el('p',`Loop nesting: ${r.loop_depth} · Recursion detected: ${r.recursive}`))});
 document.querySelector<HTMLElement>('.coding .toolbar').append(button('Preliminary Validation',safe(async()=>{if(!current)return;const j=await api('precheck',{method:'POST',body:JSON.stringify({problem_id:current.id,language:$('lang').value,code:editor.getValue()})});for(let i=0;i<900;i++){const r=await api(`check/${j.id}/${j.token}`);$('result').textContent='Preliminary (visible tests only): '+r.status+'\n'+(r.results||[]).map(x=>x.status).join('\n');if(!['queued','running'].includes(r.status))return;await new Promise(r=>setTimeout(r,Math.min(1000,150+i*100)))}})));
 $('submit').textContent='Final Evaluation';
 const panel=$('insights');document.querySelector<HTMLElement>('#dashboard aside').append(button('Coding Circles',safe(async()=>{show('dashboard');const draw=async()=>{panel.replaceChildren(el('h2','Coding Circles'));const title=el('input'),invite=el('input');title.placeholder='Circle name';invite.placeholder='Invitation code';panel.append(title,button('Create circle',safe(async()=>{await call('circles',{title:title.value});await draw()})),invite,button('Join circle',safe(async()=>{await call('circles',{invite:invite.value});await draw()})));for(const r of await call('circles')){panel.append(el('h3',r.title));if(r.invite)panel.append(el('p','Invitation: '+r.invite));const body=el('textarea');panel.append(body,button('Post',safe(async()=>{await call('circle_posts',{id:r.id,body:body.value});await draw()})));for(const p of await call('circle_posts',{id:r.id}))panel.append(el('p',p.name+': '+p.body))}};await draw()})));
}
if(!developer){
 $('categoryFilter').onchange=()=>render();
 const panel=el('section');panel.className='catalog standalone-page';panel.hidden=true;document.body.insertBefore(panel,$('workspace'));
 const oldShow=show;show=function(id){panel.hidden=true;oldShow(id)};
 const page=async(title,fn)=>{oldShow('dashboard');$('dashboard').hidden=true;panel.hidden=false;panel.replaceChildren(el('h1',title),el('p','Loading…'));window.scrollTo(0,0);try{panel.lastChild.remove();await fn();if(panel.children.length===1)panel.append(el('p','Nothing here yet. Check back later.'))}catch(e){panel.append(el('p',e.message))}};
 $('learnNav').onclick=()=>page('Learn',async()=>{const lessons=await api('v9/lessons');let done=[];if(read('v5-session',null))done=await api('v9/progress');for(const l of lessons){const box=el('details');box.append(el('summary',l.title+(done.includes(l.id)?' ✓':'')),el('p',l.body));for(const id of l.problems||[]){const q=catalogIndex.get(id);if(q)box.append(button('Practice: '+q.title,()=>{activeContest=null;open(q)}))}if(l.video&&/^https:\/\//.test(l.video)){const a=el('a','Video explanation');a.href=l.video;a.target='_blank';a.rel='noopener';box.append(a)}box.append(button('Mark complete',async()=>{try{await api('v9/progress',{method:'POST',body:JSON.stringify({id:l.id})});$('learnNav').click()}catch(e){showNotice(e.message)}}));panel.append(box)}});
 $('contestNav').onclick=()=>page('Contests',async()=>{const contests=await api('platform/contests');if(!contests.length)panel.append(el('p','No contests scheduled. New contests will appear here when published.'));for(const r of contests){const now=Date.now()/1000,ended=now>=r.start+r.duration;panel.append(el('h2',r.title),el('p',`${ended?'Completed':now<r.start?'Upcoming':'Ongoing'} · ${new Date(r.start*1000).toLocaleString()}`),button(ended?'Virtual entry':'Register',async()=>{try{await api('platform/join',{method:'POST',body:JSON.stringify({id:r.id})});alert('Registered')}catch(e){showNotice(e.message)}}),button('Standings',async()=>{const rows=await api('v8/standings',{method:'POST',body:JSON.stringify({contest:r.id})});panel.append(el('pre',rows.map(x=>`${x.name} — ${x.solved} solved · ${x.penalty} penalty${x.virtual?' (virtual)':''}`).join('\n')||'No participants'))}));for(const id of r.problems){const q=catalogIndex.get(id);if(q){panel.append(button('Contest: '+q.title,()=>{activeContest=r.id;open(q)}));if(ended)panel.append(button('Upsolve: '+q.title,()=>{activeContest=null;open(q)}))}}}});
 $('rankNav').onclick=()=>page('Rankings',async()=>{const rows=await api('platform/leaderboard');if(!rows.length)panel.append(el('p','No ranked users yet. Sign in and submit solutions to get started.'));for(const [i,r] of rows.entries())panel.append(el('p',`${i+1}. ${r.name} — ${r.solved} solved`))});
 $('discussNav').onclick=()=>page('Discuss',async()=>{for(const q of problems)panel.append(button(q.title,()=>{activeContest=null;open(q,{tab:'discussion'})}))});
 const home=$('home').onclick;$('home').onclick=()=>{activeContest=null; $('insights').replaceChildren(); $('historyList').replaceChildren(); home();window.scrollTo(0,0)};
 const nav=document.querySelector<HTMLElement>('#dashboard aside');
 for(const b of nav.querySelectorAll('button'))if(['Contests','Leaderboard'].includes(b.textContent))b.remove();
 for(const id of ['home','learnNav','contestNav','rankNav','discussNav'])$(id).addEventListener('click',()=>{for(const x of ['home','learnNav','contestNav','rankNav','discussNav'])$(x).classList.toggle('selected-nav',x===id)});
 $('home').classList.add('selected-nav');

}else{$('lessonAdmin').onclick=async()=>{const area=$('message');area.replaceChildren();const t=el('textarea');t.rows=12;t.value=JSON.stringify({id:'new-lesson',title:'',track:'Python',body:'',problems:[],video:''},null,2);area.append(t,button('Save lesson',async()=>{try{await api('v9/lessons',{method:'POST',body:t.value});alert('Saved')}catch(e){showNotice(e.message)}}));for(const l of await api('v9/lessons'))area.append(button(l.title,()=>t.value=JSON.stringify(l,null,2)))}}

if(!developer){
 const catalog=document.querySelector<HTMLElement>('#dashboard .catalog');
 const panel=$('insights'), historyPanel=$('historyList');
 const content=el('section','','catalog dedicated-content');content.hidden=true;catalog.after(content);
 const previousShow=show;show=function(id){previousShow(id);if(id==='dashboard'){catalog.hidden=false;content.hidden=true;catalog.prepend(panel);catalog.append(historyPanel);panel.hidden=true;historyPanel.hidden=true}};
 const side=document.querySelector<HTMLElement>('#dashboard aside');
 const listNames=new Set(['Problemset','Bookmarks','Needs practice','Surprise me','Daily challenge']);
 for(const b of side.querySelectorAll('button')){
  const label=b.textContent;const old=b.onclick;
  b.onclick=async e=>{
   if(listNames.has(label)){show('dashboard');panel.replaceChildren();historyPanel.replaceChildren();await old?.call(b,e);return;}
   show('dashboard');panel.replaceChildren();historyPanel.replaceChildren();
   // Existing feature handlers use the same DOM nodes, moved into their own view.
   const result=old?.call(b,e);
   if($('dashboard').hidden)return;
   catalog.hidden=true;content.hidden=false;content.replaceChildren(el('h1',label));content.append(panel,historyPanel);panel.hidden=false;historyPanel.hidden=false;
   try{await result;if(!panel.children.length&&!historyPanel.children.length)panel.append(el('p','No records yet. Sign in or complete a submission to populate this page.'));}catch(err){panel.append(el('p',err.message));}
   for(const x of side.querySelectorAll('button'))x.classList.toggle('selected-nav',x===b);
   content.scrollTop=0;
  };
 }
 // One submissions destination; server history remains the authoritative account view.
 const local=side.querySelector<HTMLElement>('#history');if(local)local.textContent='Local history';
 const server=[...side.querySelectorAll('button')].find(b=>b.textContent==='Server submissions');if(server)server.textContent='My submissions';
 const top=document.querySelector<HTMLElement>('header nav');for(const a of top.querySelectorAll('a'))a.classList.add('nav-link');
}

if(!developer){
 const side=document.querySelector<HTMLElement>('#dashboard aside'), nav=document.querySelector<HTMLElement>('header nav'), catalog=document.querySelector<HTMLElement>('#dashboard .catalog');
 const controls=new Map([...side.querySelectorAll('button')].map(b=>[b.textContent,b]));
 const groups=[['Library',['Problemset','Bookmarks','Needs practice','Surprise me','Daily challenge','Study plans','Collections']],['Community',['Submission Stream','Coding Network','Coding Circles']],['Activity',[]]];
 side.replaceChildren();for(const [title,labels] of groups){side.append(el('h4',title));for(const label of labels){const b=controls.get(label);if(b)side.append(b)}}
 const account=el('details','','account-menu');account.append(el('summary',read('v5-session',null)?.display_name||read('v5-session',null)?.name||'Account'));const menu=el('div','','account-popover');for(const label of ['Profile','My submissions','Progress report']){const b=controls.get(label);if(b)menu.append(button(label,()=>{account.open=false;b.click()}))}menu.append(button('Subscription / Pro',()=>location.href='/pricing/'),button('Account settings',()=>location.href='/account/'),button('Sign out',async()=>{await api('platform/logout',{method:'POST',body:'{}'});localStorage.removeItem('v5-session');location.replace('/account/')}));account.append(menu);nav.append(account);document.getElementById('accountFallback')?.remove();
 const contest=$('contestNav'), original=contest.onclick;contest.onclick=async()=>{await original();const panel=document.querySelector<HTMLElement>('.standalone-page');const tools=el('div','','page-actions');for(const label of ['Arena Archives & Bulletin','Contest Builder']){const b=controls.get(label);if(b&&label!=='Contest Builder')tools.append(button('Contest archive',()=>b.click()))}panel.insertBefore(tools,panel.children[1]||null)};
 const title=catalog.querySelector<HTMLElement>('h1');title.textContent='Problem library';const intro=catalog.querySelector<HTMLElement>('p');if(intro)intro.hidden=true;
 const toolbar=catalog.querySelector<HTMLElement>('.toolbar'), chips=el('div','','category-chips');for(const option of $('categoryFilter').options){const b=button(option.value||'All problems',()=>{$('categoryFilter').value=option.value;render();for(const x of chips.children)x.classList.toggle('chosen',x===b)});chips.append(b)}chips.firstChild.classList.add('chosen');toolbar.before(chips);$('categoryFilter').hidden=true;
 const oldRender=render;render=function(){oldRender();for(const [i,tr] of [...$('rows').children].entries()){const p=problems.find(x=>tr.firstChild.textContent.replace(/^✓ /,'')===x.title);if(p){tr.firstChild.firstChild.textContent=(tr.firstChild.textContent.startsWith('✓')?'✓  ':'')+(catalogIndex.position(p.id)+1)+'. '+p.title}}};
 const home=$('home').onclick;$('home').onclick=()=>{onlySaved=false;reviewOnly=false;home();catalog.scrollTop=0;for(const b of side.querySelectorAll('button'))b.classList.remove('selected-nav')};
 const theme=$('theme'), oldTheme=theme.onclick;if(read('appearance','light')==='light')document.body.classList.add('light');editor.theme(document.body.classList.contains('light')?'vs':'vs-dark');theme.onclick=()=>{oldTheme();store('appearance',document.body.classList.contains('light')?'light':'dark')};
 // Make profile activity a calendar from actual server data.
 const profile=controls.get('Profile');if(profile)profile.onclick=async()=>{show('dashboard');const content=document.querySelector<HTMLElement>('.dedicated-content');catalog.hidden=true;content.hidden=false;content.replaceChildren(el('h1','Your profile'));try{const r=await api('platform/profile');const stats=el('div','','stats');for(const x of [r.name,r.solved+' solved',r.submissions+' submissions'])stats.append(el('div',x));content.append(stats,el('h2','Submission activity'));const heat=el('div','','heatmap');for(let i=363;i>=0;i--){const d=new Date(Date.now()-i*86400000).toISOString().slice(0,10),n=r.heatmap[d]||0;const cell=el('span');cell.title=d+' · '+n+' submissions';cell.dataset.level=String(Math.min(4,n));heat.append(cell)}content.append(heat,el('p','Activity over the last 364 days · UTC'));}catch(e){content.append(el('p',e.message),button('Sign in',()=>controls.get('Account').click()))}};
 render();
}

if(!developer){
 const nav=document.querySelector<HTMLElement>('header nav');const insights=nav.querySelector<HTMLElement>('a[href="/insights/"]');if(insights)insights.remove();
 const account=nav.querySelector<HTMLElement>('.account-popover');
 const page=async(title,draw)=>{show('dashboard');document.querySelector<HTMLElement>('#dashboard .catalog').hidden=true;const area=document.querySelector<HTMLElement>('.dedicated-content');area.hidden=false;area.replaceChildren(el('h1',title));try{await draw(area)}catch(e){area.append(el('p',e.message))}};
 const progress=()=>page('Progress',async area=>{const [profile,rows,mastery]=await Promise.all([api('platform/profile'),api('platform/submissions'),api('v8/mastery')]);const stats=el('div','','stats');const accepted=rows.filter(r=>r.status==='accepted').length;for(const t of [profile.solved+' solved',rows.length+' submissions',rows.length?(100*accepted/rows.length).toFixed(1)+'% acceptance':'No attempts yet'])stats.append(el('div',t));area.append(stats,el('h2','Submission activity'));const heat=el('div','','heatmap');for(let i=363;i>=0;i--){const d=new Date(Date.now()-i*86400000).toISOString().slice(0,10),n=profile.heatmap[d]||0;const cell=el('span');cell.dataset.level=Math.min(4,n);cell.title=d+' · '+n;heat.append(cell)}area.append(heat,el('h2','Practice history'));const table=el('table');const head=el('tr');for(const t of ['Problem','Language','Verdict','Submitted'])head.append(el('th',t));table.append(head);for(const r of rows){const tr=el('tr');const q=catalogIndex.get(r.problem);const td=el('td');td.append(button(q?.title||r.problem,()=>q&&open(q)));tr.append(td,el('td',r.language),el('td',r.status),el('td',new Date(r.created*1000).toLocaleString()));table.append(tr)}area.append(table);if(!rows.length)area.append(el('p','No submissions yet.'),button('Browse problems',()=>$('home').click()));area.append(el('h2','Topic mastery'));for(const [t,n] of Object.entries(mastery.topics)){const row=el('p',t+' · '+n+' solved');area.append(row)}});
 for(const b of account.querySelectorAll('button'))if(b.textContent==='Progress report'){b.textContent='Progress';b.onclick=()=>{nav.querySelector<HTMLDetailsElement>('details').open=false;progress()}};

}

// Dedicated dashboard layouts; preview records never enter the judge database.
if(!developer){
 const side=document.querySelector<HTMLElement>('#dashboard aside'), nav=document.querySelector<HTMLElement>('header nav');
 const area=document.querySelector<HTMLElement>('.dedicated-content'), catalog=document.querySelector<HTMLElement>('#dashboard .catalog');
 let generation=0; const demo=()=>false;
 const toggle=button(demo()?'Preview data: on':'Preview data: off',()=>{store('design-preview',!demo());location.reload()});nav.append(toggle);
 const card=(title,subtitle?:any)=>{const c=el('section','','dash-card');c.append(el('h3',title));if(subtitle)c.append(el('p',subtitle,'muted'));return c};
 const grid=(...items)=>{const g=el('div','','dash-grid');g.append(...items);return g};
 const table=(headers,rows)=>{const t=el('table','','dash-table'),h=el('tr');headers.forEach(x=>h.append(el('th',x)));t.append(h);for(const row of rows){const tr=el('tr');for(const x of row){const td=el('td');if(x instanceof Node)td.append(x);else td.textContent=x;tr.append(td)}t.append(tr)}return t};
 const page=(title,subtitle,draw)=>async()=>{const seq=++generation;show('dashboard');catalog.hidden=true;area.hidden=false;area.replaceChildren(el('h1',title),el('p',subtitle,'muted'));if(demo())area.append(el('div','Design preview · sample records are illustrative and do not affect real results.','preview-banner'));const body=el('div','','dash-body');area.append(body);try{await draw(body)}catch(e){if(seq===generation)body.append(card('Unable to load',e.message))}};
 const get=async()=>{if(!problems.length)await refresh();return problems};
 const samples=()=>problems.slice(0,8).map((p,i)=>({name:['alex_demo','sam_demo','local_preview'][i%3],problem:p.id,language:'python',status:i%4===0?'wrong_answer':'accepted',created:Math.floor(Date.now()/1000)-i*3600}));
 const titleOf=id=>catalogIndex.get(id)?.title||id;
 const link=id=>button(titleOf(id),()=>{const p=catalogIndex.get(id);if(p)open(p)});
 const submissions=page('Submission stream','Explore recent judging activity across the platform.',async a=>{await get();let rows=await api('extras/stream');if(demo()&&!rows.length)rows=samples();const c=card('Recent submissions',`${rows.length} records`),filter=el('select');for(const x of ['All verdicts','accepted','wrong_answer','runtime_error'])filter.add(new Option(x));const holder=el('div');const draw=()=>{holder.replaceChildren(table(['User','Problem','Language','Verdict','Submitted'],rows.filter(r=>filter.selectedIndex===0||r.status===filter.value).map(r=>[r.name,link(r.problem),r.language,r.status.replaceAll('_',' '),new Date(r.created*1000).toLocaleString()])));if(!rows.length)holder.append(el('p','No submissions yet.'),button('Solve a problem',()=>$('home').click()))};filter.onchange=draw;c.append(filter,holder);draw();a.append(c)});
 const study=page('Study plans','Build mastery through focused problem collections.',async a=>{await get();const profile=await api('platform/submissions');const solved=new Set(profile.filter(r=>r.status==='accepted').map(r=>r.problem));const topics=[...new Set(problems.flatMap(p=>p.topics))];const cards=topics.map(t=>{const qs=problems.filter(p=>p.topics.includes(t)),n=qs.filter(p=>solved.has(p.id)).length,c=card(t,`${qs.length} problems · ${n} completed`),bar=el('progress');bar.max=qs.length;bar.value=n;c.append(bar,button('Start practice',()=>{a.replaceChildren(card(t,`${n} of ${qs.length} solved`),table(['Problem','Difficulty','Status'],qs.map(p=>[link(p.id),p.difficulty,solved.has(p.id)?'Solved':'Not solved'])),button('Back to plans',study))}));return c});a.append(grid(...cards))});
 const rankings=page('Rankings','Compare problem-solving performance.',async a=>{let rows=await api('platform/leaderboard');if(demo()&&!rows.length)rows=[{name:'alex_demo',solved:18},{name:'sam_demo',solved:12},{name:'local_preview',solved:7}];a.append(grid(...rows.slice(0,3).map((r,i)=>card(`#${i+1} · ${r.name}`,`${r.solved} solved`))));const c=card('Global leaderboard');c.append(table(['Rank','Programmer','Solved'],rows.map((r,i)=>[i+1,r.name,r.solved])));if(!rows.length)c.append(button('Start solving',()=>$('home').click()));a.append(c)});
 const contests=page('Contests','Compete, practice archived rounds and improve your skills.',async a=>{const rows=await api('platform/contests');const now=Date.now()/1000;const upcoming=rows.filter(r=>r.start+r.duration>now),past=rows.filter(r=>r.start+r.duration<=now);const c=card('Upcoming competitions');for(const r of upcoming){const x=card(r.title,new Date(r.start*1000).toLocaleString());x.append(button('Register',async()=>{try{await api('platform/join',{method:'POST',body:JSON.stringify({id:r.id})});showNotice('Registered')}catch(e){showNotice(e.message)}}));c.append(x)}if(!upcoming.length)c.append(card(demo()?'Sample weekly challenge':'No upcoming contests',demo()?'Illustrative event · 90 minutes · 4 problems':'Published contests will appear here.'));const archive=card('Contest archive');archive.append(table(['Contest','Date','Duration'],past.map(r=>[r.title,new Date(r.start*1000).toLocaleDateString(),`${r.duration/60} min`])));if(!past.length)archive.append(el('p',demo()?'Sample archive: Weekly challenge 01 · design preview only':'No completed contests yet.'));a.append(grid(c,archive))});
 const oldContest=$('contestNav').onclick; $('contestNav').onclick=contests;$('rankNav').onclick=rankings;
 for(const b of side.querySelectorAll('button')){if(b.textContent==='Study plans')b.onclick=study;if(b.textContent==='Submission Stream')b.onclick=submissions;}
 side.querySelectorAll('h4').forEach(h=>{if(!h.nextElementSibling||h.nextElementSibling.tagName==='H4')h.remove()});
}

// V14 unified product navigation and fully composed local preview pages.
if(!developer){
 const side=document.querySelector<HTMLElement>('#dashboard aside'),nav=document.querySelector<HTMLElement>('header nav'),catalog=document.querySelector<HTMLElement>('#dashboard .catalog'),area=document.querySelector<HTMLElement>('.dedicated-content');
 const controls=new Map([...side.querySelectorAll('button')].map(b=>[b.textContent,b]));
 side.replaceChildren(el('h4','PRACTICE'),...['Problemset','Daily challenge','Study plans'].map(x=>controls.get(x)).filter(Boolean));

 const toggle=[...nav.querySelectorAll('button')].find(b=>b.textContent.startsWith('Preview data'));if(toggle)toggle.remove();
 nav.querySelector<HTMLElement>('.account-popover').append($('theme'));
 const demo=()=>false, post=(path,data)=>api(path,{method:'POST',body:JSON.stringify(data)});
 const card=(title,body?:any)=>{const c=el('section','','dash-card');c.append(el('h3',title));if(body)c.append(el('p',body));return c};
 const grid=(...nodes)=>{const g=el('div','','dash-grid');g.append(...nodes);return g};
 const page=(title,sub)=>{show('dashboard');catalog.hidden=true;area.hidden=false;side.hidden=true;area.replaceChildren(el('h1',title));if(demo())area.append(el('p','LOCAL PREVIEW · Illustrative records are marked as samples.','preview-banner'));const b=el('div','','dash-body');area.append(b);return b};
 const hero=(k,t,s)=>{const h=el('div','','product-hero');h.append(el('small',k),el('h2',t),el('p',s));return h};
 const oldShow=show;show=function(id){oldShow(id);side.hidden=false};
 const home=$('home').onclick;$('home').onclick=()=>{side.hidden=false;home()};
 const oldRender=render;render=function(){oldRender();for(const tr of $('rows').children)tr.lastElementChild.hidden=false;const th=catalog.querySelector<HTMLElement>('thead th:last-child');if(th)th.hidden=false;if(!$('rows').children.length){const tr=el('tr'),td=el('td','No matching problems.');td.colSpan=4;tr.append(td);$('rows').append(tr)}};

 const colors=['teal','violet','blue','orange'];
 $('learnNav').onclick=async()=>{
  const b=page('Learning studio','Build practical skills at your own pace.');b.classList.add('learning-hub');

  const status=el('p','Loading lessons…');status.setAttribute('role','status');b.append(status);
  try{const lessons=await api('v9/lessons');let done=[],progressError='';const signed=!!read('v5-session',null);if(signed)try{done=await api('v9/progress')}catch(e){progressError=e.message}if(!b.isConnected)return;
   const completed=new Set(done), summary=el('div','','hub-summary');for(const [label,value] of [['Available lessons',lessons.length],['Tracks',new Set(lessons.map(l=>l.track)).size],['Completed',signed&&!progressError?lessons.filter(l=>completed.has(l.id)).length:'—']]){const c=card(label);c.append(el('strong',String(value)));summary.append(c)}b.append(summary);status.textContent=progressError?'Progress unavailable: '+progressError:!signed?'Sign in to save learning progress.':'';status.hidden=!status.textContent;
   const tools=el('div','','hub-tools'),search=el('input'),filter=el('select'),g=el('div','','hub-grid');search.placeholder='Search lessons or tracks';search.setAttribute('aria-label','Search lessons');filter.setAttribute('aria-label','Filter lessons');for(const [v,t] of [['all','All lessons'],['todo','Not completed'],['done','Completed']])filter.add(new Option(t,v));if(!signed||progressError)filter.disabled=true;tools.append(search,filter);b.append(el('h2','Explore lessons'),tools,g);
   function draw(){g.replaceChildren();for(const [i,l] of lessons.entries()){const finished=completed.has(l.id);if(!`${l.title} ${l.track} ${l.body}`.toLowerCase().includes(search.value.toLowerCase())||(filter.value==='done'&&!finished)||(filter.value==='todo'&&finished))continue;const c=card(l.title),cover=el('div',l.track,'course-cover '+colors[i%4]);c.prepend(cover);c.append(el('p',l.body),el('small',finished?'Completed':signed&&!progressError?'Not completed':'Lesson','hub-meta'));const action=button(finished?'Review lesson':'Open lesson',()=>{const a=page(l.title,l.track+' learning path');a.classList.add('learning-hub');a.append(button('← All lessons',()=>$('learnNav').click()),card('Lesson',l.body));const resources=card('Resources');const link=el('a','Find video tutorials');link.href='https://www.youtube.com/results?search_query='+encodeURIComponent(l.title+' programming tutorial');link.target='_blank';link.rel='noopener noreferrer';resources.append(link);if(l.video&&/^https:\/\//.test(l.video)){const v=el('a','Open course video');v.href=l.video;v.target='_blank';v.rel='noopener noreferrer';resources.append(v)}const practice=card('Practice exercises');let count=0;for(const id of l.problems||[]){const q=catalogIndex.get(id);if(q){count++;practice.append(button(q.title,()=>open(q)))}}if(!count)practice.append(el('p','No linked exercises available.'));const mark=button(finished?'Completed':'Mark complete',async()=>{mark.disabled=true;try{await post('v9/progress',{id:l.id});$('learnNav').click()}catch(e){showNotice(e.message);mark.disabled=false}});mark.disabled=finished||!signed;practice.append(mark);a.append(practice,resources)});action.className='hub-action';c.append(action);g.append(c)}if(!g.children.length)g.append(card('No matching lessons','Try a different search or filter.'))}search.oninput=filter.onchange=draw;draw();
  }catch(e){status.textContent='Unable to load lessons: '+e.message;b.append(button('Retry',()=>$('learnNav').click()))}
 };
 $('contestNav').onclick=async()=>{const b=page('Contest arena','Challenge yourself and compete with other programmers.');try{let rows=await api('platform/contests');if(!rows.length&&demo())rows=[{id:'sample-weekly',title:'Weekly Arena 01',start:Date.now()/1000+86400*5,duration:5400,problems:problems.slice(0,4).map(p=>p.id),sample:true},{id:'sample-sprint',title:'Algorithm Sprint 02',start:Date.now()/1000+86400*10,duration:5400,problems:problems.slice(4,8).map(p=>p.id),sample:true},{id:'sample-past',title:'Foundations Round',start:Date.now()/1000-86400*3,duration:3600,problems:problems.slice(0,3).map(p=>p.id),sample:true}];const detail=r=>{const a=page(r.title,(r.sample?'Sample event · ':'')+new Date(r.start*1000).toLocaleString());a.append(hero('COMPETITION',r.title,`${r.duration/60} minutes · ${r.problems.length} challenges`));const info=card('Contest overview','Solve challenges within the allotted time. Rankings depend on accepted solutions and contest rules.');info.append(button(r.sample?'Preview registration':'Register / virtual entry',async()=>{try{if(r.sample){showNotice('Sample registration preview only');return}await post('platform/join',{id:r.id});showNotice('Registration saved')}catch(e){showNotice(e.message)}}));a.append(info,card('Rules','Submit your own work. Sample events are not rated.'));info.append(button('Standings',async()=>{try{const rows=await api('arena/standings/'+r.id);const t=el('table');const h=el('tr');for(const x of ['Rank','User','Solved','Penalty'])h.append(el('th',x));t.append(h);rows.forEach((x,i)=>{const tr=el('tr');for(const v of [i+1,x.name,x.solved,x.penalty]){const td=el('td');if(v===x.name)td.append(publicUser(x.name));else td.textContent=String(v);tr.append(td)}t.append(tr)});info.append(t);if(!rows.length)info.append(el('p','No judged contest submissions yet.'))}catch(e){showNotice(e.message)}}));const qs=card('Challenges');for(const id of r.problems){const q=catalogIndex.get(id);if(q)qs.append(button(q.title,()=>{activeContest=r.sample?null:r.id;contestOpening=true;try{open(q)}finally{contestOpening=false}}))}a.append(qs,button('Back to contests',()=>$('contestNav').click()))};const g=grid(),archive=card('Past contests');for(const [i,r] of rows.entries()){const c=card(r.title,(r.sample?'Sample · ':'')+new Date(r.start*1000).toLocaleString());c.prepend(el('div',i%2?'⟐  SPRINT':'◇  ARENA','contest-cover '+colors[i%4]));c.append(el('p',`${r.duration/60} minutes · ${r.problems.length} problems`),button('View contest',()=>detail(r)));if(r.start+r.duration>Date.now()/1000)g.append(c);else archive.append(c)}if(!g.children.length)g.append(card('No scheduled rounds','New competitions appear here when published.'));b.append(el('h2','Upcoming contests'),g,archive)}catch(e){b.append(card('Unable to load contests',e.message))}};
 $('discussNav').onclick=async()=>{const b=page('Discuss','Share approaches, ask questions and learn from other developers.');const layout=el('div','','discussion-layout'),feed=el('div','','feed'),rail=card('Explore topics');layout.append(feed,rail);b.append(layout);const search=el('input');search.placeholder='Search discussions';const sort=el('select');for(const x of ['Newest','Most voted'])sort.add(new Option(x));const composer=card('Start a discussion');const select=el('select');for(const p of problems)select.add(new Option(p.title,p.id));const text=el('textarea');text.placeholder='Share a question or an approach…';composer.append(select,text,button('Publish',async()=>{try{await post('posts/'+select.value,{kind:'discussion',name:read('v5-session',{}).name||'local_preview',body:text.value});$('discussNav').click()}catch(e){showNotice(e.message)}}));feed.append(composer,search,sort);const list=el('div','','feed');feed.append(list);let rows=[];try{rows=(await Promise.all(problems.map(async p=>(await api('posts/'+p.id)).map(r=>({...r,problem:p.title,id:p.id}))))).flat();if(demo())rows.push(...problems.slice(0,4).map((p,i)=>({sample:true,name:['array_lab','code_atlas','bytecraft','logic_lane'][i],problem:p.title,id:p.id,body:['What is the most efficient approach to this problem?','How do you reason about edge cases before writing code?','Let’s compare time and space complexity for different solutions.','What test cases helped you understand this challenge?'][i],date:'Sample discussion',votes:12-i*3})));const votes=read('sample-votes',{});const draw=()=>{list.replaceChildren();const q=search.value.toLowerCase();const filtered=rows.filter(r=>(r.body+' '+r.problem).toLowerCase().includes(q));if(sort.selectedIndex)filtered.sort((a,b)=>(b.votes||0)-(a.votes||0));else filtered.sort((a,b)=>String(b.date).localeCompare(String(a.date)));for(const r of filtered){const c=card(r.problem),meta=el('small',`${r.name} · ${r.date}`);c.prepend(meta);c.append(el('p',r.body));const actions=el('div','','post-actions');if(r.sample){const key=r.id;actions.append(button('↑ '+((r.votes||0)+(votes[key]||0)),()=>{votes[key]=votes[key]?0:1;store('sample-votes',votes);draw()}))}actions.append(button('Open problem discussion',()=>{const p=catalogIndex.get(r.id);if(p){open(p);$('discussionTab').click()}}));c.append(actions);list.append(c)}if(!filtered.length)list.append(card('No discussions found','Start a conversation or change your search.'))};search.oninput=sort.onchange=draw;draw();for(const p of problems.slice(0,8))rail.append(button(p.title,()=>{search.value=p.title;draw()}));}catch(e){list.append(card('Unable to load discussions',e.message))}};
 render();
}

// Persistent community, using the existing V14 navigation.
if(!developer){
 const categories=['Algorithms','Interview Experiences','Career','System Design','Projects','AI','Competitive Programming','General Discussions'];
 const send=(path,p)=>api('upgrade/'+path,{method:'POST',body:JSON.stringify(p)});
 $('discussNav').onclick=async()=>{
 const area=socialScreen('Discuss');area.classList.add('community-page');
 const heading=el('div','','community-heading');heading.append(el('p','Ask questions, share approaches and learn together.','muted'));
 const form=el('form','','dash-card community-composer'),title=el('input'),body=el('textarea'),cat=el('select'),search=el('input'),filter=el('select'),feed=el('div','','feed'),status=el('p','','community-status');
 status.setAttribute('role','status');title.placeholder='Discussion title';title.required=true;title.maxLength=200;body.placeholder='Describe your question or idea…';body.required=true;body.maxLength=20000;search.placeholder='Search discussions';filter.append(new Option('All topics',''));categories.forEach(x=>{cat.append(new Option(x,x));filter.append(new Option(x,x))});
 for(const [node,label] of [[title,'Title'],[body,'Discussion'],[cat,'Category'],[search,'Search discussions'],[filter,'Filter by category']])node.setAttribute('aria-label',label);
 const publish=el('button','Publish discussion','primary');publish.type='submit';form.append(el('h2','New discussion'),title,cat,body,publish,status);form.hidden=true;
 heading.append(button('New discussion',()=>{if(!read('v5-session',null)?.token){location.href='/account/';return}form.hidden=!form.hidden;if(!form.hidden)title.focus()}));
 const tools=el('div','','community-tools');tools.append(search,filter);area.append(heading,form,tools,feed);
 let rows=[];const cards=new Map();
 const signed=()=>!!read('v5-session',null)?.token;
 const requireLogin=()=>{if(signed())return true;showNotice('Please sign in to participate.');return false};
 function makeCard(r){
  const c=el('article','','dash-card community-post'),actions=el('div','','community-actions'),comments=el('div','','community-comments'),meta=el('div','','community-meta');
  meta.append(publicUser(r.owner),el('span',r.category,'community-topic'),el('time',new Date(r.created*1000).toLocaleString()));
  c.append(meta,el('h2',r.title),el('p',r.body,'community-body'));
  const score=el('span',String(r.score),'community-score');let pending=false;
  const up=button('↑',()=>vote(1)),down=button('↓',()=>vote(-1));up.setAttribute('aria-label','Upvote');down.setAttribute('aria-label','Downvote');
  function paint(){score.textContent=String(r.score);up.setAttribute('aria-pressed',String(r.vote===1));down.setAttribute('aria-pressed',String(r.vote===-1))}
  async function vote(value){if(pending||!requireLogin())return;pending=true;const oldVote=r.vote||0,oldScore=r.score;value=oldVote===value?0:value;r.vote=value;r.score+=value-oldVote;paint();up.disabled=down.disabled=true;try{const result=await send('vote',{post:r.id,value});r.score=result.score;r.vote=result.vote}catch(e){r.vote=oldVote;r.score=oldScore;showNotice(e.message)}finally{pending=false;up.disabled=down.disabled=false;paint()}}
  const save=button(r.saved?'Saved':'Save',async()=>{if(!requireLogin())return;save.disabled=true;try{const result=await send('save',{post:r.id,saved:!r.saved});r.saved=result.saved;save.textContent=r.saved?'Saved':'Save';save.setAttribute('aria-pressed',String(r.saved))}catch(e){showNotice(e.message)}finally{save.disabled=false}});save.setAttribute('aria-pressed',String(!!r.saved));
  const toggle=button('Comments · '+r.comments,async()=>{comments.hidden=!comments.hidden;toggle.setAttribute('aria-expanded',String(!comments.hidden));if(!comments.hidden&&!comments.dataset.loaded){toggle.disabled=true;try{drawComments(await api('upgrade/comments/'+r.id));comments.dataset.loaded='1'}catch(e){comments.hidden=true;toggle.setAttribute('aria-expanded','false');showNotice(e.message)}finally{toggle.disabled=false}}});toggle.setAttribute('aria-expanded','false');comments.hidden=true;
  function drawComments(items){comments.replaceChildren();const list=el('div','','community-thread');comments.append(list);const nodes=new Map();for(const item of items){const entry=el('div','','community-reply');entry.append(publicUser(item.owner),el('p',item.body));nodes.set(item.id,entry);entry.append(button('Reply',()=>{if(requireLogin()&&!entry.querySelector('form'))composer(item.id,entry)}))}for(const item of items)(nodes.get(item.parent)||list).append(nodes.get(item.id));composer(null,comments)}
  function composer(parent,host){const f=el('form','','community-reply-form'),t=el('textarea');t.placeholder='Write a reply…';t.required=true;t.maxLength=10000;t.setAttribute('aria-label','Reply');const submit=el('button','Reply','primary');submit.type='submit';f.append(t,submit);host.append(f);f.onsubmit=async e=>{e.preventDefault();if(!requireLogin()||!t.value.trim())return;submit.disabled=true;try{const items=await send('comments',{post:r.id,parent,body:t.value.trim()});r.comments=items.length;toggle.textContent='Comments · '+r.comments;drawComments(items)}catch(e){showNotice(e.message)}finally{submit.disabled=false}};if(parent)t.focus()}
  const votes=el('div','','community-votes');votes.append(up,score,down);actions.append(votes,toggle,save);c.append(actions,comments);paint();return c;
 }
 function render(){const visible=rows.filter(r=>(!filter.value||r.category===filter.value)&&(r.title+' '+r.body+' '+r.category).toLowerCase().includes(search.value.toLowerCase()));const ids=new Set(visible.map(r=>r.id));for(const [id,node] of cards)if(!ids.has(id))node.remove();feed.querySelector('.community-empty')?.remove();let cursor=feed.firstChild;for(const r of visible){if(!cards.has(r.id))cards.set(r.id,makeCard(r));const node=cards.get(r.id);if(node!==cursor)feed.insertBefore(node,cursor);cursor=node.nextSibling}if(!visible.length)feed.append(el('p','No discussions match. Start a conversation.','community-empty muted'))}
 async function load(){feed.setAttribute('aria-busy','true');try{rows=await api('upgrade/community');render()}catch(e){feed.append(button('Retry loading discussions',load));showNotice(e.message)}finally{feed.removeAttribute('aria-busy')}}
 form.onsubmit=async e=>{e.preventDefault();if(!requireLogin()||!title.value.trim()||!body.value.trim())return;publish.disabled=true;status.textContent='Publishing…';try{const fresh=await send('community',{title:title.value.trim(),body:body.value.trim(),category:cat.value});const known=new Map(rows.map(r=>[r.id,r]));rows=fresh.map(r=>known.get(r.id)||r);title.value=body.value='';search.value=filter.value='';render();form.hidden=true;status.textContent='';showNotice('Discussion published')}catch(e){status.textContent=e.message}finally{publish.disabled=false}};
 search.oninput=render;filter.onchange=render;await load();
 };
}
if(developer){const arenaLink=document.createElement('a');arenaLink.href='/arena/';arenaLink.textContent='Contest standings & integrity';arenaLink.style.cssText='position:fixed;bottom:12px;right:12px;z-index:20;padding:8px;background:#243447;color:white;border-radius:8px';document.querySelector<HTMLElement>('header').append(arenaLink);arenaLink.style.cssText='';}

if(!developer){
 const side=document.querySelector<HTMLElement>('#dashboard aside'), menu=document.querySelector<HTMLElement>('.account-popover');

 const home=$('home').onclick;$('home').onclick=()=>{activeContest=null;home();};
 const oldOpen=open;open=function(p,options){if(activeContest&&!contestOpening)activeContest=null;return oldOpen(p,options);};
 for(const b of side.querySelectorAll('button'))b.addEventListener('click',()=>{for(const x of side.querySelectorAll('button'))x.classList.toggle('selected-nav',x===b);});
}

// V18 catalog and workspace enhancements.
if(!developer){
 const toolbar=document.querySelector<HTMLElement>('.coding .toolbar');toolbar.append(button('Format',async()=>{const action=editor.getAction?.('editor.action.formatDocument');if(action&&action.isSupported())await action.run();else showNotice('Formatter unavailable for this language')}),button('Compare last',async()=>{try{const rows=await api('v18/submissions');const last=rows.find(r=>r.problem===current?.id&&r.language===$('lang').value);if(!last)return showNotice('No previous submission');const dialog=el('dialog');const a=el('pre',last.code),b=el('pre',editor.getValue());const grid=el('div','','compare18');grid.append(a,b);dialog.append(el('h2','Previous / current'),grid,button('Close',()=>dialog.close()));document.body.append(dialog);dialog.addEventListener('close',()=>dialog.remove());dialog.showModal()}catch(e){showNotice(e.message)}}));
 $('subTab').onclick=async()=>{const q=current.id;try{const rows=await api('v18/submissions');if(current?.id!==q||routeTab!=='submissions'||$('workspace').hidden)return;const host=$('problemText');host.replaceChildren();for(const r of rows.filter(x=>x.problem===q)){const d=el('details');d.append(el('summary',`${new Date(r.created*1000).toLocaleString()} · ${r.language} · ${r.status}`),el('pre',r.code),el('p',`${(r.results||[]).filter(x=>x.status==='accepted').length}/${(r.results||[]).length} passed`),button('Restore code',()=>{const opt=[...$('lang').options].find(o=>o.value===r.language&&!o.disabled);if(!opt)return showNotice('Language unavailable');$('lang').value=r.language;loadCode();editor.setValue(r.code)}));host.append(d)}if(!host.children.length)host.append(el('p','No submissions yet.'))}catch(e){showNotice(e.message)}};
 const hints=button('Hints',()=>{const h=current?.hints||[];const host=$('problemText');host.replaceChildren(el('h3','Hints'));if(!h.length)return host.append(el('p','No authored hints available.'));let i=0;const next=button('Reveal next hint',()=>{host.insertBefore(el('p',h[i++]),next);if(i===h.length)next.remove()});host.append(next)});document.querySelector<HTMLElement>('.description .toolbar').append(hints,button('Similar',()=>{const host=$('problemText');host.replaceChildren(el('h3','Related problems'));for(const p of problems.filter(p=>p.id!==current.id&&p.topics.some(t=>current.topics.includes(t))))host.append(button(p.title,()=>open(p)))}));
}

// V21 persistent practice dashboard and submission analytics.
if(!developer){
 const side=document.querySelector<HTMLElement>('#dashboard aside');
 
 document.querySelector<HTMLElement>('.catalog .toolbar').append(button('Random problem',async()=>{try{const q=new URLSearchParams({query:$('search').value,difficulty:$('filter').value,topic:$('topic')?.value||''});const r=await api('v21/random?'+q);const p=catalogIndex.get(r?.id);if(p)open(p);else showNotice('No matching problems')}catch(e){showNotice(e.message)}}));
}

// One account-scoped data source for all four activity destinations.
if (!developer) {
 const side=document.querySelector<HTMLElement>('#dashboard aside'), area=document.querySelector<HTMLElement>('.dedicated-content');
 const names=['My submissions','Progress'];

 let revision=0;
 const previousShow=show;show=function(id){revision++;previousShow(id)};
 const titleFor=r=>catalogIndex.get(r.problem)?.title||r.problem;
 const dateFor=r=>new Date(r.created*1000).toLocaleString();
 function table(rows){const t=el('table','','dash-table'),head=el('tr');for(const h of ['Problem','Language','Verdict','Submitted','Elapsed'])head.append(el('th',h));t.append(head);for(const r of rows){const tr=el('tr'),td=el('td');const p=catalogIndex.get(r.problem);td.append(button(titleFor(r),()=>{if(p)open(p)}));const ms=r.results?.length?r.results.reduce((n,c)=>n+(c.elapsed_ms||0),0):null;tr.append(td,el('td',r.language),el('td',r.status),el('td',dateFor(r)),el('td',ms===null?'Unavailable':ms+' ms'));t.append(tr)}return t}
 async function draw(name){show('dashboard');const rev=++revision;document.querySelector<HTMLElement>('#dashboard .catalog').hidden=true;area.hidden=false;area.replaceChildren(el('h1',name),el('p','Loading account records…'));try{await syncHistory();if(rev!==revision||area.hidden||$('dashboard').hidden)return;const rows=history.filter(r=>!['queued','running'].includes(r.status)), accepted=rows.filter(r=>r.status==='accepted'), solved=new Set(accepted.map(r=>r.problem));area.replaceChildren(el('h1',name));const stats=el('div','','stats');for(const t of [solved.size+' solved',rows.length+' submissions',rows.length?(100*accepted.length/rows.length).toFixed(1)+'% accepted':'No attempts yet'])stats.append(el('div',t));area.append(stats);
 if(name==='Progress'||name==='Practice analytics'){const days={};for(const r of rows){const d=new Date(r.created*1000).toISOString().slice(0,10);days[d]=(days[d]||0)+1}let day=new Date();if(!days[day.toISOString().slice(0,10)])day.setUTCDate(day.getUTCDate()-1);let streak=0;while(days[day.toISOString().slice(0,10)]){streak++;day.setUTCDate(day.getUTCDate()-1)}area.append(el('h2','Activity · '+streak+' day streak'));const heat=el('div','','heatmap');for(let i=363;i>=0;i--){const d=new Date(Date.now()-i*86400000).toISOString().slice(0,10),cell=el('span');cell.dataset.level=Math.min(4,days[d]||0);cell.title=d+' · '+(days[d]||0);heat.append(cell)}area.append(heat,el('h2','Difficulty'));for(const d of ['Easy','Medium','Hard']){const group=problems.filter(p=>p.difficulty===d);area.append(el('p',d+': '+group.filter(p=>solved.has(p.id)).length+'/'+group.length))}area.append(el('h2','Topic mastery'));for(const t of [...new Set(problems.flatMap(p=>p.topics||[]))].sort()){const group=problems.filter(p=>p.topics.includes(t));area.append(el('p',t+': '+group.filter(p=>solved.has(p.id)).length+'/'+group.length))}}
 if(name==='Submission analytics'){const lang=el('select'),verdict=el('select'),out=el('div');for(const [select,values,label] of [[lang,rows.map(r=>r.language),'All languages'],[verdict,rows.map(r=>r.status),'All verdicts']]){select.add(new Option(label,''));for(const v of new Set<string>(values))select.add(new Option(v,v))}const update=()=>{const filtered=rows.filter(r=>(!lang.value||r.language===lang.value)&&(!verdict.value||r.status===verdict.value));const times=filtered.filter(r=>r.status==='accepted'&&r.results?.length).map(r=>r.results.reduce((n,c)=>n+(c.elapsed_ms||0),0)).sort((a,b)=>a-b);const median=times.length?(times[Math.floor((times.length-1)/2)]+times[Math.floor(times.length/2)])/2:null;out.replaceChildren(el('p','Median accepted case elapsed total: '+(median===null?'Unavailable':median+' ms')),el('p','Memory: not measured by WASM backend'),table(filtered));};lang.onchange=verdict.onchange=update;area.append(lang,verdict,out);update()}else{area.append(el('h2','Submission history'),table(rows));if(!rows.length)area.append(el('p','No completed submissions yet.'))}
 }catch(e){if(rev===revision)area.replaceChildren(el('h1',name),el('p',e.message),button('Retry',()=>draw(name)))}}
 for(const b of [...side.querySelectorAll('button'),...document.querySelectorAll<HTMLButtonElement>('.account-popover button')])if(names.includes(b.textContent)){const name=b.textContent;b.onclick=()=>draw(name)}
}

// Unified contest navigation, using authenticated contest registration API.
if(!developer){
 const postContest=(path,data)=>api('contest23/'+path,{method:'POST',body:JSON.stringify(data)});
 const area=document.querySelector<HTMLElement>('.dedicated-content');
 let round=null, clockOffset=0, detailTimer=null;
 const bar=el('div','','round-bar');bar.hidden=true;$('workspace').before(bar);
 function tick(){if(!round||contestHost.hidden)return;const seconds=Math.max(0,Math.ceil(round.start+round.duration-Date.now()/1000-clockOffset));if(contestClock)contestClock.textContent=seconds?Math.floor(seconds/3600)+':'+String(Math.floor(seconds/60)%60).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0'):'Contest ended';if(contestSubmit)contestSubmit.disabled=contestBusy||!seconds;if(contestRun)contestRun.disabled=contestBusy||!seconds;}
 setInterval(tick,500);
 setInterval(async()=>{if(!round||contestHost.hidden)return;try{const fresh=(await api('contest23/list')).find(x=>x.id===round?.id);if(fresh)clockOffset=fresh.server_time-Date.now()/1000}catch{}},10000);
 function screen(title){clearInterval(detailTimer);round=null;bar.hidden=true;show('dashboard');document.querySelector<HTMLElement>('#dashboard aside').hidden=true;document.querySelector<HTMLElement>('#dashboard .catalog').hidden=true;area.hidden=false;area.replaceChildren(el('h1',title));return area;}
 async function standings(r,host){try{const data=await api('contest23/standings/'+encodeURIComponent(r.id));const t=el('table');const h=el('tr');for(const x of ['Rank','User','Solved','Penalty'])h.append(el('th',x));t.append(h);for(const [i,x] of (data.standings||[]).entries()){const tr=el('tr');for(const v of [i+1,x.name,x.solved,x.penalty]){const td=el('td');if(v===x.name)td.append(publicUser(x.name));else td.textContent=String(v);tr.append(td)}t.append(tr)}host.replaceChildren(t);if(!(data.standings||[]).length)host.append(el('p','No standings yet.'));}catch(e){host.textContent=e.message}}
 const contestHost=el('main','','contest-workspace');contestHost.hidden=true;$('workspace').after(contestHost);
 let contestEditor=null, contestBusy=false, contestSubmit=null, contestRun=null, contestClock=null;
 async function workspace(r,p){
  if(contestBusy||busy)return;invalidateProblemOpen();const revision=openRevision;try{p=await problemDetail(p)}catch(e){showNotice(e.message);return}if(revision!==openRevision||contestBusy||busy)return;
  show('dashboard');$('dashboard').hidden=true;contestHost.hidden=false;round=r;activeContest=r.id;
  contestHost.replaceChildren();const head=el('div','','contest-head');contestClock=el('strong','','round-clock');head.append(button('← Contest',()=>detail(r)),el('strong',r.title),contestClock);
  for(const [i,id] of r.problems.entries()){const q=catalogIndex.get(id);if(q){const b=button(String.fromCharCode(65+i),()=>workspace(r,q));b.classList.toggle('chosen',id===p.id);head.append(b)}}
  const left=el('section','','contest-pane'),right=el('section','','contest-pane');left.append(el('h2',String.fromCharCode(65+r.problems.indexOf(p.id))+'. '+p.title),el('p',p.difficulty),el('div',p.description,'contest-description'));
  const lang=el('select');for(const o of $('lang').options){if(p.languages?.length?p.languages.includes(o.value):p.mode==='function'?['python','javascript','typescript','c','cpp','java','rust','go'].includes(o.value):!['sql','shell'].includes(o.value))if(!runnable||runnable.includes(o.value))lang.add(new Option(o.value,o.value))}lang.value=read('contest-language:'+r.id,'python');if(!lang.value)lang.selectedIndex=0;
  const tools=el('div','','contest-tools'),host=el('div','','contest-editor'),tests=el('div','','contest-tests'),input=el('textarea'),expected=el('pre'),result=el('pre');let customCase=false;
  const key=()=>`contest-draft:${r.id}:${p.id}:${lang.value}`;
  if(contestEditor){contestEditor.active?.dispose();contestEditor.generation++}const ed=contestEditor=new EditorManager(host);ed.theme(document.body.classList.contains('light')?'vs':'vs-dark');let loading=false;
  const load=()=>{loading=true;ed.language(lang.value==='c'?'cpp':lang.value);ed.setValue(read(key(),p.starter?.[lang.value]||functionStarter(p,lang.value)));loading=false};ed.onDidChangeModelContent(()=>{if(!loading)store(key(),ed.getValue())});lang.onchange=()=>{store('contest-language:'+r.id,lang.value);load()};load();ed.switchTo('monaco');
  const casesBar=el('div','','contest-tools');for(const [i,c] of (p.cases||[]).entries())casesBar.append(button('Case '+(i+1),()=>{customCase=false;input.value=c.input;input.readOnly=true;expected.textContent='Expected: '+c.output}));casesBar.append(button('Custom',()=>{customCase=true;input.readOnly=false;input.value='';expected.textContent=''}));casesBar.firstChild?.click();
  const run=async submit=>{if(contestBusy||Date.now()/1000+clockOffset>=r.start+r.duration)return;contestBusy=true;contestRun.disabled=contestSubmit.disabled=true;lang.disabled=true;result.textContent='Running…';try{const j=await api(submit?'submit':'run',{method:'POST',headers:submit&&globalThis.crypto?.randomUUID?{'Idempotency-Key':crypto.randomUUID()}:{},body:JSON.stringify({problem_id:p.id,language:lang.value,code:ed.getValue(),contest:r.id,stdin:input.value,custom:customCase})});for(let i=0;i<900;i++){const v=await api(`check/${j.id}/${j.token}`);result.textContent=v.status+(v.results?'\n'+v.results.map((c,i)=>`Case ${i+1}: ${c.status}${c.hidden?'':` · ${c.output??''}`}`).join('\n'):'');if(!['queued','running'].includes(v.status))return;await new Promise(resolve=>setTimeout(resolve,Math.min(1000,150+i*100)))}throw Error('Polling timed out')}catch(e){result.textContent=e.message}finally{contestBusy=false;lang.disabled=false;tick()}};
  contestRun=button('▶ Run',()=>run(false));contestSubmit=button('Submit',()=>run(true));contestSubmit.className='primary';tools.append(lang,contestRun,contestSubmit);tests.append(el('strong','Test cases'),casesBar,input,expected,result);right.append(tools,host,tests);const grid=el('div','','contest-grid');grid.append(left,right);contestHost.append(head,grid);ed.layout();tick();
 }
 const priorShow=show;show=function(id){clearInterval(detailTimer);contestHost.hidden=true;round=null;activeContest=null;bar.hidden=true;priorShow(id);};
 async function detail(r){const a=screen(r.title);clockOffset=r.server_time-Date.now()/1000;const timer=el("strong");a.append(timer);a.append(button('← All contests',()=>$('contestNav').click()),el('p',new Date(r.start*1000).toLocaleString()+' · '+r.duration/60+' minutes · '+r.phase));if(!r.joined)a.append(button('Register',async()=>{try{await postContest('join',{id:r.id,invite:r.private?prompt('Invitation code')||'':''});const rows=await api('contest23/list');detail(rows.find(x=>x.id===r.id)||r)}catch(e){showNotice(e.message)}}));else a.append(el('p','Registered'));const qbox=el('section','','dash-card');qbox.append(el('h2','Problems'));if(r.phase==='upcoming')qbox.append(el('p','Problems unlock at contest start.'),el('span',''));else for(const [i,id] of r.problems.entries()){const q=catalogIndex.get(id);if(q)qbox.append(button(String.fromCharCode(65+i)+'. '+q.title+' · '+q.difficulty,()=>{if(r.phase==='live'&&r.joined)workspace(r,q);else if(r.phase==='finished'){activeContest=null;open(q)}else showNotice('Register first')}))}a.append(qbox);const board=el('section','','dash-card'),out=el('div');board.append(el('h2','Standings'),out);const submissions=el('section','','dash-card'), subout=el('div');submissions.append(el('h2','Submissions'),subout);a.append(board,submissions);const tabs=el('div','','toolbar');for(const [label,panel] of [['Problems',qbox],['Rankings',board],['Submissions',submissions]])tabs.append(button(label,()=>{for(const x of [qbox,board,submissions])x.hidden=x!==panel}));a.insertBefore(tabs,qbox);board.hidden=submissions.hidden=true;
 const refresh=async()=>{if(!a.contains(timer)||a.hidden||$('dashboard').hidden){clearInterval(detailTimer);return}try{const fresh=(await api('contest23/list')).find(x=>x.id===r.id);if(fresh){clockOffset=fresh.server_time-Date.now()/1000;r.server_time=fresh.server_time;if(fresh.phase!==r.phase){detail(fresh);return}}await standings(r,out);if(r.joined){const rows=await api('contest23/submissions/'+encodeURIComponent(r.id));subout.replaceChildren(...rows.map(x=>el('p',`${x.problem} · ${x.language} · ${x.status} · ${new Date(x.created*1000).toLocaleTimeString()}`)));if(!rows.length)subout.append(el('p','No submissions yet.'))}}catch(e){subout.textContent=e.message}};
 const updateClock=()=>{const end=r.phase==='upcoming'?r.start:r.start+r.duration;const sec=Math.max(0,Math.ceil(end-Date.now()/1000-clockOffset));timer.textContent=(r.phase==='upcoming'?'Starts in: ':'Remaining: ')+Math.floor(sec/3600)+':'+String(Math.floor(sec/60)%60).padStart(2,'0')+':'+String(sec%60).padStart(2,'0')};updateClock();let ticks=0;detailTimer=setInterval(()=>{updateClock();if(++ticks%5===0)refresh()},1000);await refresh();}
 $('contestNav').onclick=async()=>{const a=screen('Contests'),hub=el('div','','contest-hub');a.append(hub);const intro=el('section','','hub-hero');intro.append(el('small','HIGHH ARENA'),el('h2','Compete. Improve. Repeat.'),el('p','Join scheduled rounds, solve challenges and review past competitions.'));hub.append(intro);const status=el('p','Loading contests…');status.setAttribute('role','status');hub.append(status);try{const rows=await api('contest23/list');if(!hub.isConnected)return;status.remove();const tools=el('div','','hub-tools'),search=el('input'),filter=el('select'),list=el('div','','hub-contest-list');search.placeholder='Search contests';search.setAttribute('aria-label','Search contests');filter.setAttribute('aria-label','Contest status');for(const [v,t] of [['all','All contests'],['live','Live'],['upcoming','Upcoming'],['finished','Past contests']])filter.add(new Option(t,v));tools.append(search,filter);hub.append(tools,list);function draw(){list.replaceChildren();for(const [phase,label] of [['live','Live now'],['upcoming','Upcoming contests'],['finished','Past contests']]){if(filter.value!=='all'&&filter.value!==phase)continue;const matches=rows.filter(r=>r.phase===phase&&r.title.toLowerCase().includes(search.value.toLowerCase())).sort((x,y)=>phase==='finished'?y.start-x.start:x.start-y.start);const group=el('section','','hub-contest-group');group.append(el('h2',label+' ('+matches.length+')'));if(!matches.length)group.append(el('p','No matching contests.','hub-meta'));for(const r of matches){const c=el('article','','dash-card hub-contest-card'),info=el('div');info.append(el('small',phase==='live'?'LIVE':phase==='upcoming'?'UPCOMING':'FINISHED','hub-phase '+phase),el('h3',r.title),el('p',new Date(r.start*1000).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})+' · '+Math.round(r.duration/60)+' min'+(r.joined?' · Registered':''),'hub-meta'));const action=button(phase==='finished'?'View results':phase==='live'?'Open contest':'View contest',()=>detail(r));action.className='hub-action';c.append(info,action);group.append(c)}list.append(group)}}search.oninput=filter.onchange=draw;draw()}catch(e){status.textContent='Unable to load contests: '+e.message;hub.append(button('Retry',()=>$('contestNav').click()))}};
}

// Public profiles and private friendship management.
const publicHandle=createHandleLookup(names=>api('social/handles?'+new URLSearchParams({names:names.join(',')})));
function publicUser(name){const a=el('a',name,'social-user');a.href='/?profile='+encodeURIComponent(name);publicHandle(name).then(handle=>{a.textContent=handle||name});a.onclick=e=>{if(e.metaKey||e.ctrlKey)return;e.preventDefault();window.history.pushState({},'',a.href);showPublicProfile(name)};return a}
function socialScreen(title){show('dashboard');document.querySelector<HTMLElement>('#dashboard aside').hidden=true;document.querySelector<HTMLElement>('#dashboard .catalog').hidden=true;const a=document.querySelector<HTMLElement>('.dedicated-content');a.hidden=false;a.classList.remove('community-page','profile-page');a.replaceChildren(el('h1',title));document.querySelectorAll('.selected-nav').forEach(n=>n.classList.remove('selected-nav'));if(title==='Discuss')$('discussNav').classList.add('selected-nav');return a}
async function showPublicProfile(name){const a=socialScreen(name);a.classList.add('profile-page');try{const r=await api('social/profile/'+encodeURIComponent(name));if(a.querySelector<HTMLElement>('h1')?.textContent!==name)return;name=r.name;const heading=a.querySelector<HTMLElement>('h1');heading.textContent=r.display_name||name;const identity=el('div','','toolbar');if(r.avatar){const img=el('img');img.src=r.avatar;img.alt='Profile picture';img.referrerPolicy='no-referrer';img.width=64;img.height=64;img.style.borderRadius='50%';identity.append(img)}identity.append(el('span','@'+(r.handle||name)));if(r.bio)identity.append(el('p',r.bio));a.append(identity);import('./xp-ui.js').then(m=>{if(a.isConnected&&a.querySelector<HTMLElement>('h1')===heading&&heading.textContent===(r.display_name||name))m.mountProfile(a,name,identity)}).catch(()=>{});const stats=el('div','','social-stats');for(const [label,value] of [['Solved',r.solved],['Submissions',r.submissions],['Acceptance',r.acceptance+'%'],['Current streak',r.streak+(r.streak===1?' day':' days')],['Longest streak',r.longest+(r.longest===1?' day':' days')],['Contest rating',r.rating??'Unrated']]){const c=el('section','','dash-card');c.append(el('h2',String(value)),el('p',label));stats.append(c)}a.append(stats);appendRating(a,r);a.append(el('h2','Activity · 365 days'));const heat=el('div','','social-heat');for(let i=364;i>=0;i--){const d=new Date(Date.now()-i*86400000).toISOString().slice(0,10),n=r.heatmap[d]||0;const cell=el('span','','heat-'+Math.min(4,n));cell.title=d+': '+n+' submissions';cell.setAttribute('aria-label',cell.title);heat.append(cell)}const activity=el('section','','dash-card profile-activity');activity.append(heat);a.append(activity);const badges=el('div','','toolbar');for(const b of r.badges)badges.append(el('span',b,'social-badge'));if(r.badges.length)a.append(el('h2','Achievements'),badges);const me=read('v5-session',null)?.name;if(me&&me!==name){const friends=await api('social/friends');const f=friends.find(x=>x.name===name);const action=!f?'request':f.state==='accepted'?'remove':f.incoming?'accept':'remove';a.append(button(!f?'Add friend':f.state==='accepted'?'Remove friend':f.incoming?'Accept request':'Cancel request',async()=>{try{await api('social/'+action,{method:'POST',body:JSON.stringify({name})});showPublicProfile(name)}catch(e){showNotice(e.message)}}))}if(me)a.append(button('Friends',showFriends))}catch(e){a.append(el('p',e.message))}}
async function showFriends(){const a=socialScreen('Friends');const search=el('input');search.placeholder='Username';a.append(search,button('Find user',()=>showPublicProfile(search.value.trim().toLowerCase())));try{const rows=await api('social/friends');for(const r of rows){const line=el('div','','dash-card');line.append(publicUser(r.name),el('p',r.state==='accepted'?'Friend':r.incoming?'Incoming request':'Request sent'));for(const action of r.state==='pending'&&r.incoming?['accept','remove']:['remove'])line.append(button(action==='accept'?'Accept':r.state==='accepted'?'Remove':'Decline / cancel',async()=>{try{await api('social/'+action,{method:'POST',body:JSON.stringify({name:r.name})});showFriends()}catch(e){showNotice(e.message)}}));a.append(line)}if(!rows.length)a.append(el('p','No friends or requests yet.'));a.append(el('h2','Friends leaderboard'));for(const [i,r] of (await api('social/leaderboard')).entries()){const line=el('div','','dash-card');line.append(el('span',`${i+1}. `),publicUser(r.name),el('span',` · ${r.solved} solved`));a.append(line)}}catch(e){a.append(el('p',e.message))}}
if(!developer){$('rankNav').onclick=async()=>{const a=socialScreen('Rankings');a.append(button('Friends leaderboard',showFriends));try{for(const [i,r] of (await api('platform/leaderboard')).entries()){const line=el('div','','dash-card');line.append(el('span',`${i+1}. `),publicUser(r.name),el('span',` · ${r.solved} solved`));a.append(line)}}catch(e){a.append(el('p',e.message))}};for(const b of document.querySelectorAll<HTMLButtonElement>('.account-popover button'))if(b.textContent==='Profile')b.onclick=()=>showPublicProfile(read('v5-session',null)?.name||'');const menu=document.querySelector<HTMLElement>('.account-popover');if(menu)menu.append(button('Friends',showFriends));const route=()=>{const n=new URLSearchParams(location.search).get('profile');if(n)showPublicProfile(n)};window.addEventListener('popstate',()=>{if(routeReady)return; /* Final workspace router owns Back/Forward after initialization. */ if(new URLSearchParams(location.search).has('profile'))route();else $('home').click()});for(const id of ['home','learnNav','contestNav','rankNav','discussNav'])$(id).addEventListener('click',()=>{if(new URLSearchParams(location.search).has('profile'))window.history.replaceState({},'',location.pathname)});route()}

// Final catalog controller: one filter predicate and one navigation surface.
if(!developer){
 const catalog=document.querySelector<HTMLElement>('#dashboard .catalog'), toolbar=catalog.querySelector<HTMLElement>('.toolbar');
 const status=el('select'), rating=el('select');
 for(const [v,n] of [['','All statuses'],['solved','Solved'],['attempted','Attempted'],['unsolved','Not attempted']])status.add(new Option(n,v));
 for(const [v,n] of [['','All ratings'],['0:1199','Below 1200'],['1200:1599','1200–1599'],['1600:1999','1600–1999'],['2000:99999','2000+']])rating.add(new Option(n,v));
 status.setAttribute('aria-label','Problem status');rating.setAttribute('aria-label','Problem rating');
 toolbar.append(status,rating);
 const ids=['categoryFilter','search','topic','filter'];
 // HIGHH_PAGINATION_V1
 let page=1, pageSize=100, filterKey=null;
 const pager=el('nav'); pager.setAttribute('aria-label','Problem pages');
 pager.style.cssText='display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px;padding:20px 0';
 catalog.querySelector<HTMLElement>('table').after(pager);
 const size=el('select'); size.setAttribute('aria-label','Questions per page');
 for(const n of [25,50,100,200])size.add(new Option(n+' / page',String(n)));
 size.value='100'; size.onchange=()=>{pageSize=Number(size.value);page=1;render()};
 function paginate(all){
   const key=JSON.stringify([ ...ids.map(id=>$(id).value),status.value,rating.value,reviewOnly]);
   if(key!==filterKey){page=1;filterKey=key}
   const total=all.length, pages=Math.max(1,Math.ceil(total/pageSize));
   page=Math.min(Math.max(1,page),pages);
   const start=(page-1)*pageSize;
   pager.replaceChildren(el('span',`Showing ${total?start+1:0}–${Math.min(start+pageSize,total)} of ${total} problems`),size);
   function go(n){page=n;render();toolbar.scrollIntoView({block:'start',behavior:'smooth'})}
   function add(label,n,disabled=false,active=false){const b=button(label,()=>go(n));b.disabled=disabled;if(active){b.setAttribute('aria-current','page');b.style.cssText='background:#0f766e;color:white'}pager.append(b)}
   add('Previous',page-1,page===1);
   let last=0;
   for(const n of [...new Set([1,pages,...Array.from({length:5},(_,i)=>page+i-2)].filter(n=>n>=1&&n<=pages))].sort((a,b)=>a-b)){if(n-last>1)pager.append(el('span','…'));add(String(n),n,false,n===page);last=n}
   add('Next',page+1,page===pages);
   return all.slice(start,start+pageSize);
 }

 let matchCache=null;
 function matching(){
   const filters={category:$('categoryFilter').value,topic:$('topic').value,difficulty:$('filter').value,status:status.value,rating:rating.value,query:$('search').value,reviewOnly};
   const key=JSON.stringify(filters);
   if(matchCache?.index===catalogIndex&&matchCache.progress===progressIndex&&matchCache.key===key)return matchCache.rows;
   const rows=catalogIndex.match(filters,progressIndex);
   matchCache={index:catalogIndex,progress:progressIndex,key,rows};
   return rows;
 }
 let renderedRows=null, renderedProgress=null;
 render=function(){
   const solved=progressIndex.solved;
   const stats=[catalogLoaded?`${problems.length} problems${catalogComplete?'':' · loading more…'}`:'Loading problems…',`${solved.size} solved`,`${progressIndex.count} submissions`];
   if([...$('stats').children].map(n=>n.textContent).join('|')!==stats.join('|'))$('stats').replaceChildren(...stats.map(x=>el('div',x)));
   const rows=paginate(matching());
   const unchanged=renderedRows&&renderedRows.length===rows.length&&rows.every((p,i)=>p===renderedRows[i])&&renderedProgress===progressIndex&&rows.length>0;
   if(!unchanged){
   const fragment=document.createDocumentFragment();
   for(const p of rows){const tr=el('tr'),name=el('td');name.append(button((solved.has(p.id)?'✓ ':'')+(catalogIndex.position(p.id)+1)+'. '+p.title,()=>open(p)));tr.append(name,el('td',p.difficulty,p.difficulty),el('td',(p.topics||[]).join(', ')),el('td',String(p.rating??'—')));fragment.append(tr)}
   $('rows').replaceChildren(fragment);renderedRows=rows;renderedProgress=progressIndex;
   }
   if(!rows.length){const tr=el('tr'),td=el('td',!catalogLoaded?'Loading problems…':problems.length?'No problems match these filters.':'No problems available.');td.colSpan=4;tr.append(td);$('rows').append(tr)}for(const b of catalog.querySelectorAll('.category-chips button'))b.classList.toggle('chosen',b.textContent===($('categoryFilter').value||'All problems'));};
 let searchTimer;
 for(const id of ids){const control=$(id);control.setAttribute('aria-label',id==='filter'?'Difficulty':id==='categoryFilter'?'Category':id);control[id==='search'?'oninput':'onchange']=()=>{clearTimeout(searchTimer);if(id==='search')searchTimer=setTimeout(render,100);else render()};}
 status.onchange=rating.onchange=()=>render();
 toolbar.append(button('Reset filters',()=>{for(const id of ids)$(id).value='';status.value=rating.value='';reviewOnly=false;render()}));
 for(const b of toolbar.querySelectorAll('button'))if(b.textContent==='Random problem')b.onclick=()=>{const rows=matching();if(rows.length)open(rows[Math.floor(Math.random()*rows.length)]);else showNotice('No matching problems')};
 catalog.querySelector<HTMLElement>('thead th:last-child').textContent='Rating';
 for(const b of document.querySelectorAll('#dashboard aside button'))if(['Bookmarks','Surprise me'].includes(b.textContent))b.remove();
 for(const scope of document.querySelectorAll('header nav,#dashboard aside,.account-popover')){const seen=new Set();for(const b of scope.children){if(!b.matches('button,a'))continue;const key=b.textContent.trim();if(seen.has(key))b.remove();else seen.add(key)}}
 render();
}

// Practice hub: UTC challenges and account-specific progress from real submissions.
if(!developer){
 const side=document.querySelector<HTMLElement>('#dashboard aside');
 let practiceRevision=0;
 const hub=async(kind)=>{
  const rev=++practiceRevision;const a=socialScreen(kind);const loading=el('p','Loading practice records…');a.append(loading);
  try{
   await refresh();if(rev!==practiceRevision||a.querySelector<HTMLElement>('h1')?.textContent!==kind||a.hidden)return;
   loading.remove();
   const pool=problems.filter(p=>(p.category||'Algorithms')==='Algorithms').sort((x,y)=>x.id.localeCompare(y.id));
   const solved=new Set(history.filter(r=>r.status==='accepted').map(r=>r.problem));
   const attempts=new Map();for(const r of history){if(!['queued','running'].includes(r.status)&&!attempts.has(r.problem))attempts.set(r.problem,r);}
   const topicGroups=new Map();
   for(const p of pool)for(const t of new Set(p.topics||[])){if(!topicGroups.has(t))topicGroups.set(t,[]);topicGroups.get(t).push(p)}
   const mastery=[...topicGroups.keys()].sort().map(t=>{const list=topicGroups.get(t);return {t,list,n:list.filter(p=>solved.has(p.id)).length};});
   const cards=(list)=>{const wrap=el('div','','practice-cards');for(const p of list){const card=el('section','','dash-card');card.append(el('strong',p.title),el('p',p.difficulty+' · '+p.topics.join(', ')),button(solved.has(p.id)?'Review':'Solve',()=>open(p)));wrap.append(card)}a.append(wrap);if(!list.length)a.append(el('p','No matching practice problems.'));};
   const day=Math.floor(Date.now()/86400000);
   if(kind==='Daily challenge'||kind==='Problem of the week'){const index=kind==='Daily challenge'?day:Math.floor((day+3)/7);a.append(el('p','Rotates at midnight UTC.'));cards(pool.length?[pool[index%pool.length]]:[]);}
   else if(kind==='Personalized practice'){a.append(el('p','Prioritizes topics with the lowest solved percentage.'));cards(mastery.sort((x,y)=>x.n/x.list.length-y.n/y.list.length).flatMap(m=>m.list.filter(p=>!solved.has(p.id)).slice(0,3)).filter((p,i,all)=>all.indexOf(p)===i).slice(0,18));}
   else if(kind==='Spaced repetition'){a.append(el('p','Unsolved failed submissions become due after one day; oldest attempts first.'));cards(pool.filter(p=>!solved.has(p.id)&&attempts.has(p.id)&&Date.now()/1000-attempts.get(p.id).created>=86400).sort((x,y)=>attempts.get(x.id).created-attempts.get(y.id).created).slice(0,30));}
   else if(kind==='Topic mastery'){for(const m of mastery){const c=el('section','','dash-card'),bar=el('progress');bar.max=m.list.length;bar.value=m.n;c.append(el('strong',m.t),el('p',`${m.n}/${m.list.length} · ${Math.round(100*m.n/m.list.length)}%`),bar);a.append(c);}}
   else if(kind==='Study plans'||kind==='Company preparation'){
    const pick=el('select');const options=kind==='Study plans'?['30','60','100']:['Google','Amazon','Microsoft','Meta'];for(const v of options)pick.add(new Option(kind==='Study plans'?v+' days':v,v));a.append(pick);const start=a.children.length;
    const draw=()=>{while(a.children.length>start)a.lastChild.remove();let list=[];if(kind==='Study plans'){const groups=mastery.map(m=>m.list.slice());while(groups.some(g=>g.length)&&list.length<Number(pick.value)){for(const g of groups){const p=g.shift();if(p&&!list.includes(p)&&list.length<Number(pick.value))list.push(p);}}a.append(el('p',`${list.filter(p=>solved.has(p.id)).length}/${list.length} completed · one problem per day`));}else{const focus={Google:['Binary Search','Dynamic Programming','Hash map'],Amazon:['Arrays','Hash map','Sliding Window'],Microsoft:['Sorting','Strings','Arrays'],Meta:['Hash map','Arrays','Prefix Sum']}[pick.value];list=pool.filter(p=>p.topics.some(t=>focus.includes(t))).slice(0,40);a.append(el('p','Suggested interview-topic practice, not verified company interview questions.'));}cards(list);};pick.onchange=draw;draw();
   }
  }catch(e){loading.textContent=e.message;}
 };
 for(const name of ['Daily challenge','Problem of the week','Personalized practice','Company preparation','Study plans','Spaced repetition','Topic mastery']){const existing=[...side.querySelectorAll('button')].find(b=>b.textContent===name);if(existing)existing.onclick=()=>hub(name);else side.append(button(name,()=>hub(name)));}
}

function appendRating(a,r){
 const card=el('section','','dash-card engagement-card');card.append(el('h2','Contest rating history'),el('p',r.rating==null?'Unrated':`${r.rating} · ${r.tier}`));
 const rows=r.history||[];if(!rows.length){card.append(button('Explore contests',()=>$('contestNav').click()))}if(rows.length){const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 600 180');svg.setAttribute('role','img');svg.setAttribute('aria-label','Contest rating history');const lo=Math.min(...rows.map(x=>x.rating))-20,hi=Math.max(...rows.map(x=>x.rating))+20;const points=rows.map((x,i)=>[30+i*540/Math.max(1,rows.length-1),150-(x.rating-lo)*120/(hi-lo)]);const line=document.createElementNS(ns,'polyline');line.setAttribute('points',points.map(p=>p.join(',')).join(' '));line.setAttribute('fill','none');line.setAttribute('stroke','currentColor');line.setAttribute('stroke-width','2');svg.append(line);points.forEach(([x,y],i)=>{const dot=document.createElementNS(ns,'circle');dot.setAttribute('cx',x);dot.setAttribute('cy',y);dot.setAttribute('r','5');dot.setAttribute('fill','currentColor');const title=document.createElementNS(ns,'title');title.textContent=rows[i].contest+' · '+rows[i].rating;dot.append(title);svg.append(dot)});card.append(svg);const list=el('details');list.append(el('summary','Rating records'));for(const row of rows)list.append(el('p',`${row.contest} · ${row.rating} · ${new Date(row.created*1000).toLocaleDateString()}`));card.append(list)}a.append(card);
}
if(!developer){
 const nav=$('engagementNav');nav.remove();
 const side=document.querySelector<HTMLElement>('#dashboard aside');
 for(const b of document.querySelectorAll<HTMLButtonElement>('.account-popover button'))if(b.textContent==='Progress')b.remove();
 function practiceScreen(title){const a=socialScreen(title);side.hidden=false;return a;}
 async function monthly(){const a=practiceScreen('Monthly challenge'),loading=el('p','Loading challenge…');a.append(loading);try{const [p,qs]=await Promise.all([api('engagement/progress'),api('problem-index')]);if(!loading.isConnected||a.hidden)return;loading.remove();const card=el('section','','dash-card engagement-card');card.append(el('h2',new Date().toLocaleDateString(undefined,{month:'long',year:'numeric',timeZone:'UTC'})),el('p',`${p.completed.length} of ${p.challenge.length} completed`));const bar=el('progress');bar.max=Math.max(1,p.challenge.length);bar.value=p.completed.length;card.append(bar);const table=el('table'),head=el('tr');for(const t of ['Problem','Difficulty','Status'])head.append(el('th',t));table.append(head);const byId=new Map<string,any>(qs.map(q=>[q.id,q]));for(const id of p.challenge){const q=byId.get(id),tr=el('tr'),td=el('td');td.append(q?button(q.title,()=>open(q)):el('span','Unavailable problem'));tr.append(td,el('td',q?.difficulty||'—'),el('td',p.completed.includes(id)?'✓ Solved':'Not solved'));table.append(tr)}card.append(table);a.append(card)}catch(e){if(loading.isConnected)loading.textContent=e.message}}
 const monthlyButton=button('Monthly challenge',monthly);const daily=[...side.querySelectorAll('button')].find(b=>b.textContent==='Daily challenge');if(daily)daily.after(monthlyButton);else side.append(monthlyButton);
 async function feed(){const a=practiceScreen('Global submissions'),loading=el('p','Loading submissions…');a.append(loading);try{const [rows,qs]=await Promise.all([api('engagement/feed'),api('problem-index')]);if(!loading.isConnected||a.hidden)return;loading.remove();const table=el('table'),head=el('tr');for(const t of ['User','Problem','Language','Submitted'])head.append(el('th',t));table.append(head);const byId=new Map<string,any>(qs.map(q=>[q.id,q]));for(const x of rows){const tr=el('tr'),u=el('td'),p=el('td'),q=byId.get(x.problem);u.append(publicUser(x.name));p.append(q?button(q.title,()=>open(q)):el('span',x.problem));tr.append(u,p,el('td',x.language),el('td',new Date(x.created*1000).toLocaleString()));table.append(tr)}a.append(el('p','Recent accepted submissions'),table);if(!rows.length)a.append(el('p','No accepted submissions yet.'))}catch(e){if(loading.isConnected)loading.textContent=e.message}}
 side.append(button('Global submissions',feed));
 side.append(button('Subscription',()=>location.assign('/pricing/')));
 const notice=el('details','','account-menu notification-menu'),bell=el('summary',''),panel=el('div','','account-popover notification-panel');bell.setAttribute('aria-label','Notifications');function drawBell(count=0){const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');for(const [k,v] of Object.entries({viewBox:'0 0 24 24',width:'18',height:'18',fill:'none',stroke:'currentColor','stroke-width':'1.7','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))svg.setAttribute(k,v);const path=document.createElementNS(ns,'path');path.setAttribute('d','M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4');svg.append(path);bell.replaceChildren(svg);if(count)bell.append(el('span',String(count)));bell.setAttribute('aria-label',count?`Notifications (${count})`:'Notifications')}drawBell();notice.append(bell,panel);document.querySelector<HTMLElement>('header nav').insertBefore(notice,document.querySelector<HTMLElement>('header nav .account-menu'));
 async function updateBell(){if(!read('v5-session',null)?.token){notice.hidden=true;return}notice.hidden=false;try{const rows=await api('engagement/notifications');drawBell(rows.length);panel.replaceChildren(el('strong','Notifications'));if(!rows.length)panel.append(el('p','You’re all caught up.'));for(const n of rows){const b=button(n.message,()=>{notice.open=false;n.type==='friend'?showFriends():$('contestNav').click()});panel.append(b)}}catch(e){panel.replaceChildren(el('p','Unable to load notifications.'),button('Retry',updateBell))}}
 notice.addEventListener('toggle',()=>{if(notice.open)updateBell()});document.addEventListener('click',e=>{if(!notice.contains(e.target))notice.open=false});document.addEventListener('keydown',e=>{if(e.key==='Escape')notice.open=false});updateBell();setInterval(updateBell,60000);
 if(new URLSearchParams(location.search).has('progress')){const me=read('v5-session',null)?.name;if(me)showPublicProfile(me);else $('home').click()}
}

// Compact practice workspace. Contest workspace has its own restricted controls.
if(!developer){
 const tools=document.querySelector<HTMLElement>('#workspace .coding > .toolbar');
 const tabs=document.querySelector<HTMLElement>('#workspace .description > .toolbar');
 const find=(host,label)=>[...host.querySelectorAll('button')].find(b=>b.textContent===label);
 const more=el('details','','workspace-more'),summary=el('summary','More'),menu=el('div','','workspace-menu');more.append(summary,menu);
 for(const label of ['Code Restore','Reset Workspace','Focus','Notes','Source Upload','Compare last']){const b=find(tools,label);if(b){if(label==='Code Restore')b.textContent='Restore code';if(label==='Reset Workspace')b.textContent='Reset code';if(label==='Source Upload')b.textContent='Upload code';menu.append(b)}}
 find(tools,'Preliminary Validation')?.remove();find(tools,'Format')?.remove();
 $('submit').textContent='Submit';$('run').textContent='▶ Run';
 const upload=tools.querySelector<HTMLElement>('input[type=file]');tools.replaceChildren(...(upload?[upload]:[]),$('lang'),$('solveStart'),$('solveTime'),more,el('span','','spacer'),$('run'),$('submit'));
 const extraTabs=el('details','','workspace-more'),extraMenu=el('div','','workspace-menu');extraTabs.append(el('summary','More'),extraMenu);
 for(const label of ['Runtime Insights','Memory Insights','Solution Explorer','Hints','Similar']){const b=find(tabs,label);if(b)extraMenu.append(b)}
 find(tabs,'Complexity Insights')?.remove();tabs.append(extraTabs);
 tabs.addEventListener('click',e=>{const b=(e.target as Element).closest('button');if(!b)return;for(const x of tabs.querySelectorAll('button'))x.classList.toggle('active',x===b);extraTabs.open=false});
 menu.addEventListener('click',e=>{if((e.target as Element).closest('button'))more.open=false});
 document.addEventListener('click',e=>{for(const d of [more,extraTabs])if(!d.contains(e.target))d.open=false});
 document.addEventListener('keydown',e=>{if(e.key==='Escape')for(const d of [more,extraTabs])d.open=false});
 const originalOpen=open;open=function(p,options){if(busy)return false;const result=originalOpen(p,options);for(const b of document.querySelectorAll('header nav button'))b.classList.toggle('active',b===$('home'));return result;};
}

if(!developer&&!read('v5-session',null)?.token){const menu=document.querySelector<HTMLElement>('header nav .account-menu:not(.notification-menu) .account-popover');if(menu){menu.replaceChildren(button('Sign in',()=>location.href='/account/?mode=login'),button('Create account',()=>location.href='/account/?mode=register'));}for(const id of ['run','submit']){const b=$(id);if(b)b.onclick=()=>location.href='/account/?mode=login';}}

// Browser navigation belongs to the practice workspace; contests keep their own flow.
if(!developer){
 routeReady=true;
 for(const [tab,id] of Object.entries(problemTabs))$(id).addEventListener('click',()=>{
   if(!selectingRouteTab&&current&&!$('workspace').hidden){invalidateProblemOpen();applyProblemTab(tab,'push')}
 },true);
 window.addEventListener('popstate',()=>{
   if(parseProblemRoute(location)){restoreProblemRoute();return}
   const profile=new URLSearchParams(location.search).get('profile');
   if(profile){invalidateProblemOpen();showPublicProfile(profile);return}
   restoreProblemRoute();
 });
 if(parseProblemRoute(location))restoreProblemRoute();
}

// Analytics is optional; never block application startup.
import('./analytics-dist/analytics.js').catch(error => console.warn('Analytics unavailable', error));

// Public community has its own shareable URLs and reuses the existing discussion data.
if (!developer) $('discussNav').onclick=()=>location.assign('/community/');
