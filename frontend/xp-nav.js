// Independent of main.js startup; never changes existing account or routing.
const nav=document.querySelector('header nav');
if(nav){const a=document.createElement('a');a.href='/levels.html';a.textContent='Levels';nav.append(a);}
