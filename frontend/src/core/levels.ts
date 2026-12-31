import { node, number, session, xpGet, hero, celebration, emblem, rankingRow } from './xp-ui.js';
const $=(id:string):any=>document.getElementById(id);
async function refresh(){
 if(session()?.token){
   try{
     const p=await xpGet('me'); const card=hero(p);const up=celebration(p);
     $('xp-status').textContent=up?'Level up! You reached level '+p.level+'.':'';
     if(up)card.classList.add('hx-celebrate');
     $('xp-hero').replaceChildren(card);
     $('xp-metrics').replaceChildren(...Object.entries(p.metrics as Record<string,{xp:number;completed:number}>).map(([name,m])=>{
       const a=node('article',null,'hx-metric');
       const head=node('div',null,'hx-between');head.append(node('span',name));
       a.append(head,node('strong',number(m.xp)+' XP'),node('small',number(m.completed)+' earned rewards'));
       return a
     }));
     $('xp-milestones').replaceChildren(...(p.milestones||[]).map(m=>{
       const a=node('article',null,'hx-milestone'+(m.unlocked?' unlocked':''));
       a.append(emblem(m.level,true),node('strong',m.reward),node('small',m.unlocked?'Unlocked':'Level '+m.level));return a
     }));
   }catch(e){$('xp-status').textContent=e.message;if(e.status===401){const a=node('a',' Sign in');a.href='/account/?mode=login';$('xp-status').append(a)}}
 }else{ $('xp-status').textContent='Sign in to see your personal level.';const a=node('a',' Sign in');a.href='/account/?mode=login';$('xp-status').append(a) }
 try{const ranks=await xpGet('leaderboard');$('xp-ranking').replaceChildren(...ranks.map(rankingRow));if(!ranks.length)$('xp-ranking').append(node('p','No XP earned yet.','hx-footnote'))}
 catch(e){$('xp-ranking').textContent=e.message}
}
refresh();let running=false;setInterval(async()=>{if(document.hidden||running)return;running=true;try{await refresh()}finally{running=false}},30000);
