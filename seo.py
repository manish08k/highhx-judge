"""Public, server-rendered discovery pages. No judge data or account records."""
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
from xml.etree.ElementTree import Element, SubElement, tostring

from seo_guides import GUIDES
from seo_public import CACHE, DIFFICULTIES, PublicIndex, topic_id

BASE = os.getenv('HIGHH_SITE_URL', 'https://highh.space').rstrip('/')
BRAND_TITLE = 'HIGHH — Coding Practice & Competitive Programming'
BRAND_DESCRIPTION = 'HIGHH (highh.space) is a coding practice and competitive programming platform for DSA problems, contests, system design, and developer collaboration.'
PAGE_SIZE = 100
SITEMAP_CHUNK = 10_000
# Only indexable, canonical public feature pages. Contest UI is noindex;
# its original educational guide is public and indexable.
SECTIONS = {
    '/': (BRAND_TITLE, BRAND_DESCRIPTION),
    '/community/': ('HIGHH Developer Community', 'Ask coding questions, share projects and resolve issues with developers.'),
    '/system-design/': ('System Design | HIGHH', 'Practice high-level system design.'),
    '/low-level-design/': ('Low-Level Design | HIGHH', 'Practice object-oriented design and design challenges.'),
    '/engineering/': ('Engineering Challenges | HIGHH', 'Explore practical software engineering challenges.'),
    '/battles/': ('Coding Battles | HIGHH', 'Explore competitive coding battles.'),
    '/collaboration/': ('Collaborative Coding | HIGHH', 'Explore collaborative coding workspaces.'),
    '/levels/': ('Levels and XP | HIGHH', 'Explore HIGHH progression levels.'),
    '/pricing/': ('HIGHH Pro | HIGHH', 'Explore HIGHH subscription options.'),
}
E = lambda value: html.escape(str(value), quote=True)
ORGANIZATION = BASE + '/#organization'
WEBSITE = BASE + '/#website'


def public_rows(db):
    return CACHE.get(db).rows


def url(problem):
    return '/problems/' + problem['id'] + '/'


def as_index(rows):
    return rows if isinstance(rows, PublicIndex) else PublicIndex(rows)


def paged_path(base, number):
    return base if number == 1 else base + 'page/' + str(number) + '/'


def page_count(rows):
    return max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)


def discovery_paths(rows):
    index = as_index(rows)
    return ['/discover/', '/about/', '/guides/',
            *('/guides/' + key + '/' for key in GUIDES), '/topics/', '/difficulty/',
            *('/topics/' + key + '/' for key in sorted(index.topics)),
            *('/difficulty/' + key + '/' for key in index.by_difficulty)]


def all_paths(rows):
    index = as_index(rows)
    paths = [*SECTIONS, *discovery_paths(index), '/problems/']
    for base, group in [('/problems/', index.rows),
                        *(('/topics/' + key + '/', group) for key, group in sorted(index.by_topic.items())),
                        *(('/difficulty/' + key + '/', group) for key, group in index.by_difficulty.items())]:
        paths.extend(paged_path(base, i) for i in range(2, page_count(group) + 1))
    paths.extend(url(row) for row in index.rows)
    return list(dict.fromkeys(paths))


def links(items):
    return '<ul>' + ''.join(f'<li><a href="{E(path)}">{E(label)}</a></li>' for path, label in items) + '</ul>'


def entity_graph():
    return [
        {'@type': 'Organization', '@id': ORGANIZATION, 'name': 'HIGHH',
         'url': BASE + '/', 'alternateName': 'highh.space', 'description': BRAND_DESCRIPTION,
         'logo': {'@type': 'ImageObject', 'url': BASE + '/highh-logo.png', 'width': 192, 'height': 192}},
        {'@type': 'WebSite', '@id': WEBSITE, 'name': 'HIGHH', 'url': BASE + '/',
         'alternateName': 'highh.space', 'inLanguage': 'en', 'publisher': {'@id': ORGANIZATION}},
    ]


def graph(*nodes):
    return {'@context': 'https://schema.org', '@graph': [*entity_graph(), *nodes]}


def breadcrumbs(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': name, 'item': BASE + path}
        for i, (name, path) in enumerate(items, 1)]}


def crumb_html(items):
    return '<nav class="seo-crumbs" aria-label="Breadcrumb">' + ' / '.join(
        f'<a href="{E(path)}">{E(name)}</a>' for name, path in items) + '</nav>'


def metadata(title, desc, path, schema=None, index=True):
    canonical = BASE + path
    data = schema or graph({'@type': 'WebPage', 'name': title, 'url': canonical,
                            'inLanguage': 'en', 'isPartOf': {'@id': WEBSITE}})
    js = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    return (f'<title>{E(title)}</title><meta name="description" content="{E(desc)}">'
            f'<meta name="robots" content="{"index,follow" if index else "noindex,follow"}">'
            f'<link rel="canonical" href="{E(canonical)}"><meta property="og:type" content="website">'
            f'<meta property="og:site_name" content="HIGHH"><meta property="og:title" content="{E(title)}">'
            f'<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{E(canonical)}">'
            f'<meta property="og:image" content="{E(BASE + "/highh-share.png")}">'
            f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta property="og:image:alt" content="{E(BRAND_TITLE)}">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}">'
            f'<meta name="twitter:image" content="{E(BASE + "/highh-share.png")}">'
            f'<meta name="twitter:image:alt" content="{E(BRAND_TITLE)}">'
            f'<meta name="twitter:description" content="{E(desc)}">'
            f'<script type="application/ld+json">{js}</script>')


def page(title, desc, path, body, schema=None, index=True):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            + metadata(title, desc, path, schema, index)
            + '<link rel="icon" href="/highh-logo.png" type="image/png" sizes="192x192">'
              '<link rel="stylesheet" href="/seo-public.css"></head>'
              '<body><header><nav aria-label="Main navigation"><a href="/">HIGHH</a> · '
              '<a href="/problems/">Problems</a> · <a href="/topics/">Topics</a> · '
              '<a href="/difficulty/">Difficulty</a> · <a href="/guides/">Guides</a></nav></header>'
              '<main id="main">' + body + '</main><footer><a href="/">Practice workspace</a> · '
              '<a href="/about/">About HIGHH</a> · <a href="/discover/">Explore features</a></footer></body></html>')


def pagination(base, number, total):
    if total == 1:
        return ''
    candidates = sorted({1, total, *range(max(1, number-2), min(total, number+2)+1)})
    parts = []
    if number > 1:
        parts.append(f'<a href="{E(paged_path(base, number-1))}">Previous</a>')
    previous = 0
    for n in candidates:
        if previous and n > previous + 1:
            parts.append('<span>…</span>')
        if n == number:
            parts.append(f'<strong aria-current="page">{n}</strong>')
        else:
            parts.append(f'<a href="{E(paged_path(base, n))}">{n}</a>')
        previous = n
    if number < total:
        parts.append(f'<a href="{E(paged_path(base, number+1))}">Next</a>')
    return '<nav class="seo-pagination" aria-label="Problem pages">' + ' '.join(parts) + '</nav>'


def collection(label, desc, base, rows, number=1):
    path = paged_path(base, number)
    total = page_count(rows)
    subset = rows[(number-1)*PAGE_SIZE:number*PAGE_SIZE]
    title = label + (f' — Page {number}' if number != 1 else '') + ' | HIGHH'
    crumb = [('HIGHH', '/'), ('Problems', '/problems/')]
    if base != '/problems/':
        crumb.append((label, base))
    if number > 1:
        crumb.append((f'Page {number}', path))
    items = [{'@type': 'ListItem', 'position': (number-1)*PAGE_SIZE + i,
              'url': BASE + url(p), 'name': p['title']} for i, p in enumerate(subset, 1)]
    schema = graph({'@type': 'CollectionPage', 'name': title, 'url': BASE + path,
                    'description': desc, 'inLanguage': 'en', 'isPartOf': {'@id': WEBSITE},
                    'mainEntity': {'@type': 'ItemList', 'itemListElement': items}},
                   breadcrumbs(crumb))
    body = (crumb_html(crumb) + f'<h1>{E(label)}</h1><p>{E(desc)}</p><p>{len(rows):,} published problems.'
            + (f' Showing {(number-1)*PAGE_SIZE+1}–{(number-1)*PAGE_SIZE+len(subset)}.' if subset else '')
            + '</p>' + pagination(base, number, total) + '<ul class="seo-problems">'
            + ''.join(f'<li><a href="{E(url(p))}">{E(p["title"])}</a> <span>{E(p.get("difficulty", ""))}</span></li>' for p in subset)
            + '</ul>' + pagination(base, number, total)
            + '<p>Browse <a href="/topics/">topics</a> or <a href="/difficulty/">difficulty levels</a>. '
            'New to HIGHH? <a href="/guides/getting-started/">Start practicing</a> or '
            'read the <a href="/guides/test-cases/">test cases guide</a>.</p>')
    return page(title, desc, path, body, schema)


def detail(problem, rows):
    index = as_index(rows)
    path = url(problem)
    title = problem['title'] + ' — Coding Problem | HIGHH'
    text = problem.get('description') or ''
    summary = ' '.join(text.split())[:155] or 'Practice this coding problem on HIGHH.'
    topics = problem.get('topics') or []
    crumb = [('HIGHH', '/'), ('Problems', '/problems/'), (problem['title'], path)]
    resource = {'@type': 'LearningResource', '@id': BASE + path + '#problem', 'name': problem['title'],
                'description': summary, 'url': BASE + path, 'learningResourceType': 'Coding exercise',
                'inLanguage': 'en', 'publisher': {'@id': ORGANIZATION}, 'isPartOf': {'@id': WEBSITE}}
    if problem.get('difficulty'):
        resource['educationalLevel'] = problem['difficulty']
    if topics:
        resource['about'] = [{'@type': 'Thing', 'name': topic} for topic in topics]
    body = (crumb_html(crumb) + f'<article><h1>{E(problem["title"])}</h1>'
            + f'<p>Difficulty: {E(problem.get("difficulty") or "Not specified")}</p>'
            + (f'<p>Category: {E(problem["category"])}</p>' if problem.get('category') else '')
            + '<h2>Problem statement</h2><div class="statement">' + E(text) + '</div>'
            + f'<p><a class="cta" href="{E(path)}description/">Solve this problem on HIGHH</a></p></article>')
    if topics:
        body += '<section><h2>Practice these topics</h2>' + links(
            [('/topics/' + topic_id(t) + '/', t) for t in topics]) + '</section>'
    related = index.related(problem)
    if related:
        body += '<section><h2>Related coding problems</h2>' + links([(url(p), p['title']) for p in related]) + '</section>'
    return page(title, summary, path, body, graph(resource, breadcrumbs(crumb)))


def discovery(path, rows):
    index = as_index(rows)
    if path == '/discover/' or path == '/about/':
        about = path == '/about/'
        title = 'About HIGHH — Coding Practice & Competitive Programming' if about else 'Explore HIGHH — Coding & Software Engineering'
        desc = BRAND_DESCRIPTION if about else 'Explore HIGHH coding problems, design studios, engineering challenges, contests and the developer community.'
        body = f'<h1>{E(title)}</h1><p>{E(desc)}</p>'
        if about:
            body += (f'<p>The HIGHH public catalog currently contains {len(index.rows):,} published coding problems. '
                     'HIGHH is an educational coding practice platform for learners and developers who want to practice problem solving and software design.</p>'
                     '<h2>Who is HIGHH for?</h2><p>Students preparing for coding interviews, programmers practicing data structures and algorithms, and developers learning software design can use HIGHH for hands-on practice. The problem library, educational guides and interactive workspaces are different parts of the same platform.</p>'
                     '<h2>What can I practice on HIGHH?</h2>'
                     '<ul class="brand-features">'
                     '<li><a href="/problems/">Coding problems and DSA</a> — solve problems and review their difficulty, topics and public statements.</li>'
                     '<li><a href="/system-design/">High-level system design</a> — build architecture diagrams and explore traffic, storage and capacity trade-offs.</li>'
                     '<li><a href="/low-level-design/">Low-level design</a> — work through object-oriented design and class interactions.</li>'
                     '<li><a href="/engineering/">Engineering challenges</a> — practice implementation with project files and milestones.</li>'
                     '<li><a href="/guides/coding-contests/">Competitive programming</a> — learn timed problem-solving strategies, or open <a href="/battles/">coding battles</a>.</li>'
                     '<li><a href="/collaboration/">Collaborative coding</a> — create private pair-programming or interview rooms.</li>'
                     '<li><a href="/community/">Developer community</a> — discuss coding questions, share GitHub projects and work on software issues.</li>'
                     '</ul>'
                     '<h2>How do I get started?</h2><p>Browse the <a href="/problems/">public problem catalog</a>, choose a topic or difficulty, '
                     'and open a problem workspace. The workspace lets you choose a language, write code, run available test cases, '
                     'and submit solutions. Runtime availability depends on the judge configuration. Sign in to use account-specific features.</p>'
                     '<h2>What is the official HIGHH website?</h2><p>HIGHH is the coding platform hosted at '
                     f'<a href="{E(BASE + "/")}">{E(BASE + "/")}</a>. Use the official site to access the problem library and other workspaces.</p>'
                     + links([('/guides/getting-started/', 'Getting started with HIGHH'), ('/guides/test-cases/', 'Testing and debugging on HIGHH'), ('/guides/', 'Learning guides'), ('/discover/', 'Explore HIGHH features'), ('/pricing/', 'Subscription options')]))
        else:
            body += (f'<h2>Coding practice</h2><p>Choose from {len(index.rows):,} published problems; filter by topic or difficulty in the public catalog.</p>'
                     + links([('/problems/', 'Coding problems'), ('/topics/', 'Algorithm topics'), ('/difficulty/', 'Difficulty levels'), ('/guides/', 'Programming guides')])
                     + '<h2>Software engineering and competitive practice</h2><p>Use the system design studio for architecture, '
                     'low-level design for object interactions, and engineering projects for implementation practice. '
                     'Explore coding battles and collaboration through their interactive workspaces.</p>'
                     + links([(u, t) for u, (t, _) in SECTIONS.items() if u != '/'] + [('/contests/', 'Contest workspace'), ('/about/', 'About HIGHH')]))
        return page(title, desc, path, body,
                    graph({'@type': 'AboutPage' if about else 'WebPage', 'name': title, 'url': BASE + path,
                           'isPartOf': {'@id': WEBSITE}, 'about': {'@id': ORGANIZATION}}, breadcrumbs([('HIGHH', '/'), (title, path)])))
    if path == '/guides/':
        return page('Coding practice guides | HIGHH', 'Study programming and design fundamentals.', path,
                    '<h1>Programming and system design guides</h1>'
                    '<p>Use these HIGHH guides to learn a technique, work through examples and choose exercises to practice.</p>'
                    '<h2>Start practicing</h2>' + links([('/guides/' + key + '/', GUIDES[key][0]) for key in ('getting-started', 'test-cases', 'algorithm-complexity')])
                    + '<h2>Algorithms and software engineering</h2>' + links([('/guides/' + key + '/', guide[0]) for key, guide in GUIDES.items() if key not in ('getting-started', 'test-cases', 'algorithm-complexity')]))
    if path == '/topics/':
        return page('Coding topics | HIGHH', 'Browse exercises by algorithm and data structure.', path,
                    '<h1>Coding topics</h1>' + links([('/topics/' + key + '/', value + f' ({len(index.by_topic[key])})')
                    for key, value in sorted(index.topics.items(), key=lambda item: item[1].casefold())]))
    if path == '/difficulty/':
        return page('Coding problems by difficulty | HIGHH', 'Choose easy, medium or hard programming problems.', path,
                    '<h1>Coding problems by difficulty</h1>' + links([('/difficulty/' + key + '/', key.title() + f' ({len(group)})')
                    for key, group in index.by_difficulty.items()]))
    key = path.strip('/').split('/')[-1]
    if path.startswith('/guides/') and key in GUIDES:
        title, desc, target, sections = GUIDES[key]
        crumb = [('HIGHH', '/'), ('Guides', '/guides/'), (title, path)]
        body = (crumb_html(crumb) + f'<article><h1>{E(title)}</h1><p>{E(desc)}</p>'
                + ''.join(f'<section><h2>{E(question)}</h2><p>{E(answer)}</p></section>' for question, answer in sections)
                + f'<p><a class="cta" href="{E(target)}">Practice on HIGHH</a></p></article>'
                + '<h2>Related guides</h2>' + links([('/guides/' + k + '/', g[0]) for k, g in GUIDES.items() if k != key]))
        return page(title + ' | HIGHH', desc, path, body,
                    graph({'@type': 'LearningResource', 'name': title, 'url': BASE + path,
                           'description': desc, 'inLanguage': 'en', 'learningResourceType': 'Study guide',
                           'publisher': {'@id': ORGANIZATION}, 'isPartOf': {'@id': WEBSITE}}, breadcrumbs(crumb)))


def sitemap_document(paths, kind='urlset'):
    root = Element(kind, xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in paths:
        SubElement(SubElement(root, 'url' if kind == 'urlset' else 'sitemap'), 'loc').text = BASE + path
    return tostring(root, encoding='utf-8', xml_declaration=True)


def sitemap(rows):
    paths = all_paths(rows)
    if len(paths) <= SITEMAP_CHUNK:
        return sitemap_document(paths)
    return sitemap_document(['/sitemap-' + str(i) + '.xml' for i in range(1, (len(paths)+SITEMAP_CHUNK-1)//SITEMAP_CHUNK+1)], 'sitemapindex')


def llms(index):
    return ('# HIGHH\n\n> ' + BRAND_DESCRIPTION + '\n\n'
            f'HIGHH has {len(index.rows):,} published coding exercises in its current public catalog. '
            'The public problem statements and guides do not include hidden judge cases or account data.\n\n'
            '## Public resources\n'
            + '\n'.join(f'- [{title}]({BASE + route}): {desc}' for route, (title, desc) in SECTIONS.items())
            + f'\n- [About HIGHH]({BASE}/about/)\n- [Explore HIGHH]({BASE}/discover/)\n- [Problem catalog]({BASE}/problems/)\n'
              f'- [Topics]({BASE}/topics/)\n- [Difficulty]({BASE}/difficulty/)\n- [Sitemap]({BASE}/sitemap.xml)\n'
            + '\n## Learning guides\n' + '\n'.join(f'- [{title}]({BASE}/guides/{key}/): {desc}' for key, (title, desc, _, _) in GUIDES.items()) + '\n')


def send(h, body, mime='text/html; charset=utf-8', status=200):
    if isinstance(body, str):
        body = body.encode()
    etag = 'W/"' + hashlib.sha256(body).hexdigest() + '"'
    requested = getattr(h, 'headers', {}).get('If-None-Match', '')
    if status == 200 and (requested == '*' or any(tag.strip().removeprefix('W/') == etag.removeprefix('W/') for tag in requested.split(','))):
        h.send_response(304)
        h.send_header('ETag', etag)
        h.send_header('Cache-Control', 'public, max-age=0, must-revalidate')
        h.end_headers()
        return
    h.send_response(status)
    h.send_header('Content-Type', mime)
    h.send_header('Content-Length', str(len(body)))
    h.send_header('Cache-Control', 'public, max-age=0, must-revalidate')
    h.send_header('X-Content-Type-Options', 'nosniff')
    if status == 200:
        h.send_header('ETag', etag)
    else:
        h.send_header('X-Robots-Tag', 'noindex, follow')
    h.end_headers()
    h.wfile.write(body)


def redirect(h, path):
    h.send_response(308)
    h.send_header('Location', path)
    h.send_header('Content-Length', '0')
    h.end_headers()


def handle(h, db, path):
    shard = re.fullmatch(r'/sitemap-([1-9][0-9]{0,5})\.xml', path)
    if path not in ('/sitemap.xml', '/llms.txt') and not shard and not any(
            path == '/' + name or path.startswith('/' + name + '/') for name in ('discover', 'about', 'guides', 'topics', 'problems', 'difficulty')):
        return False
    index = CACHE.get(db)
    if path == '/sitemap.xml':
        send(h, sitemap(index), 'application/xml; charset=utf-8')
    elif shard:
        paths = all_paths(index)
        start = (int(shard[1])-1)*SITEMAP_CHUNK
        if len(paths) > SITEMAP_CHUNK and start < len(paths):
            send(h, sitemap_document(paths[start:start+SITEMAP_CHUNK]), 'application/xml; charset=utf-8')
        else:
            send(h, 'Sitemap not found', 'text/plain; charset=utf-8', status=404)
    elif path == '/llms.txt':
        send(h, llms(index), 'text/plain; charset=utf-8')
    else:
        normalized = path.rstrip('/') + '/'
        body = None
        canonical = normalized
        if normalized in ('/discover/', '/about/', '/guides/', '/topics/', '/difficulty/') or normalized in (
                '/guides/' + key + '/' for key in GUIDES):
            body = discovery(normalized, index)
        else:
            listing_match = re.fullmatch(r'(/problems/|/topics/[A-Za-z0-9_-]+/|/difficulty/(?:easy|medium|hard)/)(?:page/([1-9][0-9]{0,5})/)?', normalized)
            if listing_match:
                base, number = listing_match[1], int(listing_match[2] or 1)
                if base == '/problems/':
                    group, title, desc = index.rows, 'Coding problems', 'Browse public coding problems by topic and difficulty.'
                elif base.startswith('/topics/'):
                    key = base.strip('/').split('/')[-1]
                    group = index.by_topic.get(key)
                    title = index.topics.get(key, '') + ' coding problems'
                    desc = 'Practice ' + index.topics.get(key, '') + ' with coding exercises on HIGHH.'
                else:
                    level = base.strip('/').split('/')[-1]
                    group = index.by_difficulty[level]
                    title = level.title() + ' coding problems'
                    desc = 'Practice ' + level + ' coding problems on HIGHH.'
                if group is not None and number <= page_count(group):
                    canonical = paged_path(base, number)
                    body = collection(title, desc, base, group, number)
            else:
                match = re.fullmatch(r'/problems/([A-Za-z0-9_-]+)/', normalized)
                if match and match[1] in index.by_id:
                    body = detail(index.by_id[match[1]], index)
        if body is None:
            send(h, page('Page not found | HIGHH', 'Page not found.', path,
                         '<h1>Page not found</h1><a href="/problems/">Browse problems</a>', index=False), status=404)
        elif canonical != path:
            redirect(h, canonical)
        else:
            send(h, body)
    return True


def notify(paths):
    key = os.getenv('HIGHH_INDEXNOW_KEY', '')
    if not re.fullmatch(r'[A-Za-z0-9-]{8,128}', key):
        return False
    payload = {'host': urllib.parse.urlsplit(BASE).hostname, 'key': key,
               'keyLocation': BASE + '/' + key + '.txt', 'urlList': [BASE + p for p in paths]}
    request = urllib.request.Request('https://api.indexnow.org/indexnow', json.dumps(payload).encode(),
                                    {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=8) as response:
        return response.status in (200, 202)
