// Optional browser regression. Use a disposable localhost server only.
// Requires Playwright and a Chromium binary; never hits production.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const base = process.env.BASE_URL || 'http://127.0.0.1:18080';
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error('Disposable loopback URL required');

// This compares the original 16 legacy page DOM contracts (excluding the
// intentionally redesigned React Arena panel). Ignore attribute ordering,
// boolean spellings and formatting-only text nodes, but not content or order.
function domContract(html) {
  const doc = new DOMParser().parseFromString(html, 'text/html');
  const flags = new Set(['hidden','required','disabled','readonly','checked','selected']);
  const visit = node => {
    if (node.nodeType===3) {
      const content=node.textContent.replace(/\s+/g,' ').trim();
      return content ? ['#text',content] : null;
    }
    if (node.nodeType!==1) return null;
    const attrs=Array.from(node.attributes).map(a=>[a.name,flags.has(a.name)?'':a.name==='style'?node.style.cssText:a.value])
      .sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0);
    return [node.localName,attrs,...Array.from(node.childNodes).map(visit).filter(Boolean)];
  };
  return visit(doc.documentElement);
}
const digest = value => crypto.createHash('sha256').update(JSON.stringify(value)).digest('hex');

async function run() {
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined,args:['--no-sandbox']});
  try {
    const page=await browser.newPage({viewport:{width:1280,height:900}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error'&&/hydration|Minified React error/i.test(m.text()))errors.push(m.text())});
    await page.route('**/*',route=>route.request().url().startsWith(base+'/')?route.continue():route.abort());
    const manifest=JSON.parse(fs.readFileSync(path.join(__dirname,'tsx-clean-page-baseline.json'),'utf8'));
    for (const [name,expected] of Object.entries(manifest)) {
      const html=fs.readFileSync(path.join(__dirname,'../frontend/public-build/_pages',name+'.html'),'utf8');
      assert.equal(crypto.createHash('sha256').update(html).digest('hex'),expected,name+' changed its original document contract');
    }
    assert.equal(Object.keys(manifest).length,17);
    // Real public shell; controlled responses cover success and failure without
    // changing the database or posting to the community.
    let fail=false;
    await page.route('**/api/community/feed?*',route=>route.fulfill({
      status:fail?503:200,contentType:'application/json',
      body:JSON.stringify(fail?{error:'fixture outage'}:{items:[],next:null})
    }));
    await page.goto(base+'/community/');
    await page.getByRole('heading',{name:'Start the first conversation'}).waitFor();
    await page.locator('input[name=q]').fill('missing title');
    await page.getByRole('button',{name:'Search',exact:true}).click();
    await page.getByRole('heading',{name:'No matching discussions'}).waitFor();
    await page.locator('#reset-filters').click();
    await page.getByRole('heading',{name:'Start the first conversation'}).waitFor();
    fail=true;await page.locator('#refresh-feed').click();
    await page.getByRole('heading',{name:'Could not load discussions'}).waitFor();
    fail=false;await page.getByRole('button',{name:'Retry',exact:true}).click();
    await page.getByRole('heading',{name:'Start the first conversation'}).waitFor();
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Community mobile page overflows horizontally');
    await page.getByRole('button',{name:'New post',exact:false}).first().click();
    await page.waitForURL(url=>url.pathname==='/account/'&&url.searchParams.get('next')==='/community/');
    await page.setViewportSize({width:1280,height:900});
    // Actual React component hydration and typed request boundary. Only local
    // mocked endpoints receive the disposable key.
    await page.route('**/api/platform/contests',r=>r.fulfill({json:[{id:'fixture-contest',title:'Fixture contest'}]}));
    await page.route('**/api/arena/standings/fixture-contest',r=>r.fulfill({json:[{rank:1,owner:'fixture-user'}]}));
    let reviewed=false;
    await page.route('**/api/arena/integrity/fixture-contest',r=>{
      assert.equal(r.request().headers()['x-admin-key'],'disposable-test-key');
      reviewed=true;return r.fulfill({status:403,json:{error:'Forbidden'}});
    });
    await page.goto(base+'/arena/');
    await page.waitForFunction(()=>document.querySelector('#contest').value==='fixture-contest');
    await page.locator('#standings').click();
    await page.waitForFunction(()=>document.querySelector('#result').textContent.includes('fixture-user'));
    await page.locator('#key').fill('disposable-test-key');
    await page.locator('#integrity').click();
    await page.waitForFunction(()=>document.querySelector('#result').textContent==='Forbidden');
    assert(reviewed);
    assert.deepEqual(errors,[]);
    console.log('TSX browser: 17 original document contracts, community empty/filter/error/retry/login/mobile, React Arena hydration/standings/authorization/error passed.');
  } finally { await browser.close(); }
}
if (require.main === module) run().catch(e=>{console.error(e);process.exitCode=1});
module.exports={domContract,digest};
