// Browser regression for slow/failed problem and engineering reads.
// Only a disposable loopback backend; never submits or changes production data.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.BASE_URL;
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(base||''))throw Error('Disposable loopback URL required');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined,args:['--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith(base+'/')?r.continue():r.abort());
  let mode='slow',release,requests=0;
  const gate=()=>new Promise(resolve=>release=resolve);
  let pending=gate();
  await page.route('**/api/problem-detail/two-sum',async r=>{
   requests++;
   if(mode==='slow')await pending;
   if(mode==='fail')return r.fulfill({status:503,contentType:'text/html',body:'Service offline'});
   await r.continue().catch(()=>{});
  });
  await page.goto(base+'/');
  const two=page.getByRole('button',{name:'1. Two Sum',exact:true});
  const binary=page.getByRole('button',{name:'2. Binary Search',exact:true});
  const loading=page.locator('#problem-open-status');
  const error=page.locator('#problem-route-error');
  await two.click();await loading.waitFor();assert.match(await loading.innerText(),/Opening Two Sum/);
  await two.click();assert.equal(requests,1,'Repeated click requested the same problem twice');
  await loading.getByRole('button',{name:'Cancel'}).click();await loading.waitFor({state:'hidden'});
  release();
  assert.equal(new URL(page.url()).pathname,'/');
  // A later click must supersede a pending earlier request.
  pending=gate();await two.click();await loading.waitFor();
  await binary.click();await page.getByRole('heading',{name:'Binary Search',exact:true}).waitFor();
  release();await loading.waitFor({state:'hidden'});
  assert.equal(new URL(page.url()).pathname,'/problems/binary-search/description/');
  await page.locator('#home').click();await two.waitFor();
  mode='fail';await two.click();await error.waitFor();assert.match(await error.innerText(),/503/);
  assert.equal(new URL(page.url()).pathname,'/');
  mode='ok';await error.getByRole('button',{name:'Retry problem'}).click();
  await page.getByRole('heading',{name:'Two Sum',exact:true}).waitFor();await error.waitFor({state:'hidden'});
  assert.equal(new URL(page.url()).pathname,'/problems/two-sum/description/');
  // Deep links retain their route and can be retried.
  mode='fail';await page.reload();await error.waitFor();assert.equal(new URL(page.url()).pathname,'/problems/two-sum/description/');
  mode='ok';await error.getByRole('button',{name:'Retry problem'}).click();
  await page.getByRole('heading',{name:'Two Sum',exact:true}).waitFor();
  // Public Engineering must not wait for private progress. Fail once and retry.
  let catalogFail=true,privateRequests=0;
  await page.route('**/api/projects/catalog',r=>catalogFail?r.fulfill({status:503,json:{error:'Engineering temporarily unavailable'}}):r.continue());
  await page.route('**/api/projects/progress',r=>{privateRequests++;return r.fulfill({status:401,json:{error:'Sign in required'}})});
  await page.goto(base+'/projects.html');
  await page.getByRole('button',{name:'Retry loading projects'}).waitFor();
  assert.equal(await page.locator('#run').isEnabled(),false);
  catalogFail=false;await page.getByRole('button',{name:'Retry loading projects'}).click();
  await page.waitForFunction(()=>document.querySelector('#project').value==='api'&&!document.querySelector('#project').disabled);
  assert.equal(privateRequests,0);
  assert.equal(await page.locator('#project option').count(),12);
  await page.selectOption('#project','auth');assert.match(await page.locator('#description').innerText(),/salted password hashes/);
  assert.equal(await page.locator('#filename').innerText(),'auth.py');
  await page.locator('#run').click();assert.match(await page.locator('#output').innerText(),/Sign in/);
  assert.deepEqual(errors,[]);
  console.log('Loading regression: slow, repeat click, cancel, latest click wins, 503, retry, deep link, Engineering guest and outage/retry passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
