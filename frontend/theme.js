// Apply the appearance chosen in the workspace to every page.
let name='guest',appearance='light';
try{name=JSON.parse(localStorage.getItem('v5-session'))?.name||'guest'}catch{}
try{appearance=JSON.parse(localStorage.getItem('account:'+name+':appearance'))||'light'}catch{}
document.body.classList.toggle('light',appearance==='light');
