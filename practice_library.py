"""Versioned curated catalog migration; preserve historical problem IDs."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def seed(c):
    key = 'curated-catalog-v2'
    if c.execute('select 1 from settings where key=?', (key,)).fetchone():
        return
    for pid, raw in c.execute("select id,data from problems where id glob 'hhx-drill-*'").fetchall():
        p = json.loads(raw)
        p['published'] = False
        c.execute('update problems set data=? where id=?', (json.dumps(p), pid))
    problems = [json.loads((ROOT/'default-problem.json').read_text())] + json.loads((ROOT/'catalog.json').read_text())
    for p in problems:
        c.execute('insert into problems values (?,?) on conflict(id) do update set data=excluded.data', (p['id'], json.dumps(p)))
    c.execute('insert into settings values (?)', (key,))
