import assert from 'node:assert/strict';
import fs from 'node:fs';
import {problemPath,parseProblemRoute,designPath,parseDesignRoute,challengeSlug,problemTabs,updateLocation} from '../frontend/workspace-routes.js';
import {challenges} from '../frontend/hld-model.js';
const root=new URL('../',import.meta.url);
const summaries=['highh-first-page.txt','highh-rest.txt'].flatMap(name=>JSON.parse(fs.readFileSync(new URL('frontend/'+name,root))));
const loc=path=>new URL(path,'https://highh.space');
for(const row of summaries)for(const tab of Object.keys(problemTabs)){
    const path=problemPath(row.id,tab);
    assert.deepEqual(parseProblemRoute(loc(path)),{id:row.id,tab});
    assert.deepEqual(parseProblemRoute(loc(path.replace(/\/$/,''))),{id:row.id,tab});
}
assert.deepEqual(parseProblemRoute(loc('/?problem=two-sum')),{id:'two-sum',tab:'description'});
assert.deepEqual(parseProblemRoute(loc(problemPath('space id','editorial'))),{id:'space id',tab:'editorial'});
assert.equal(parseProblemRoute(loc('/problems/two-sum/')),null);
assert.equal(parseProblemRoute(loc('/problems/two-sum/invalid/')),null);
assert.equal(parseProblemRoute(loc('/developer.html?problem=two-sum')),null);
assert.equal(parseProblemRoute(loc('/?profile=two-sum')),null);
assert.equal(parseProblemRoute(loc('/problems/two-sum/description/extra')),null);
const names=Object.keys(challenges).map(challengeSlug);
assert.equal(new Set(names).size,names.length);
for(const name of names)assert.equal(parseDesignRoute(designPath('system-design',name),'system-design'),name);
assert.equal(parseDesignRoute('/low-level-design/parking/','low-level-design'),'parking');
const config=JSON.parse(fs.readFileSync(new URL('frontend/vercel.json',root)));
const fallback=config.rewrites.findIndex(rule=>rule.source==='/problems/:path*');
for(const tab of Object.keys(problemTabs)){
    const i=config.rewrites.findIndex(rule=>rule.source==='/problems/:id/'+tab&&rule.destination==='/index.html');
    assert(i>=0&&i<fallback,'Workspace routes must precede SEO proxy');
}
const calls=[];
globalThis.location={pathname:'/',search:'',hash:''};
const change=(mode,path)=>{calls.push([mode,path]);const next=loc(path);Object.assign(location,{pathname:next.pathname,search:next.search,hash:next.hash})};
globalThis.window={history:{pushState:(_s,_t,path)=>change('push',path),replaceState:(_s,_t,path)=>change('replace',path)}};
updateLocation('/problems/two-sum/description/');
updateLocation('/problems/two-sum/description/');
updateLocation('/problems/two-sum/editorial/');
updateLocation('/problems/two-sum/description/','replace');
assert.deepEqual(calls,[['push','/problems/two-sum/description/'],['push','/problems/two-sum/editorial/'],['replace','/problems/two-sum/description/']]);
console.log('Verified '+summaries.length+' existing IDs across '+Object.keys(problemTabs).length+' workspace tabs; legacy links and design routes passed.');
