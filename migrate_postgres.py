"""Offline migration into an EMPTY PostgreSQL database. Never overwrites rows."""
import os, sqlite3, sys
from contextlib import closing
from postgres_repository import Connection, ORDERED
from psycopg import connect, sql

def migrate(path, url):
    with closing(sqlite3.connect('file:'+os.path.abspath(path)+'?mode=ro', uri=True)) as src, connect(url) as dst:
        if dst.execute("select 1 from information_schema.tables where table_schema=current_schema() limit 1").fetchone():
            raise RuntimeError('Target schema must be empty')
        adapter = Connection(dst)
        for table, ddl in src.execute("select name,sql from sqlite_master where type='table' and name not like 'sqlite_%'"):
            adapter.execute(ddl.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS ', 1))
            cols = [r[1] for r in src.execute('pragma table_info('+ '"'+table.replace('"','""')+'"'+')')]
            if table in ORDERED: cols.append('rowid')
            identifiers = sql.SQL(',').join(map(sql.Identifier, cols))
            query = sql.SQL('insert into {} ({}) values ({})').format(sql.Identifier(table), identifiers, sql.SQL(',').join(sql.Placeholder() for _ in cols))
            rows = src.execute('select '+','.join('"'+c.replace('"','""')+'"' for c in cols)+' from "'+table.replace('"','""')+'"')
            count=0
            with dst.cursor() as cur:
                while batch := rows.fetchmany(500):
                    cur.executemany(query,batch); count+=len(batch)
            assert dst.execute(sql.SQL('select count(*) from {}').format(sql.Identifier(table))).fetchone()[0]==count
            for col in cols:
                seq=dst.execute('select pg_get_serial_sequence(%s,%s)',(table,col)).fetchone()[0]
                if seq:
                    maximum=dst.execute(sql.SQL('select max({}) from {}').format(sql.Identifier(col),sql.Identifier(table))).fetchone()[0]
                    if maximum is not None: dst.execute('select setval(%s,%s,true)',(seq,maximum))
            print(table,count)
        for ddl, in src.execute("select sql from sqlite_master where type='index' and sql is not null"):
            adapter.execute(ddl)
    print('Migration committed')

if __name__=='__main__': migrate(sys.argv[1],os.environ['HIGHHX_DATABASE_URL'])
