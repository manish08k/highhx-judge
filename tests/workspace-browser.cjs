// Optional browser test. Run the API with a disposable SQLite db and no cloud credentials.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=process.env.BASE_URL||'http://127.0.0.1:18080';
if(!/^http:\/\/127\.0\.0\.1:\d+$/.test(base))throw Error('Disposable loopback URL required');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined,args:['--no-sandbox']});
 try{
  const page=await browser.newPage();const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  await page.route('**/*',route=>route.request().url().startsWith(base+'/')?route.continue():route.abort());
  const path=async expected=>page.waitForURL(base+expected);
  const workspace=async title=>{await page.locator('#workspace').waitFor({state:'visible'});await page.waitForFunction(t=>document.querySelector('#problemTitle').textContent===t,title)};
  await page.goto(base+'/?problem=two-sum');
  await path('/problems/two-sum/description/');await workspace('Two Sum');
  await page.click('#editorialTab');await path('/problems/two-sum/editorial/');
  await page.reload();await workspace('Two Sum');await page.waitForFunction(()=>document.querySelector('#editorialTab').classList.contains('active'));
  await page.goBack();await path('/problems/two-sum/description/');await page.waitForFunction(()=>document.querySelector('#descTab').classList.contains('active'));
  await page.goForward();await path('/problems/two-sum/editorial/');await page.waitForFunction(()=>document.querySelector('#editorialTab').classList.contains('active'));
  await page.click('#solutionsTab');await path('/problems/two-sum/solutions/');
  await page.click('#discussionTab');await path('/problems/two-sum/discussion/');
  await page.click('#subTab');await path('/problems/two-sum/submissions/');
  await page.click('#home');await path('/');await page.locator('#dashboard').waitFor({state:'visible'});
  await page.goBack();await path('/problems/two-sum/submissions/');await workspace('Two Sum');
  await page.goto(base+'/problems/binary-search/description/');await workspace('Binary Search');
  await page.goto(base+'/problems/missing-test-id/description/');await page.locator('#problem-route-error').waitFor({state:'visible'});assert.match(await page.locator('#problem-route-error').innerText(),/Problem not found/);
  await page.getByRole('button',{name:'Back to problems'}).click();await path('/');
  const publicPage=await page.request.get(base+'/problems/two-sum/');
  assert.equal(publicPage.status(),200);assert.match(await publicPage.text(),/\/problems\/two-sum\/description\//);
  assert.equal((await page.request.get(base+'/problems/missing-test-id/')).status(),404);
  await page.goto(base+'/system-design/');
  await page.waitForFunction(()=>document.querySelector('#challenge').value);
  assert.equal(new URL(page.url()).pathname,'/system-design/');
  await page.goto(base+'/low-level-design/');
  await page.waitForFunction(()=>document.querySelector('#challenge').value);
  assert.equal(new URL(page.url()).pathname,'/low-level-design/');
  await page.goto(base+'/system-design/url-shortener/');assert.equal(await page.locator('#challenge').inputValue(),'URL Shortener');
  await page.selectOption('#challenge','WhatsApp');await path('/system-design/whatsapp/');
  await page.goBack();await path('/system-design/url-shortener/');assert.equal(await page.locator('#challenge').inputValue(),'URL Shortener');
  await page.reload();assert.equal(await page.locator('#challenge').inputValue(),'URL Shortener');
  await page.goto(base+'/low-level-design/elevator/');await page.waitForFunction(()=>document.querySelector('#challenge').value==='elevator');
  await page.selectOption('#challenge','parking');await path('/low-level-design/parking/');
  await page.goBack();await path('/low-level-design/elevator/');await page.waitForFunction(()=>document.querySelector('#challenge').value==='elevator');
  await page.reload();await page.waitForFunction(()=>document.querySelector('#challenge').value==='elevator');
  assert.deepEqual(errors,[]);
  console.log('Browser routing passed: legacy link, all five tabs, refresh, Back/Forward, home, SEO, missing ID, HLD and LLD.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
