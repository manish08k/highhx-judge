import {KINDS,CATEGORIES,SLOW_MS,normalizeFilters,feedParams,emptyFeed,readPage,validIntent,requestJSON} from './community-state.js';

const $=(id:string):any=>document.getElementById(id);
const make=(tag:string,text:any='',className=''):any=>{const node=document.createElement(tag);node.textContent=text;node.className=className;return node};
const button=(label,fn,className='')=>{const b=make('button',label,className);b.type='button';b.addEventListener('click',fn);return b};
const link=(label,href,className='')=>{const a=make('a',label,className);a.href=href;return a};
const postId=location.pathname.match(/^\/community\/post\/([a-f0-9]{32})\/?$/)?.[1];
const postPath=id=>'/community/post/'+id+'/';
const profilePath=handle=>'/?profile='+encodeURIComponent(handle);
const currentPath=postId?postPath(postId):'/community/';
const loginPath='/account/?mode=login&next='+encodeURIComponent(currentPath);
const intentKey='highh-community-intent';
const readSession=()=>{try{return JSON.parse(localStorage.getItem('v5-session'))}catch{return null}};
const sessionToken=()=>readSession()?.token||'';
function uid(){
  if(typeof crypto.randomUUID==='function') return crypto.randomUUID().replaceAll('-','');
  return [...crypto.getRandomValues(new Uint8Array(16))].map(x=>x.toString(16).padStart(2,'0')).join('');
}
let me=null,authState=sessionToken()?'checking':'guest',authTask=null;
let kind='',saved=false,next=null,epoch=0,loading=false,controller=null,reportId=null,reportComment=null,createId=null;
let threadEpoch=0,threadController=null;
let displayedIds=new Set(),activeFilters=normalizeFilters(),composerInitialized=false;
const composer=$('composer'),filters=$('filters');
function say(node,message,error=false){node.textContent=message;node.classList.toggle('error',error)}
const status=(message,error=false)=>say($('status'),message,error);

function paintAuth(){
 const identity=$('identity');
 identity.textContent=me?(me.display_name||me.handle||me.name):authState==='checking'?'Checking account…':authState==='unavailable'?'Account unavailable':'Sign in';
 identity.href=me?'/account/':loginPath;
 const emptyAction=$('empty-create');if(emptyAction)emptyAction.textContent=me?'Create a post':authState==='checking'?'Checking account…':authState==='unavailable'?'Connect account':'Sign in to post';
 $('compose-trigger').textContent=me?'What are you working on?':authState==='checking'?'Checking your account…':authState==='unavailable'?'Try connecting your account':'Sign in to start a conversation';
}
function clearExpired(token){
 if(sessionToken()===token){try{localStorage.removeItem('v5-session')}catch{}}
 if(!sessionToken()){me=null;authState='guest';paintAuth()}
}
async function resolveIdentity(){
 if(authTask)return authTask;
 const token=sessionToken();
 if(!token){me=null;authState='guest';paintAuth();return}
 authState='checking';paintAuth();
 authTask=(async()=>{
  try {
   const value:any=await requestJSON('/api/platform/me',{headers:{Authorization:'Bearer '+token}});
   if(sessionToken()!==token)return;
   if(!value||!(value.name||value.handle))throw Error('Account could not be verified');
   me=value;authState='signed';
  }catch(error){
   if(sessionToken()!==token)return;
   me=null;
   if(error.status===401){clearExpired(token)}
   else authState='unavailable';
  }finally{authTask=null;paintAuth()}
 })();
 return authTask;
}
function rememberIntent(intent){
 try{
  if(intent)sessionStorage.setItem(intentKey,JSON.stringify({...intent,path:currentPath,time:Date.now()}));
  else sessionStorage.removeItem(intentKey);
 }catch{}
}
function takeIntent(){
 try{
  const value=validIntent(JSON.parse(sessionStorage.getItem(intentKey)),currentPath);
  sessionStorage.removeItem(intentKey);return value;
 }catch{return null}
}
function requireLogin(intent=null){
 if(me&&authState==='signed'&&sessionToken())return true;
 if(sessionToken()&&(authState==='checking'||authState==='unavailable')){
  status('Your account is being checked. Please try the action again when sign-in is ready.');
  if(authState==='unavailable')resolveIdentity();
  return false;
 }
 rememberIntent(intent);location.assign(loginPath);return false;
}
async function api(path,body:any=undefined,signal?:AbortSignal):Promise<any>{
 const token=sessionToken();
 try{return await requestJSON('/api/community/'+path,{method:body===undefined?'GET':'POST',headers:{...(body===undefined?{}:{'Content-Type':'application/json'}),...(token?{Authorization:'Bearer '+token}:{})},body:body===undefined?undefined:JSON.stringify(body),signal})}
 catch(error){if(error.status===401&&token)clearExpired(token);throw error}
}
function safeExternal(url){
 try{const u=new URL(url);return u.protocol==='https:'&&u.host==='github.com'&&!u.username&&!u.password?u.href:null}catch{return null}
}
function share(path){
 const url=new URL(path,location.origin).href;
 if(navigator.clipboard?.writeText){navigator.clipboard.writeText(url).then(()=>status('Link copied.')).catch(()=>window.prompt('Copy link',url))}
 else window.prompt('Copy link',url);
}
function time(value){return new Date(value*1000).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})}
function authorLine(author,created){
 const row=make('div','','meta'),avatar=make('span',(author.display||author.handle||'H').slice(0,1).toUpperCase(),'avatar');
 avatar.setAttribute('aria-hidden','true');
 const date=make('time',time(created));date.dateTime=new Date(created*1000).toISOString();
 row.append(avatar,link(author.display||author.handle,profilePath(author.handle),'author'),make('span','@'+author.handle),date);
 return row;
}
async function action(btn,fn,errorNode=null){
 if(btn.disabled)return;
 btn.disabled=true;if(errorNode)say(errorNode,'');
 try{await fn()}catch(error){const message=error.status===401?'Your session expired. Sign in again to continue.':error.message;errorNode?say(errorNode,message,true):status(message,true)}
 finally{btn.disabled=false}
}
function showReport(post,comment=null){
 if(!requireLogin())return;
 reportId=post;reportComment=comment;$('report-form').reset();say($('report-status'),'');$('report-dialog').showModal();
}
function card(p,full=false){
 const node=make('article','','post'),meta=authorLine(p.author,p.created);
 meta.append(make('span',KINDS[p.kind]||'Discussion','tag'),make('span',p.category,'tag'));
 if(['question','issue'].includes(p.kind))meta.append(make('span',p.state==='resolved'?'Resolved':'Open','tag'+(p.state==='resolved'?' resolved':'')));
 const title=make('h2');title.append(link(p.title,postPath(p.id)));node.append(meta,title,make('p',p.body,'post-body'));
 if(p.github){const url=safeExternal(p.github);if(url){const a=link(p.github.replace('https://',''),url,'external');a.target='_blank';a.rel='nofollow ugc noopener noreferrer';node.append(a)}}
 if(p.kind==='profile')node.append(link('View developer profile →',profilePath(p.author.handle)));
 if(!full&&p.body.length>=1600)node.append(link('Read full post →',postPath(p.id)));
 const controls=make('div','','actions post-actions'),score=make('span',String(p.score),'score');
 const up=button('↑',()=>vote(1)),down=button('↓',()=>vote(-1));up.setAttribute('aria-label','Upvote');down.setAttribute('aria-label','Downvote');
 const paint=()=>{score.textContent=String(p.score);up.setAttribute('aria-pressed',String(p.vote===1));down.setAttribute('aria-pressed',String(p.vote===-1))};
 let voting=false;
 async function vote(value){
  if(voting||!requireLogin())return;voting=true;up.disabled=down.disabled=true;
  try{const r=await api('vote',{post:p.id,value:p.vote===value?0:value});p.vote=r.vote;p.score=r.score;paint()}
  catch(e){status(e.message,true)}finally{voting=false;up.disabled=down.disabled=false}
 }
 const save=button(p.saved?'Saved':'Save',()=>{
  if(!requireLogin())return;
  action(save,async()=>{
   const r=await api('save',{post:p.id,saved:!p.saved});p.saved=r.saved;
   save.textContent=p.saved?'Saved':'Save';save.setAttribute('aria-pressed',String(p.saved));
   if(saved&&!p.saved&&!full){
    node.remove();displayedIds.delete(p.id);
    if(!displayedIds.size&&!next)renderEmpty(activeFilters);
   }
  })
 });
 save.setAttribute('aria-pressed',String(p.saved));
 controls.append(up,score,down,link(p.comments+(p.comments===1?' reply':' replies'),postPath(p.id)+'#replies'),save,button('Share',()=>share(postPath(p.id))),button('Report',()=>showReport(p.id)));
 if(full&&p.mine&&['question','issue'].includes(p.kind)){
  const change=button(p.state==='resolved'?'Reopen':'Mark resolved',()=>action(change,async()=>{await api('status',{post:p.id,state:p.state==='resolved'?'open':'resolved'});await loadThread()}));controls.append(change);
 }
 if(p.mine){
  const remove=button('Remove',()=>{if(confirm('Remove this post from the public community?'))action(remove,async()=>{await api('hide',{post:p.id});location.assign('/community/')})});controls.append(remove);
 }
 paint();node.append(controls);return node;
}

function updateComposerType(){
 const issue=composer.elements.kind.value==='issue';
 composer.elements.github.required=issue;
 $('github-label').textContent=issue?'GitHub issue or pull request URL':'GitHub link (optional)';
 composer.elements.github.placeholder=issue?'https://github.com/owner/repo/issues/123':'https://github.com/owner/repository';
}
function openComposer(type='discussion'){
 if(!Object.hasOwn(KINDS,type))type='discussion';
 if(!requireLogin({action:'compose',kind:type}))return;
 if(!composerInitialized){composer.reset();createId=null;$('post-category').value='General Discussions';composerInitialized=true}
 composer.hidden=false;$('compose-shortcut').hidden=true;say($('composer-status'),'');
 if(composer.elements.kind.value!==type)createId=null;
 composer.elements.kind.value=type;
 if(type==='profile'&&!composer.elements.title.value)composer.elements.title.value='Meet @'+(me.handle||me.name);
 if((type==='issue'||type==='project')&&$('post-category').value==='General Discussions'){$('post-category').value='Projects';createId=null}
 updateComposerType();
 composer.scrollIntoView({block:'nearest'});(type==='profile'?composer.elements.body:composer.elements.title).focus();
}
categoriesSetup();
function categoriesSetup(){CATEGORIES.forEach(c=>{for(const id of ['post-category','category-filter'])$(id).add(new Option(c,c))})}
$('new-post').onclick=()=>openComposer(postId?'discussion':kind||'discussion');
$('compose-trigger').onclick=()=>openComposer(kind||'discussion');
$('quick-question').onclick=()=>openComposer('question');
$('share-profile').onclick=()=>openComposer('profile');
for(const b of document.querySelectorAll<HTMLElement>('[data-compose]'))b.addEventListener('click',()=>openComposer(b.dataset.compose));
$('close-composer').onclick=()=>{composer.hidden=true;$('compose-shortcut').hidden=!!postId;$('new-post').focus()};
composer.oninput=()=>{createId=null;say($('composer-status'),'')};
composer.elements.kind.onchange=updateComposerType;
composer.onsubmit=async e=>{
 e.preventDefault();if(!requireLogin({action:'compose',kind:composer.elements.kind.value}))return;
 const submit=composer.querySelector('[type=submit]');
 await action(submit,async()=>{
  const values=Object.fromEntries(new FormData(composer));createId??=uid();say($('composer-status'),'Publishing…');
  const created=await api('post',{...values,id:createId});
  if(!/^[a-f0-9]{32}$/.test(created?.id||''))throw Error('The server returned an unexpected response. Retry the same post.');
  location.assign(postPath(created.id));
 },$('composer-status'));
};

function readFilters(){return normalizeFilters({kind,saved,category:filters.elements.category.value,state:filters.elements.state.value,q:filters.elements.q.value})}
function applyFilters(input){
 const f=normalizeFilters(input);kind=f.kind;saved=f.saved;
 filters.elements.category.value=f.category;filters.elements.state.value=f.state;filters.elements.q.value=f.q;
}
function paintFilters(f){
 for(const b of $('kinds').querySelectorAll('button'))b.setAttribute('aria-pressed',String(!f.saved&&b.dataset.kind===f.kind));
 $('saved-filter').setAttribute('aria-pressed',String(f.saved));
 $('state-filter').hidden=!!f.kind&&!['question','issue'].includes(f.kind);
 filters.elements.state.disabled=$('state-filter').hidden;
 $('reset-filters').hidden=!f.kind&&!f.saved&&!f.q&&!f.category&&!f.state;
 $('feed-heading').textContent=f.saved?'Saved posts':({question:'Questions',project:'GitHub projects',issue:'Issue solving',profile:'Developer profiles',discussion:'General discussions'}[f.kind]||'Latest discussions');
}
function syncUrl(f){
 if(postId)return;
 const q=feedParams(f).toString();
 try{history.replaceState(null,'','/community/'+(q?'?'+q:''))}catch{}
}
function resetFilters(){applyFilters({});loadFeed()}
function starterCard(title,detail,type){
 const b=button('',()=>openComposer(type),'starter-card');
 b.append(make('strong',title),make('span',detail));return b;
}
function renderEmpty(f){
 const info=emptyFeed(f),panel=make('section','','panel empty-panel'),head=make('div','','empty-header');
 head.append(make('h2',info.title),make('p',info.description));panel.append(head);
 if(info.type==='new'){
  const starters=make('div','','starter-actions');
  starters.append(starterCard('Ask a question','Get help with a coding problem.','question'),starterCard('Share a project','Show your work and GitHub repo.','project'),starterCard('Get issue help','Discuss a bug or pull request.','issue'));
  panel.append(starters);
  const actions=make('div','','actions'),create=button(me?'Create a post':authState==='checking'?'Checking account…':authState==='unavailable'?'Connect account':'Sign in to post',()=>openComposer('discussion'),'primary');create.id='empty-create';actions.append(create,link('Explore coding problems →','/problems/'));panel.append(actions);
 }else{
  const actions=make('div','','actions');actions.append(button(info.type==='saved'?'Browse all discussions':'Clear filters',resetFilters,'primary'));
  if(info.type==='filtered')actions.append(button('New post',()=>openComposer(f.kind||'discussion')));panel.append(actions);
 }
 $('feed').replaceChildren(panel);$('involved-panel').hidden=info.type==='new';
}
function loadingPanel(message){
 const panel=make('div','','panel loading-panel'),bars=make('div','','loading-spans');
 bars.setAttribute('aria-hidden','true');bars.append(make('span'),make('span'),make('span'));
 const text=make('p',message);panel.append(bars,text);return {panel,text};
}
function errorPanel(title,message,retry,requiresSignIn=false){
 const panel=make('section','','panel empty-panel error-panel'),head=make('div','','empty-header');
 head.append(make('h2',title),make('p',message));panel.append(head);
 const actions=make('div','','actions');
 if(requiresSignIn)actions.append(button('Sign in',()=>requireLogin({action:'saved'}),'primary'),button('Browse all discussions',resetFilters));
 else actions.append(button('Retry',retry,'primary'),link('Explore coding problems →','/problems/'));
 panel.append(actions);return panel;
}
async function loadFeed(append=false){
 if(postId||append&&(!next||loading))return;
 if(!append){
  controller?.abort();next=null;displayedIds.clear();
 }
 const f=append?activeFilters:readFilters();
 if(!append){activeFilters=f;applyFilters(f);paintFilters(f);syncUrl(f);$('involved-panel').hidden=false;}
 const requestedCursor=append?next:null;
 controller=new AbortController();const mine=++epoch;loading=true;$('more').disabled=true;
 $('feed').setAttribute('aria-busy','true');status('');
 let load;
 if(!append){$('more').hidden=true;load=loadingPanel('Loading discussions…');$('feed').replaceChildren(load.panel)}
 else $('more').textContent='Loading more…';
 const slow=setTimeout(()=>{
  if(mine!==epoch)return;
  const msg='Still connecting to HIGHH. The backend may be waking up.';
  if(load)load.text.textContent=msg;else status(msg);
 },SLOW_MS);
 try{
  const data=readPage(await api('feed?'+feedParams(f,requestedCursor),undefined,controller.signal));
  if(mine!==epoch)return;
  if(!append)$('feed').replaceChildren();
  for(const p of data.items as {id:string;[key:string]:any}[]){
   if(displayedIds.has(p.id))continue;
   $('feed').append(card(p));displayedIds.add(p.id);
  }
  next=data.next&&data.next!==requestedCursor?data.next:null;
  if(!displayedIds.size&&!next)renderEmpty(f);
  $('more').hidden=!next;status('');
 }catch(e){
  if(mine!==epoch||e.name==='AbortError')return;
  if(!append){
   $('feed').replaceChildren(errorPanel(e.status===401?'Sign in to view saved posts':'Could not load discussions',e.message,()=>loadFeed(),e.status===401&&f.saved));
   $('more').hidden=true;
  }else {status(e.message+' Select Load more to retry.',true);$('more').hidden=false}
 }finally{
  clearTimeout(slow);
  if(mine===epoch){loading=false;$('more').disabled=false;$('more').textContent='Load more posts';$('feed').setAttribute('aria-busy','false')}
 }
}
function selectKind(value){
 if(postId){location.assign('/community/'+(value?'?kind='+encodeURIComponent(value):''));return}
 applyFilters({kind:value});loadFeed();
}
$('kinds').addEventListener('click',e=>{const b=e.target.closest('button[data-kind]');if(b)selectKind(b.dataset.kind)});
$('saved-filter').onclick=()=>{
 if(!requireLogin({action:'saved'}))return;
 if(postId){location.assign('/community/?saved=1');return}
 applyFilters({saved:!saved});loadFeed();
};
filters.onsubmit=e=>{e.preventDefault();loadFeed()};
filters.elements.category.onchange=()=>loadFeed();
filters.elements.state.onchange=()=>loadFeed();
$('reset-filters').onclick=resetFilters;
$('refresh-feed').onclick=()=>loadFeed();
$('more').onclick=()=>loadFeed(true);

async function loadThread(focusReply=false){
 const mine=++threadEpoch;
 threadController?.abort();const ownController=new AbortController();threadController=ownController;
 $('feed-tools').hidden=true;$('compose-shortcut').hidden=true;$('back-feed').hidden=false;$('more').hidden=true;status('');
 $('feed').setAttribute('aria-busy','true');
 const progress=loadingPanel('Loading discussion…');$('feed').replaceChildren(progress.panel);
 const slow=setTimeout(()=>{if(mine===threadEpoch)progress.text.textContent='Still connecting to HIGHH…'},SLOW_MS);
 try{
  const p=await api('post/'+postId,undefined,ownController.signal);if(mine!==threadEpoch)return;
  document.title=p.title+' | HIGHH Community';
  const host=make('section','','panel replies-panel');host.id='replies';host.append(make('h2','Replies'));
  const list=make('div'),replyForm=make('form','','reply-form'),label=make('label','Write a reply'),input=make('textarea');
  input.required=true;input.maxLength=10000;input.rows=4;label.append(input);
  let parent=null,commentId=null,cursor=null,fetching=false;
  const inline=make('p','','inline-status');inline.setAttribute('role','status');
  const cancel=button('Cancel reply to comment',()=>{parent=null;label.firstChild.textContent='Write a reply';cancel.hidden=true;commentId=null});cancel.hidden=true;
  const submit=make('button','Post reply','primary');submit.type='submit';replyForm.append(label,cancel,inline,submit);
  const repliesStatus=make('p','','inline-status');repliesStatus.setAttribute('role','status');
  input.oninput=()=>{commentId=null;say(inline,'')};
  const more=button('Load more replies',()=>readReplies(!!cursor));more.hidden=true;
  host.append(list,repliesStatus,more,replyForm);
  function drawReply(c){
   const r=make('article','','reply'+(c.parent?' indented':'')+(p.accepted===c.id?' accepted':''));
   r.append(authorLine(c.author,c.created));
   if(p.accepted===c.id)r.append(make('strong','Accepted answer'));
   if(c.parent)r.append(make('span',c.reply_to?'Reply to @'+c.reply_to:'Reply to a removed or unavailable comment','muted'));
   r.append(make('p',c.body,'reply-body'));const actions=make('div','','actions');
   actions.append(button('Reply',()=>{
    if(!requireLogin({action:'reply'}))return;
    parent=c.id;commentId=null;label.firstChild.textContent='Reply to @'+c.author.handle;cancel.hidden=false;input.focus();
   }));
   if(p.mine&&['question','issue'].includes(p.kind)&&p.accepted!==c.id){
    const accept=button('Accept answer',()=>action(accept,async()=>{await api('status',{post:p.id,state:'resolved',accepted:c.id});await loadThread()}));actions.append(accept);
   }
   actions.append(button('Report',()=>showReport(p.id,c.id)));
   if(c.mine){const remove=button('Remove reply',()=>{if(confirm('Remove your reply?'))action(remove,async()=>{await api('hide-comment',{post:p.id,comment:c.id});await loadThread()})});actions.append(remove)}
   r.append(actions);return r;
  }
  async function readReplies(append=false){
   if(fetching)return;fetching=true;say(repliesStatus,'');more.disabled=true;more.textContent='Loading replies…';
   if(!append)list.replaceChildren(make('p','Loading replies…','muted'));
   const slowReplies=setTimeout(()=>{if(mine===threadEpoch&&!append)list.replaceChildren(make('p','Still loading replies…','muted'))},SLOW_MS);
   try{
    const data=readPage(await api('comments/'+postId+(append&&cursor?'?cursor='+encodeURIComponent(cursor):''),undefined,ownController.signal));if(mine!==threadEpoch)return;
    if(!append)list.replaceChildren();
    if(!data.items.length&&!append)list.append(make('p','No replies yet. Be the first to respond.','muted'));
    for(const c of data.items)list.append(drawReply(c));
    cursor=data.next;more.hidden=!cursor;
   }catch(e){
    if(mine!==threadEpoch||e.name==='AbortError')return;
    if(!append)list.replaceChildren();say(repliesStatus,e.message,true);more.hidden=false;more.textContent='Retry loading replies';
   }finally{clearTimeout(slowReplies);fetching=false;more.disabled=false;if(more.textContent==='Loading replies…')more.textContent='Load more replies'}
  }
  replyForm.onsubmit=e=>{
   e.preventDefault();if(!requireLogin({action:'reply'}))return;
   action(submit,async()=>{
    commentId??=uid();say(inline,'Publishing…');await api('comment',{post:p.id,id:commentId,parent,body:input.value});input.value='';commentId=null;parent=null;await loadThread();status('Reply published.');
   },inline);
  };
  $('feed').replaceChildren(card(p,true),host);await readReplies();
  if(mine===threadEpoch&&(location.hash==='#replies'||focusReply)){host.scrollIntoView({block:'nearest'});if(focusReply)input.focus()}
 }catch(e){
  if(mine!==threadEpoch||e.name==='AbortError')return;
  const gone=e.status===404;const panel=errorPanel(gone?'Discussion unavailable':'Could not load discussion',e.message,()=>loadThread());
  if(gone){panel.querySelector('.actions').replaceChildren(link('Back to community','/community/'))}
  $('feed').replaceChildren(panel);
 }finally{clearTimeout(slow);if(mine===threadEpoch)$('feed').setAttribute('aria-busy','false')}
}
$('cancel-report').onclick=()=>$('report-dialog').close();
$('report-form').onsubmit=e=>{
 e.preventDefault();const btn=$('report-form').querySelector('[type=submit]');
 action(btn,async()=>{await api(reportComment?'report-comment':'report',{post:reportId,comment:reportComment,reason:$('report-form').elements.reason.value});$('report-dialog').close();status('Report submitted.')},$('report-status'));
};

async function init(){
 paintAuth();
 const identity=resolveIdentity(); // Do not block the public feed on account verification.
 if(postId){loadThread()}
 else{applyFilters(Object.fromEntries(new URLSearchParams(location.search)));loadFeed()}
 await identity;
 if(me){
  // Only resume a harmless UI action, never automatically submit a post or vote.
  const intent=takeIntent();
  if(intent?.action==='compose')openComposer(intent.kind);
  if(intent?.action==='saved'){if(postId){location.assign('/community/?saved=1');return}applyFilters({saved:true});loadFeed()}
  if(intent?.action==='reply'&&postId)loadThread(true);
 }
}
init().catch(e=>status(e.message,true));
