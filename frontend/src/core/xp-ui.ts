export const number=n=>Number(n||0).toLocaleString();
export function node(tag:string,text?:any,cls?:string):any{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
export function session(){try{return JSON.parse(localStorage.getItem('v5-session'))}catch{return null}}
export async function xpGet(path){
 const token=session()?.token;
 const r=await fetch('/api/xp/'+path,{headers:token?{Authorization:'Bearer '+token}:{},cache:'no-store'});
 if(!r.ok){const e:any=new Error(r.status===401?'Sign in to view your progression.':'Progression is temporarily unavailable.');e.status=r.status;throw e}
 return r.json()
}
function link(text,href,cls){const a=node('a',text,cls);a.href=href;return a}
function color(level){return level>=150?'mythic':level>=100?'immortal':level>=70?'violet':level>=50?'blue':level>=30?'jade':level>=20?'gold':level>=10?'silver':level>=5?'bronze':'starter'}
export function emblem(level,small=false){
 const e=node('div',null,'hx-emblem hx-'+color(level)+(small?' hx-emblem-small':''));
 e.setAttribute('aria-label','Level '+level);
 const frame=node('div',null,'hx-emblem-core');frame.append(node('span','LEVEL','hx-emblem-caption'),node('strong',number(level)));e.append(frame);return e
}
function identity(p){
 const e=node('div',null,'hx-identity');
 if(p.avatar){const img=node('img');img.src=p.avatar;img.alt='';img.referrerPolicy='no-referrer';e.append(img)}
 const t=node('div');t.append(node('strong',p.display_name||p.handle||'HIGHH member'));
 if(p.handle)t.append(node('small','@'+p.handle));e.append(t);return e
}
export function hero(p,{compact=false,own=false}={}){
 const e=node('section',null,'hx-hero'+(compact?' hx-compact':''));
 e.dataset.level=p.level;
 const content=node('div',null,'hx-hero-copy');
 content.append(node('span','DEVELOPER PROGRESSION','hx-kicker'),node('h2',p.title+' · Level '+number(p.level)));
 if(!compact)content.append(identity(p));
 const track=node('div',null,'hx-track');track.setAttribute('role','progressbar');track.setAttribute('aria-valuemin','0');track.setAttribute('aria-valuemax',p.next_xp);track.setAttribute('aria-valuenow',p.xp);track.setAttribute('aria-label','Experience toward next level');
 const bar=node('div');bar.style.width=Math.max(0,Math.min(100,p.xp/p.next_xp*100))+'%';track.append(bar);
 const labels=node('div',null,'hx-between');labels.append(node('span',number(p.xp)+' / '+number(p.next_xp)+' XP'),node('span',number(p.next_xp-p.xp)+' XP to next level'));
 content.append(track,labels,node('p',number(p.total_xp)+' lifetime XP','hx-lifetime'));
 if(compact&&own)content.append(link('View all levels and rankings ↗','/levels/','hx-link'));
 e.append(emblem(p.level),content);return e
}
export function celebration(p){
 const me=session();if(!me?.name)return false;
 try{const key='highh-level-seen:'+me.name;const old=Number(localStorage.getItem(key));localStorage.setItem(key,String(p.level));return old>0&&p.level>old}catch{return false}
}
export function loadStyle(){if(!document.querySelector('link[data-highh-xp]')){const l=node('link');l.rel='stylesheet';l.href='/levels.css';l.dataset.highhXp='1';document.head.append(l)}}
export async function mountProfile(host,owner,anchor){
 loadStyle();const my=session()?.name===owner;
 const slot=node('div',null,'hx-profile-slot');if(anchor?.parentNode===host)anchor.after(slot);else host.append(slot);
 try{const p=await xpGet(my?'me':'profile/'+encodeURIComponent(owner));if(!slot.isConnected)return;const card=hero(p,{compact:true,own:my});if(my&&celebration(p)){card.classList.add('hx-celebrate');card.prepend(node('p','Level up! Level '+p.level+' unlocked.','hx-levelup'))}slot.replaceChildren(card)}catch{slot.remove()}
}
export function rankingRow(r,i){
 const row=node('div',null,'hx-rank-row');row.append(node('span',String(i+1).padStart(2,'0'),'hx-place'),emblem(r.level,true));
 const id=identity(r);if(r.handle){const a=link(null,'/?profile='+encodeURIComponent(r.handle),'hx-profile-link');a.append(id);row.append(a)}else row.append(id);
 row.append(node('span',r.title,'hx-rank-title'),node('strong',number(r.total_xp)+' XP','hx-rank-xp'));return row
}
