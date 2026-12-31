import assert from 'node:assert/strict';
import fs from 'node:fs';
import {problemPath,parseProblemRoute,designPath,parseDesignRoute,isDesignLanding,challengeSlug,problemTabs,updateLocation} from '../frontend/public-build/workspace-routes.js';
import {challenges} from '../frontend/public-build/hld-model.js';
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
for(const section of ['system-design','low-level-design']){
    for(const suffix of ['', '/'])assert.equal(isDesignLanding('/'+section+suffix,section),true);
    assert.equal(isDesignLanding('/'+section+'/challenge/',section),false);
}
const config=JSON.parse(fs.readFileSync(new URL('frontend/vercel.json',root)));
const fallback=config.rewrites.findIndex(rule=>rule.source==='/problems/:path*');
// Vercel matches these sources exactly when trailingSlash is unset.
assert.equal(config.trailingSlash,undefined,'Preserve existing SEO slash behavior');
for(const tab of Object.keys(problemTabs))for(const suffix of ['', '/']){
    const i=config.rewrites.findIndex(rule=>rule.source==='/problems/:id/'+tab+suffix&&rule.destination==='/_pages/index.html');
    assert(i>=0&&i<fallback,'Both workspace URL forms must precede the SEO proxy');
}
for(const [section,destination] of [['system-design','/_pages/hld.html'],['low-level-design','/_pages/lld.html']]){
    for(const segment of ['', '/:id'])for(const suffix of ['', '/']){
        assert(config.rewrites.some(rule=>rule.source==='/'+section+segment+suffix&&rule.destination===destination),
            'Missing design route '+section+segment+suffix);
    }
}
for(const suffix of ['', '/']){
    assert(config.headers.some(rule=>rule.source==='/problems/:id/:tab(description|editorial|solutions|discussion|submissions)'+suffix&&
        rule.headers.some(header=>header.key==='X-Robots-Tag'&&header.value==='noindex, follow')),'Workspace SEO header must handle both forms');
}
assert.equal(new Set(config.rewrites.map(rule=>rule.source)).size,config.rewrites.length,'Duplicate rewrite source');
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
