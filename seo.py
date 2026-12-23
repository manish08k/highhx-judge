"""Public discovery routes. Only explicitly allowed fields leave the database."""
import os, re, json, html, hashlib, urllib.request, urllib.parse
from xml.etree.ElementTree import Element, SubElement, tostring
from pathlib import Path
BASE = os.getenv('HIGHH_SITE_URL', 'https://highh.space').rstrip('/')
ROOT = Path(__file__).resolve().parent
SECTIONS = {'/': ('HIGHH | Coding practice and software engineering', 'Practice algorithms, coding problems, system design and software engineering on HIGHH.'), '/hld.html': ('System Design | HIGHH', 'Practice high-level system design.'), '/lld.html': ('Low-Level Design | HIGHH', 'Practice object-oriented design and design challenges.'), '/projects.html': ('Engineering Challenges | HIGHH', 'Explore practical software engineering challenges.'), '/battles.html': ('Coding Battles | HIGHH', 'Explore competitive coding battles.'), '/collaboration.html': ('Collaborative Coding | HIGHH', 'Explore collaborative coding workspaces.')}
E = lambda s: html.escape(str(s), quote=True)
def public_rows(db):
    with db() as c:
        rows = [json.loads(r[0]) for r in c.execute('select data from problems')]
    return sorted([{k:p.get(k) for k in ('id','title','description','difficulty','topics')} for p in rows if p.get('published') and re.fullmatch(r'[A-Za-z0-9_-]+',str(p.get('id','')))], key=lambda p:p['id'])
def url(p): return '/problems/'+p['id']+'/'
def metadata(title, desc, path, schema=None, index=True):
    canonical=BASE+path
    data=schema or {'@context':'https://schema.org','@type':'WebPage','name':title,'url':canonical}
    js=json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
    return f'<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="robots" content="{"index,follow" if index else "noindex,follow"}"><link rel="canonical" href="{E(canonical)}"><meta property="og:type" content="website"><meta property="og:site_name" content="HIGHH"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{E(canonical)}"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><script type="application/ld+json">{js}</script>'
def page(title, desc, path, body, schema=None, index=True):
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+metadata(title,desc,path,schema,index)+'<link rel="icon" href="/favicon.svg"><link rel="stylesheet" href="/seo-public.css"></head><body><header><a href="/">HIGHH</a> · <a href="/problems/">Problems</a></header><main>'+body+'</main><footer><a href="/">Practice workspace</a></footer></body></html>'
def listing(rows):
    return page('Coding Problems | HIGHH','Browse public coding problems by topic and difficulty.','/problems/','<h1>Coding problems</h1><p>Explore programming exercises and open the interactive workspace to practice.</p><ul>'+''.join(f'<li><a href="{url(p)}">{E(p["title"])}</a> — {E(p["difficulty"])}</li>' for p in rows)+'</ul>')
def detail(p, rows):
    path=url(p); title=p['title']+' | HIGHH'; desc=' '.join(str(p['description']).split())[:155]; topics=p.get('topics') or []
    related=[q for q in rows if q['id']!=p['id'] and set(topics)&set(q.get('topics') or [])][:8]
    schema={'@context':'https://schema.org','@graph':[{'@type':'LearningResource','name':p['title'],'description':desc,'url':BASE+path,'learningResourceType':'Coding exercise'},{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':n,'item':BASE+u} for i,(n,u) in enumerate([('HIGHH','/'),('Problems','/problems/'),(p['title'],path)],1)]}]}
    return page(title,desc,path,f'<article><h1>{E(p["title"])}</h1><p>{E(p["difficulty"])} · {E(", ".join(topics))}</p><div class="statement">{E(p["description"])}</div><p><a class="cta" href="/?problem={urllib.parse.quote(p["id"])}">Open coding workspace</a></p></article><section><h2>Related problems</h2><ul>'+''.join(f'<li><a href="{url(q)}">{E(q["title"])}</a></li>' for q in related)+'</ul></section>',schema)
def sitemap(rows):
    root=Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in [*SECTIONS,'/problems/',*(url(p) for p in rows)]: SubElement(SubElement(root,'url'),'loc').text=BASE+path
    return tostring(root,encoding='utf-8',xml_declaration=True)
def send(h, body, mime='text/html; charset=utf-8', status=200):
    if isinstance(body,str): body=body.encode()
    h.send_response(status); h.send_header('Content-Type',mime); h.send_header('Content-Length',str(len(body))); h.send_header('Cache-Control','public, max-age=0, must-revalidate'); h.send_header('X-Content-Type-Options','nosniff'); h.end_headers(); h.wfile.write(body)
def handle(h,db,path):
    if path not in ('/sitemap.xml','/llms.txt','/problems','/problems/') and not path.startswith('/problems/'): return False
    rows=public_rows(db)
    if path=='/sitemap.xml': send(h,sitemap(rows),'application/xml; charset=utf-8')
    elif path=='/llms.txt': send(h,'# HIGHH\n\n> Coding practice and software engineering platform.\n\n## Public resources\n'+ '\n'.join(f'- [{t}]({BASE+u})' for u,(t,d) in SECTIONS.items())+f'\n- [Problem catalog]({BASE}/problems/)\n- [Sitemap]({BASE}/sitemap.xml)\n','text/plain; charset=utf-8')
    elif path=='/problems/': send(h,listing(rows))
    elif path=='/problems' or any(path==url(p).rstrip('/') for p in rows):
        h.send_response(308); h.send_header('Location',path+'/'); h.end_headers()
    else:
        p=next((p for p in rows if url(p)==path),None)
        if p: send(h,detail(p,rows))
        else: send(h,page('Page not found | HIGHH','Page not found.',path,'<h1>Page not found</h1><a href="/problems/">Browse problems</a>',index=False),status=404)
    return True

def notify(paths):
    key=os.getenv('HIGHH_INDEXNOW_KEY','')
    if not re.fullmatch(r'[A-Za-z0-9-]{8,128}',key): return False
    payload={'host':urllib.parse.urlsplit(BASE).hostname,'key':key,'keyLocation':BASE+'/'+key+'.txt','urlList':[BASE+p for p in paths]}
    req=urllib.request.Request('https://api.indexnow.org/indexnow',json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=8) as r: return r.status in (200,202)
