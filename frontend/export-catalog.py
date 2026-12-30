"""Export public problem summaries only; run before deploying Vercel."""
import json
from pathlib import Path
from urllib.request import urlopen

root = Path(__file__).resolve().parent
with urlopen('https://highhx-judge-api.onrender.com/api/problem-index', timeout=180) as response:
    raw = json.load(response)
if not isinstance(raw, list) or not raw:
    raise SystemExit('Empty or invalid catalog; existing files preserved')
fields = ('id', 'title', 'difficulty', 'topics', 'category', 'rating', 'slug')
rows = []
for item in raw:
    if not isinstance(item, dict) or not all(isinstance(item.get(k), str) for k in ('id','title','difficulty')):
        raise SystemExit('Invalid catalog item')
    rows.append({k: item[k] for k in fields if k in item})
if len({p['id'] for p in rows}) != len(rows):
    raise SystemExit('Duplicate IDs')
for name, data in [('highh-first-page.txt', rows[:100]), ('highh-rest.txt', rows[100:])]:
    target = root / name
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    temp.replace(target)
print(f'Exported {len(rows)} public summaries; first page {min(100,len(rows))}')
