const header=document.querySelector('body > header');
const toggle=document.createElement('button');
toggle.type='button';toggle.id='menuToggle';toggle.textContent='☰';
toggle.setAttribute('aria-label','Menu');toggle.setAttribute('aria-expanded','false');
header.prepend(toggle);
const set=open=>{document.body.classList.toggle('nav-open',open);toggle.setAttribute('aria-expanded',String(open))};
toggle.onclick=()=>set(!document.body.classList.contains('nav-open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')set(false)});
document.addEventListener('click',e=>{if((e.target as Element).closest('header nav a, header nav button, #dashboard aside button'))set(false)});

export {};
