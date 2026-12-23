"""Run after deployment or catalog changes; submits only changed public URLs."""
import json, hashlib, pathlib, urllib.request, xml.etree.ElementTree as ET
import seo
state=pathlib.Path('.seo-indexnow-state.json')
old=json.loads(state.read_text()) if state.exists() else {}
with urllib.request.urlopen(seo.BASE+'/sitemap.xml',timeout=60) as r: root=ET.fromstring(r.read())
new={}
for loc in root.findall('{*}url/{*}loc'):
    u=loc.text
    if not u.startswith(seo.BASE+'/'): continue
    with urllib.request.urlopen(u,timeout=60) as r: new[u]=hashlib.sha256(r.read()).hexdigest()
changed=[u[len(seo.BASE):] for u in old.keys()|new.keys() if old.get(u)!=new.get(u)]
for i in range(0,len(changed),10000):
    if not seo.notify(changed[i:i+10000]): raise SystemExit('IndexNow not configured or rejected')
state.write_text(json.dumps(new))
print(f'{len(changed)} URLs submitted')
