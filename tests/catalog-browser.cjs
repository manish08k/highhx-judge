// Optional local browser regression: requires Playwright + installed Chromium.
// BASE_URL must be a disposable local instance with the archived 1,139 summary fixture.
// Does not run code or access external services.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const url=process.env.BASE_URL||'http://127.0.0.1:18080';
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(url))throw Error('Disposable loopback URL required');
const rows=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../frontend/highh-first-page.txt'))).concat(
 JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../frontend/highh-rest.txt'))));
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined,args:['--no-sandbox']});
 try{
  const page=await browser.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  // Hold the remaining catalog to prove that initial rows do not await the API.
  let release;const gate=new Promise(r=>release=r);
  await page.route('**/highh-rest.txt',async route=>{await gate;await route.continue()});
  const start=Date.now();
  await page.goto(url+'/',{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>document.querySelectorAll('#rows tr').length===100);
  const firstPageMs=Date.now()-start;
  assert.match(await page.locator('#stats').innerText(),/100 problems/);
  release();
  await page.waitForFunction(n=>document.querySelector('#stats').textContent.includes(n+' problems'),rows.length);
  // Wait for the live catalog request and render.
  await page.waitForTimeout(250);
  assert.equal(await page.locator('#rows tr').count(),100);
  await page.getByRole('button',{name:'Next',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('nav[aria-label="Problem pages"]').textContent.includes('101–200'));
  assert.equal(await page.locator('#rows tr').count(),100);
  await page.getByRole('button',{name:'Previous',exact:true}).click();
  await page.fill('#search','  no-match-987xyz ');
  await page.waitForFunction(()=>document.querySelector('#rows').textContent.includes('No problems match'));
  await page.fill('#search','sum');
  await page.waitForFunction(()=>document.querySelector('#rows tr button'));
  const expected=rows.filter((p,i)=>[p.id,p.title,...(p.topics||[]),i+1].join(' ').toLowerCase().includes('sum'));
  assert.equal(await page.locator('#rows tr button').count(),Math.min(100,expected.length));
  await page.getByRole('button',{name:'Reset filters'}).click();
  await page.selectOption('#filter','Easy');
  const easy=rows.filter(p=>p.difficulty.toLowerCase()==='easy');
  assert.equal(await page.locator('#rows tr button').count(),Math.min(100,easy.length));
  await page.getByRole('button',{name:'Reset filters'}).click();
  await page.locator('#rows tr button').first().click();
  await page.waitForFunction(()=>!document.querySelector('#workspace').hidden);
  const detail=await page.locator('#problemText').innerText();assert(!detail.includes('PRIVATE_TEST'));
  await page.click('#home');
  await page.setViewportSize({width:390,height:844});
  await page.reload({waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>document.querySelectorAll('#rows tr').length===100);
  await page.click('#menuToggle');
  assert(await page.locator('header nav').isVisible());
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({firstPageMs,desktopPagination:true,search:true,difficultyFilter:true,problemDetail:true,mobileMenu:true,pageErrors:errors}));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
