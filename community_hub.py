"""Bounded public developer community; reuses HIGHH's existing forum tables."""
import re
import time
from urllib.parse import parse_qs, urlsplit

import platform_api
from production import is_admin

KINDS = ('discussion', 'question', 'project', 'issue', 'profile')
CATEGORIES = ('Algorithms', 'Interview Experiences', 'Career', 'System Design', 'Projects',
              'AI', 'Competitive Programming', 'General Discussions')
PAGE = 20
COMMENTS = 40
IDENTIFIER = re.compile(r'[a-f0-9]{32}')
GITHUB_PART = r'[A-Za-z0-9_.-]{1,100}'


class Invalid(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def init(c):
    # Do not alter legacy tables or erase existing discussions.
    c.executescript("""
        create table if not exists community_details(post text primary key, kind text not null, github text not null, state text not null, accepted text);
        create table if not exists community_hidden(post text primary key, created integer not null);
        create table if not exists community_comment_hidden(comment text primary key, created integer not null);
        create table if not exists community_comment_reports(comment text,owner text,reason text,primary key(comment,owner));
        create index if not exists community_created_idx on community(created desc,id desc);
        create index if not exists community_category_created_idx on community(category,created desc,id desc);
        create index if not exists community_owner_created_idx on community(owner,created);
        create index if not exists community_comments_post_created_idx on comments(post,created,id);
        create index if not exists community_comments_owner_created_idx on comments(owner,created);
        create index if not exists community_saved_owner_idx on saved_posts(owner,post);
        create index if not exists community_details_kind_idx on community_details(kind,state,post);
    """)


def identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise Invalid('Invalid identifier')
    return value


def clean(value, field, limit, required=True):
    if not isinstance(value, str) or len(value) > limit or "\x00" in value or (required and not value.strip()):
        raise Invalid('Invalid ' + field)
    return value.strip()


def github_url(value, kind):
    value = clean(value, 'GitHub URL', 500, False)
    if not value:
        if kind == 'issue':
            raise Invalid('An issue or pull request URL is required')
        return ''
    try:
        parsed = urlsplit(value)
        # No credentials, ports, queries, fragments, redirects, arbitrary hosts,
        # or server-side fetching. Only direct canonical GitHub links.
        if parsed.scheme != 'https' or parsed.netloc != 'github.com' or parsed.query or parsed.fragment:
            raise ValueError
        path = parsed.path.rstrip('/')
        pattern = '/' + GITHUB_PART + '(?:/' + GITHUB_PART + '(?:/(?:issues|pull)/[1-9][0-9]{0,11})?)?'
        if not re.fullmatch(pattern, path) or any(x in ('.', '..') for x in path.split('/')):
            raise ValueError
        if kind == 'issue' and not re.fullmatch('/'+GITHUB_PART+'/'+GITHUB_PART+'/(?:issues|pull)/[1-9][0-9]{0,11}', path):
            raise ValueError
        if kind == 'project' and not re.fullmatch('/'+GITHUB_PART+'/'+GITHUB_PART, path):
            raise ValueError
        return 'https://github.com' + path
    except ValueError:
        raise Invalid('Use a direct HTTPS github.com profile, repository, issue or pull request URL')


def active(c, post):
    post = identifier(post)
    row = c.execute('select owner from community where id=? and not exists(select 1 from community_hidden where post=?)', (post, post)).fetchone()
    if not row:
        raise Invalid('Discussion not found', 404)
    return row[0]


def active_comment(c, post, comment):
    comment=identifier(comment)
    row=c.execute('select owner from comments where id=? and post=? and not exists(select 1 from community_comment_hidden h where h.comment=comments.id)',(comment,post)).fetchone()
    if not row: raise Invalid('Reply not found',404)
    return row[0]


def hide_comment(c, post, comment):
    c.execute('insert into community_comment_hidden values (?,?) on conflict(comment) do nothing',(comment,int(time.time())))
    # A previously accepted reply cannot remain accepted once removed.
    c.execute("update community_details set state='open',accepted=null where post=? and accepted=?",(post,comment))


def quota(c, table, owner, limit):
    # Fixed allowlist for table identifiers; an index bounds the recent range.
    if table not in ('community', 'comments'):
        raise ValueError('Unknown quota')
    count, = c.execute('select count(*) from '+table+' where owner=? and created>=?', (owner, int(time.time())-3600)).fetchone()
    if count >= limit:
        raise Invalid('Posting limit reached. Please try again later.', 429)


def _cursor(value):
    if not value:
        return None
    match = re.fullmatch(r'([0-9]{1,12}):([a-f0-9]{32})', value)
    if not match:
        raise Invalid('Invalid page cursor')
    return int(match[1]), match[2]


def _author(handle, display):
    # Existing public handles; omit private e-mail, avatar, and account keys.
    return {'handle': handle, 'display': display or handle}


def _post(row, owner):
    (pid, author, title, body, category, created, kind, github, state, accepted,
     handle, display, score, comments, vote, saved) = row
    return dict(id=pid, title=title, body=body, category=category, created=created,
                kind=kind, github=github, state=state, accepted=accepted,
                author=_author(handle, display), mine=bool(owner and author==owner),
                score=score, comments=comments, vote=vote, saved=bool(saved))


def _select(c, owner, conditions, params, limit, preview):
    # All filter predicates parameterized. Indexed chronological keyset paging
    # selects the bounded page first; counts/votes are calculated for that page.
    sql = """with page as (
        select p.id,p.owner,p.title,p.body,p.category,p.created,
               coalesce(d.kind,'discussion') as kind,coalesce(d.github,'') as github,
               coalesce(d.state,'open') as state,d.accepted
        from community p left join community_details d on d.post=p.id
        where not exists(select 1 from community_hidden h where h.post=p.id)
        """ + ''.join(' and '+x for x in conditions) + """
        order by p.created desc,p.id desc limit ?
    )
    select p.id,p.owner,p.title,"""+("substr(p.body,1,1600)" if preview else "p.body")+""",
           p.category,p.created,p.kind,p.github,p.state,p.accepted,
           coalesce(u.handle,p.owner),coalesce(u.display_name,p.owner),
           coalesce((select sum(r.value) from reactions r where r.post=p.id),0),
           (select count(*) from comments m where m.post=p.id and not exists(select 1 from community_comment_hidden h where h.comment=m.id)),
           coalesce((select r.value from reactions r where r.post=p.id and r.owner=?),0),
           exists(select 1 from saved_posts s where s.post=p.id and s.owner=?)
    from page p left join user_profiles u on u.name=p.owner
    order by p.created desc,p.id desc
    """
    return [_post(row, owner) for row in c.execute(sql, (*params,limit,owner,owner))]


def feed(c, owner, query):
    def one(name):
        return query.get(name, [''])[0]
    filters, params = [], []
    category, kind, state, saved, search = (one(x) for x in ('category','kind','state','saved','q'))
    if category:
        if category not in CATEGORIES: raise Invalid('Invalid category')
        filters.append('p.category=?'); params.append(category)
    if kind:
        if kind not in KINDS: raise Invalid('Invalid type')
        filters.append("coalesce(d.kind,'discussion')=?"); params.append(kind)
    if state:
        if state not in ('open','resolved'): raise Invalid('Invalid status')
        filters.extend(("coalesce(d.kind,'discussion') in ('question','issue')", "coalesce(d.state,'open')=?")); params.append(state)
    if saved:
        if saved!='1': raise Invalid('Invalid saved filter')
        if not owner: raise Invalid('Sign in first',401)
        filters.append('exists(select 1 from saved_posts s where s.post=p.id and s.owner=?)'); params.append(owner)
    if search:
        search = clean(search,'search',150).lower().replace('!','!!').replace('%','!%').replace('_','!_')
        filters.append("(lower(p.title) like ? escape '!' or lower(p.body) like ? escape '!')")
        params.extend(('%'+search+'%',)*2)
    cursor = _cursor(one('cursor'))
    if cursor:
        filters.append('(p.created<? or (p.created=? and p.id<?))')
        params.extend((cursor[0],cursor[0],cursor[1]))
    rows = _select(c, owner, filters, params, PAGE+1, True)
    return {'items':rows[:PAGE], 'next':str(rows[PAGE-1]['created'])+':'+rows[PAGE-1]['id'] if len(rows)>PAGE else None}


def detail(c, owner, post):
    active(c,post)
    return _select(c,owner,['p.id=?'],[post],1,False)[0]


def comments(c, owner, post, query):
    active(c,post)
    cursor = _cursor(query.get('cursor',[''])[0])
    clause, params = '', [post]
    if cursor:
        clause=' and (m.created>? or (m.created=? and m.id>?))'
        params.extend((cursor[0],cursor[0],cursor[1]))
    rows=[]
    for mid,parent,author,body,created,handle,display,reply_to in c.execute("""select m.id,m.parent,m.owner,m.body,m.created,coalesce(u.handle,m.owner),coalesce(u.display_name,m.owner),coalesce(pu.handle,pm.owner)
        from comments m left join user_profiles u on u.name=m.owner
        left join comments pm on pm.id=m.parent and pm.post=m.post and not exists(select 1 from community_comment_hidden ph where ph.comment=pm.id)
        left join user_profiles pu on pu.name=pm.owner
        where m.post=? and not exists(select 1 from community_comment_hidden h where h.comment=m.id)"""+clause+' order by m.created,m.id limit ?',(*params,COMMENTS+1)):
        rows.append(dict(id=mid,parent=parent,body=body,created=created,author=_author(handle,display),reply_to=reply_to,mine=bool(owner and author==owner)))
    return {'items':rows[:COMMENTS], 'next':str(rows[COMMENTS-1]['created'])+':'+rows[COMMENTS-1]['id'] if len(rows)>COMMENTS else None}


def create(c, owner, p):
    kind=p.get('kind','discussion')
    if kind not in KINDS or p.get('category') not in CATEGORIES: raise Invalid('Invalid category or type')
    pid=identifier(p.get('id'))
    title=clean(p.get('title'),'title',200)
    body=clean(p.get('body'),'body',20000)
    github=github_url(p.get('github',''),kind)
    existing=c.execute('select owner,title,body,category from community where id=?',(pid,)).fetchone()
    if existing:
        meta=c.execute('select kind,github from community_details where post=?',(pid,)).fetchone()
        if tuple(existing)!=(owner,title,body,p['category']) or meta!=(kind,github):
            raise Invalid('Request ID already used',409)
        return detail(c,owner,pid),200
    quota(c,'community',owner,12)
    now=int(time.time())
    c.execute('insert into community values (?,?,?,?,?,?)',(pid,owner,title,body,p['category'],now))
    c.execute('insert into community_details values (?,?,?,?,?)',(pid,kind,github,'open',None))
    return detail(c,owner,pid),201


def handle(c,h,path,p):
    try:
        owner=platform_api.user(c,h)
        method=h.command
        query=parse_qs(urlsplit(h.path).query)
        if method=='GET':
            if path==['feed']: return h.reply(feed(c,owner,query))
            if len(path)==2 and path[0]=='post': return h.reply(detail(c,owner,path[1]))
            if len(path)==2 and path[0]=='comments': return h.reply(comments(c,owner,path[1],query))
            raise Invalid('Unknown community endpoint',404)
        if method!='POST' or len(path)!=1: raise Invalid('Unknown community endpoint',404)
        if not owner: raise Invalid('Sign in first',401)
        if not isinstance(p,dict): raise Invalid('Invalid request')
        # Serialize mutations with existing DB transaction machinery. PostgreSQL
        # adapter maps BEGIN IMMEDIATE to a transaction advisory lock.
        c.execute('begin immediate')
        action=path[0]
        if action=='post':
            result,code=create(c,owner,p)
            c.commit()
            return h.reply(result,code)
        pid=identifier(p.get('post'))
        author=active(c,pid)
        if action=='comment':
            mid=identifier(p.get('id'))
            body=clean(p.get('body'),'comment',10000)
            parent=p.get('parent')
            if parent is not None:
                active_comment(c,pid,parent)
            old=c.execute('select post,parent,owner,body from comments where id=?',(mid,)).fetchone()
            if old:
                if tuple(old)!=(pid,parent,owner,body): raise Invalid('Request ID already used',409)
                active_comment(c,pid,mid)
            else:
                quota(c,'comments',owner,60)
                c.execute('insert into comments values (?,?,?,?,?,?)',(mid,pid,parent,owner,body,int(time.time())))
            result={'ok':True,'id':mid}
        elif action=='vote':
            value=p.get('value')
            if type(value) is not int or value not in (-1,0,1): raise Invalid('Invalid vote')
            if value==0: c.execute('delete from reactions where post=? and owner=?',(pid,owner))
            else:c.execute('insert into reactions values (?,?,?) on conflict(post,owner) do update set value=excluded.value',(pid,owner,value))
            result={'ok':True,'vote':value,'score':c.execute('select coalesce(sum(value),0) from reactions where post=?',(pid,)).fetchone()[0]}
        elif action=='save':
            value=p.get('saved')
            if type(value) is not bool: raise Invalid('Invalid save state')
            if value:c.execute('insert into saved_posts values (?,?) on conflict(post,owner) do nothing',(pid,owner))
            else:c.execute('delete from saved_posts where post=? and owner=?',(pid,owner))
            result={'ok':True,'saved':value}
        elif action=='report':
            reason=clean(p.get('reason'),'report reason',1000)
            c.execute('insert into reports values (?,?,?) on conflict(post,owner) do update set reason=excluded.reason',(pid,owner,reason))
            result={'ok':True}
        elif action in ('report-comment','hide-comment'):
            mid=identifier(p.get('comment'))
            commenter=active_comment(c,pid,mid)
            if action=='report-comment':
                reason=clean(p.get('reason'),'report reason',1000)
                c.execute('insert into community_comment_reports values (?,?,?) on conflict(comment,owner) do update set reason=excluded.reason',(mid,owner,reason))
            else:
                if owner!=commenter: raise Invalid('Only the reply author can remove it',403)
                hide_comment(c,pid,mid)
            result={'ok':True}
        elif action=='status':
            if owner!=author: raise Invalid('Only the author can change issue status',403)
            state=p.get('state'); accepted=p.get('accepted')
            if state not in ('open','resolved'): raise Invalid('Invalid status')
            meta=c.execute('select kind from community_details where post=?',(pid,)).fetchone()
            if not meta or meta[0] not in ('question','issue'): raise Invalid('This post has no resolution status')
            if accepted is not None:
                if state!='resolved': raise Invalid('Accepted reply requires resolved status')
                try: active_comment(c,pid,accepted)
                except Invalid: raise Invalid('Accepted reply must belong to this discussion')
            c.execute('update community_details set state=?,accepted=? where post=?',(state,accepted,pid))
            result={'ok':True}
        elif action=='hide':
            if owner!=author: raise Invalid('Only the author can remove this post',403)
            c.execute('insert into community_hidden values (?,?) on conflict(post) do nothing',(pid,int(time.time())))
            result={'ok':True}
        else: raise Invalid('Unknown community endpoint',404)
        c.commit()
        return h.reply(result)
    except Invalid as exc:
        c.rollback()
        return h.reply({'error':str(exc)},exc.status)


def moderate(c,h,path,p):
    if not is_admin(h): return h.reply({'error':'Forbidden'},403)
    try:
        if h.command=='GET' and path==['reports']:
            rows=c.execute("""select r.post,r.reason,coalesce(u.handle,r.owner),p.title
                from reports r join community p on p.id=r.post left join user_profiles u on u.name=r.owner
                where not exists(select 1 from community_hidden x where x.post=p.id)
                order by p.created desc,p.id desc,r.owner limit 100""")
            return h.reply([dict(post=post,reason=reason,reporter=reporter,title=title) for post,reason,reporter,title in rows])
        if h.command=='GET' and path==['comment-reports']:
            rows=c.execute("""select m.post,r.comment,r.reason,coalesce(u.handle,r.owner),substr(m.body,1,500)
                from community_comment_reports r join comments m on m.id=r.comment left join user_profiles u on u.name=r.owner
                where not exists(select 1 from community_hidden x where x.post=m.post)
                and not exists(select 1 from community_comment_hidden x where x.comment=m.id)
                order by m.created desc,m.id desc,r.owner limit 100""")
            return h.reply([dict(post=post,comment=comment,reason=reason,reporter=reporter,body=body) for post,comment,reason,reporter,body in rows])
        if h.command=='POST' and path==['hide-comment']:
            if not isinstance(p,dict): raise Invalid('Invalid request')
            pid=identifier(p.get('post')); mid=identifier(p.get('comment'))
            c.execute('begin immediate')
            active(c,pid); active_comment(c,pid,mid)
            hide_comment(c,pid,mid)
            c.commit()
            return h.reply({'ok':True})
        if h.command=='POST' and path==['hide']:
            if not isinstance(p,dict): raise Invalid('Invalid request')
            pid=identifier(p.get('post'))
            c.execute('begin immediate')
            active(c,pid)
            c.execute('insert into community_hidden values (?,?) on conflict(post) do nothing',(pid,int(time.time())))
            c.commit()
            return h.reply({'ok':True})
        raise Invalid('Unknown moderation endpoint',404)
    except Invalid as exc:
        c.rollback()
        return h.reply({'error':str(exc)},exc.status)
