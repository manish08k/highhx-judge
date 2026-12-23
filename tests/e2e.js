// Start the app first: bash start.sh --trusted-local   (cloud auth off)
// Then: npm i playwright && npx playwright install chromium && node tests/e2e.js
const {chromium}=require('playwright');
const assert=require('assert');
const base=process.env.BASE_URL||'http://127.0.0.1:13027';
(async()=>{
  const browser=await chromium.launch();
  const page=await browser.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/account.html?mode=register');
  await page.fill('#username','e2e'+Date.now().toString(36));
  await page.fill('#password','e2e-password');
  await page.click('#submit');
  await page.getByText('Two Sum').first().click();
  await page.waitForSelector('.monaco-editor, .cm-editor, textarea');
  const code='class Solution:\n    def twoSum(self, nums, target):\n        seen={}\n        for i,n in enumerate(nums):\n            if target-n in seen: return [seen[target-n],i]\n            seen[n]=i';
  await page.evaluate(async code=>{
    const call=(path,body)=>fetch('/api/'+path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('v5-session')).token},body:body&&JSON.stringify(body)}).then(r=>r.json());
    const job=await call('submit',{problem_id:'two-sum',language:'python',code});
    for(let i=0;i<100;i++){const r=await call(`check/${job.id}/${job.token}`);if(r.status==='accepted')return;if(!['queued','running'].includes(r.status))throw Error(r.status);await new Promise(f=>setTimeout(f,200))}
    throw Error('Timed out');
  },code);
  await page.setViewportSize({width:390,height:844});
  await page.goto(base+'/');
  await page.click('#menuToggle');
  assert(await page.locator('header nav').isVisible(),'menu opens on mobile');
  assert.deepStrictEqual(errors,[],'no page errors');
  console.log('All browser checks passed');
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
