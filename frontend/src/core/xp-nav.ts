import {session,xpGet,loadStyle,celebration} from './xp-ui.js';
const nav=document.querySelector('header nav');
if(nav){
 loadStyle();
 let a=nav.querySelector<HTMLAnchorElement>('[data-xp-nav]');
 if(!a){a=document.createElement('a');a.dataset.xpNav='1';a.href='/levels/';a.textContent='Levels';nav.append(a)}
 a.classList.add('hx-nav-level');
 const refresh=async()=>{if(!session()?.token){a.textContent='Levels';return}try{
 const p=await xpGet('me');a.textContent='Lv. '+p.level+' · '+p.title;
 a.title=p.total_xp+' lifetime XP — view levels';a.dataset.rank=String(p.level);
 if(celebration(p)){if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&a.animate)a.animate([{transform:'scale(1)'},{transform:'scale(1.12)'},{transform:'scale(1)'}],{duration:650});const note=document.createElement('div');note.className='hx-toast';note.setAttribute('role','status');note.textContent='Level up! Level '+p.level+' unlocked';document.body.append(note);setTimeout(()=>note.remove(),5000)}
 }catch{a.textContent='Levels'}};
 refresh();let busy=false;setInterval(async()=>{if(document.hidden||busy)return;busy=true;try{await refresh()}finally{busy=false}},45000);
}
