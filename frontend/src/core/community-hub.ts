const $=(id:string):any=>document.getElementById(id);
const make=(tag:string,text:any='',className=''):any=>{const node=document.createElement(tag);node.textContent=text;node.className=className;return node};
const button=(label,fn)=>{const b=make('button',label);b.type='button';b.addEventListener('click',fn);return b};
const link=(label,href,className='')=>{const a=make('a',label,className);a.href=href;return a};
const kinds={discussion:'Discussion',question:'Question',project:'Project',issue:'GitHub issue',profile:'Profile'};
const categories=['Algorithms','Interview Experiences','Career','System Design','Projects','AI','Competitive Programming','General Discussions'];
const postId=location.pathname.match(/^\/community\/post\/([a-f0-9]{32})\/?$/)?.[1];
const postPath=id=>'/community/post/'+id+'/';
const profilePath=handle=>'/?profile='+encodeURIComponent(handle);
const currentPath=postId?postPath(postId):'/community/';
const loginPath='/account/?mode=login&next='+encodeURIComponent(currentPath);
const readSession=()=>{try{return JSON.parse(localStorage.getItem('v5-session'))}catch{return null}};
const uid=()=>crypto.randomUUID().replaceAll('-','');
let me=null,kind='',saved=false,next=null,epoch=0,loading=false,reportId=null,reportComment=null,createId=null;
const status=(message,error=false)=>{$('status').textContent=message;$('status').classList.toggle('error',error)};
const requireLogin=()=>{if(me)return true;location.assign(loginPath);return false};
async function api(path,body:any=undefined,signal?:AbortSignal):Promise<any>{
 const token=readSession()?.token;
 const r=await fetch('/api/community/'+path,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:body===undefined?undefined:JSON.stringify(body),signal});
 let data;try{data=await r.json()}catch{throw Error('Community service temporarily unavailable.')}
 if(!r.ok){const e:any=Error(data.error||'Request failed');e.status=r.status;throw e}return data;
}
function safeExternal(url){try{const u=new URL(url);return u.protocol==='https:'&&u.host==='github.com'&&!u.username&&!u.password?u.href:null}catch{return null}}
function share(path){const url=new URL(path,location.origin).href;if(navigator.clipboard?.writeText){navigator.clipboard.writeText(url).then(()=>status('Link copied.')).catch(()=>window.prompt('Copy link',url))}else window.prompt('Copy link',url)}
function time(value){return new Date(value*1000).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})}
function authorLine(author,created){const row=make('div','','meta'),avatar=make('span',(author.display||author.handle||'H').slice(0,1).toUpperCase(),'avatar');avatar.setAttribute('aria-hidden','true');row.append(avatar,link(author.display||author.handle,profilePath(author.handle),'author'),make('span','@'+author.handle),make('time',time(created)));return row}
async function action(btn,fn){btn.disabled=true;try{await fn()}catch(e){status(e.message,true)}finally{btn.disabled=false}}
function card(p,full=false){
 const node=make('article','','post'),meta=authorLine(p.author,p.created);
 meta.append(make('span',kinds[p.kind]||'Discussion','tag'),make('span',p.category,'tag'));
 if(['question','issue'].includes(p.kind))meta.append(make('span',p.state==='resolved'?'Resolved':'Open','tag'));
 const title=make('h2');title.append(link(p.title,postPath(p.id)));node.append(meta,title,make('p',p.body,'post-body'));
 if(p.github){const url=safeExternal(p.github);if(url){const a=link(p.github.replace('https://',''),url,'external');a.target='_blank';a.rel='nofollow ugc noopener noreferrer';node.append(a)}}
 if(p.kind==='profile')node.append(link('View developer profile →',profilePath(p.author.handle)));
 if(!full&&p.body.length>=1600)node.append(link('Read full post →',postPath(p.id)));
 const controls=make('div','','actions'),score=make('span',String(p.score),'score');
 const up=button('↑',()=>vote(up,1)),down=button('↓',()=>vote(down,-1));up.setAttribute('aria-label','Upvote');down.setAttribute('aria-label','Downvote');
 const paint=()=>{score.textContent=p.score;up.setAttribute('aria-pressed',String(p.vote===1));down.setAttribute('aria-pressed',String(p.vote===-1))};
 let voting=false;
 async function vote(btn,value){if(voting||!requireLogin())return;voting=true;up.disabled=down.disabled=true;try{const r=await api('vote',{post:p.id,value:p.vote===value?0:value});p.vote=r.vote;p.score=r.score;paint()}catch(e){status(e.message,true)}finally{voting=false;up.disabled=down.disabled=false}}
 const save=button(p.saved?'Saved':'Save',()=>{if(!requireLogin())return;action(save,async()=>{const r=await api('save',{post:p.id,saved:!p.saved});p.saved=r.saved;save.textContent=p.saved?'Saved':'Save';save.setAttribute('aria-pressed',String(p.saved));if(saved&&!p.saved&&!full)node.remove()})});save.setAttribute('aria-pressed',String(p.saved));
 controls.append(up,score,down,link(p.comments+' replies',postPath(p.id)+'#replies'),save,button('Share',()=>share(postPath(p.id))),button('Report',()=>{if(requireLogin()){reportId=p.id;reportComment=null;$('report-form').reset();$('report-dialog').showModal()}}));
 if(full&&p.mine&&['question','issue'].includes(p.kind)){const change=button(p.state==='resolved'?'Reopen':'Mark resolved',()=>action(change,async()=>{await api('status',{post:p.id,state:p.state==='resolved'?'open':'resolved'});await loadThread()}));controls.append(change)}
 if(p.mine){const remove=button('Remove',()=>{if(confirm('Remove this post from the public community?'))action(remove,async()=>{await api('hide',{post:p.id});location.assign('/community/')})});controls.append(remove)}
 paint();node.append(controls);return node;
}
const composer=$('composer');
function openComposer(type='discussion'){
 if(!requireLogin())return;
 if(composer.hidden){composer.reset();createId=null;$('post-category').value='General Discussions'}
 composer.hidden=false;composer.elements.kind.value=type;
 if(type==='profile'){composer.elements.title.value='Meet @'+(me.handle||me.name);composer.elements.body.focus()}else composer.elements.title.focus();
 if(type==='issue'||type==='project')$('post-category').value='Projects';
 composer.scrollIntoView({block:'nearest'});
}
categories.forEach(c=>{for(const id of ['post-category','category-filter']){$(id).add(new Option(c,c))}});
$('new-post').onclick=()=>openComposer(postId?'discussion':kind||'discussion');
$('share-profile').onclick=()=>openComposer('profile');
$('close-composer').onclick=()=>{composer.hidden=true};
composer.oninput=()=>{createId=null};
composer.onsubmit=async e=>{e.preventDefault();if(!requireLogin())return;const submit=composer.querySelector('[type=submit]');await action(submit,async()=>{const values=Object.fromEntries(new FormData(composer));createId??=uid();const created=await api('post',{...values,id:createId});location.assign(postPath(created.id))})};
let controller;
async function loadFeed(append=false){
 if(append&&(!next||loading))return;
 if(!append){controller?.abort();next=null}
 controller=new AbortController();const mine=++epoch;loading=true;$('more').disabled=true;status('Loading discussions…');
 const q=new URLSearchParams(Array.from(new FormData($('filters')), ([key,value])=>[key,String(value)]));for(const [key,value] of [...q])if(!value)q.delete(key);
 if(kind)q.set('kind',kind);if(saved)q.set('saved','1');if(append&&next)q.set('cursor',next);
 try{const data=await api('feed?'+q,undefined,controller.signal);if(mine!==epoch)return;
  if(!append)$('feed').replaceChildren();
  if(!data.items.length&&!append)$('feed').append(make('div','No posts match these filters. Start a conversation.','panel empty'));
  for(const p of data.items)$('feed').append(card(p));
  next=data.next;$('more').hidden=!next;status('');
 }catch(e){if(mine!==epoch||e.name==='AbortError')return;status(e.message+' Use Search to retry.',true)}
 finally{if(mine===epoch){loading=false;$('more').disabled=false}}
}
function selectKind(value){
 if(postId){location.assign('/community/?kind='+encodeURIComponent(value));return}
 kind=value;saved=false;$('saved-filter').setAttribute('aria-pressed','false');for(const b of $('kinds').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.kind===kind));loadFeed();
}
$('kinds').addEventListener('click',e=>{const b=e.target.closest('button[data-kind]');if(b)selectKind(b.dataset.kind)});
$('saved-filter').onclick=()=>{if(!requireLogin())return;if(postId){location.assign('/community/?saved=1');return}saved=!saved;$('saved-filter').setAttribute('aria-pressed',String(saved));loadFeed()};
$('filters').onsubmit=e=>{e.preventDefault();loadFeed()};$('more').onclick=()=>loadFeed(true);
async function loadThread(){
 $('filters').hidden=true;$('back-feed').hidden=false;$('more').hidden=true;status('Loading discussion…');
 try{const p=await api('post/'+postId);document.title=p.title+' | HIGHH Community';const host=make('section','','panel');host.id='replies';host.append(make('h2','Replies'));
  const list=make('div'),replyForm=make('form','','reply-form'),label=make('label','Write a reply'),input=make('textarea');input.required=true;input.maxLength=10000;input.rows=4;label.append(input);
  let parent=null,commentId=null,cursor=null,fetching=false;const cancel=button('Cancel reply to comment',()=>{parent=null;label.firstChild.textContent='Write a reply';cancel.hidden=true;commentId=null});cancel.hidden=true;
  const submit=make('button','Post reply','primary');submit.type='submit';replyForm.append(label,cancel,submit);
  input.oninput=()=>{commentId=null};
  const more=button('Load more replies',()=>readReplies(true));more.hidden=true;host.append(list,more,replyForm);
  function drawReply(c){const r=make('article','','reply'+(c.parent?' indented':'')+(p.accepted===c.id?' accepted':''));r.append(authorLine(c.author,c.created));if(p.accepted===c.id)r.append(make('strong','Accepted answer'));if(c.parent)r.append(make('span',c.reply_to?'Reply to @'+c.reply_to:'Reply to a removed or unavailable comment','muted'));r.append(make('p',c.body,'reply-body'));
   const actions=make('div','','actions');actions.append(button('Reply',()=>{if(!requireLogin())return;parent=c.id;commentId=null;label.firstChild.textContent='Reply to @'+c.author.handle;cancel.hidden=false;input.focus()}));
   if(p.mine&&['question','issue'].includes(p.kind)){const accept=button('Accept answer',()=>action(accept,async()=>{await api('status',{post:p.id,state:'resolved',accepted:c.id});await loadThread()}));actions.append(accept)}
   actions.append(button('Report',()=>{if(requireLogin()){reportId=p.id;reportComment=c.id;$('report-form').reset();$('report-dialog').showModal()}}));
   if(c.mine){const remove=button('Remove reply',()=>{if(confirm('Remove your reply?'))action(remove,async()=>{await api('hide-comment',{post:p.id,comment:c.id});await loadThread()})});actions.append(remove)}
   r.append(actions);return r}
  async function readReplies(append=false){if(fetching)return;fetching=true;more.disabled=true;try{const data=await api('comments/'+postId+(append&&cursor?'?cursor='+encodeURIComponent(cursor):''));if(!append)list.replaceChildren();if(!data.items.length&&!append)list.append(make('p','No replies yet.','muted'));for(const c of data.items)list.append(drawReply(c));cursor=data.next;more.hidden=!cursor}catch(e){status(e.message,true);more.hidden=false}finally{fetching=false;more.disabled=false}}
  replyForm.onsubmit=e=>{e.preventDefault();if(!requireLogin())return;action(submit,async()=>{commentId??=uid();await api('comment',{post:p.id,id:commentId,parent,body:input.value});input.value='';commentId=null;parent=null;await loadThread();status('Reply published.')})};
  $('feed').replaceChildren(card(p,true),host);status('');await readReplies();if(location.hash==='#replies')host.scrollIntoView();
 }catch(e){status(e.message,true);$('feed').replaceChildren(button('Retry',loadThread))}
}
$('cancel-report').onclick=()=>$('report-dialog').close();
$('report-form').onsubmit=e=>{e.preventDefault();const btn=$('report-form').querySelector('[type=submit]');action(btn,async()=>{await api(reportComment?'report-comment':'report',{post:reportId,comment:reportComment,reason:$('report-form').elements.reason.value});$('report-dialog').close();status('Report submitted.')})};
async function init(){
 if(readSession()?.token){try{const r=await fetch('/api/platform/me',{headers:{Authorization:'Bearer '+readSession().token}});if(r.ok){me=await r.json();$('identity').textContent=me.display_name||me.handle;$('identity').href='/account/'}else if(r.status===401){localStorage.removeItem('v5-session')}}catch{/* guest feed can still load */}}
 if(postId){await loadThread();return}
 const params=new URLSearchParams(location.search);const selected=params.get('kind');if(Object.hasOwn(kinds,selected))kind=selected;
 saved=params.get('saved')==='1'&&!!me;
 for(const b of $('kinds').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.kind===kind));$('saved-filter').setAttribute('aria-pressed',String(saved));
 await loadFeed();
}
init().catch(e=>status(e.message,true));

export {};
