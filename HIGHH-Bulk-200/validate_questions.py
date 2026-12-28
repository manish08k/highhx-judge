#!/usr/bin/env python3
"""Validate the question bank. --execute re-runs every reference solution on every test case."""
import argparse, collections, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import bulk_common as bc

REQUIRED = bc.STORED + ('public_testcases',)
STARTERS = {'python', 'javascript', 'typescript', 'c', 'cpp', 'java', 'rust', 'go'}

def structural_errors(manifest, bank):
    err = []
    counts = collections.Counter(q['difficulty'] for _, q, _ in bank)
    if len(bank) != 200 or counts != {'Easy': 60, 'Medium': 100, 'Hard': 40}:
        err.append(f'expected 60/100/40 questions, found {dict(counts)}')
    seen = collections.defaultdict(set)
    total = 0
    for meta, q, private in bank:
        pid = q.get('id', '?')
        missing = [k for k in REQUIRED if k not in q or q[k] in ('', [], {}, None)]
        if missing: err.append(f'{pid}: missing {missing}'); continue
        public, hidden = q['public_testcases'], private['testcases']
        cases = public + hidden
        total += len(cases)
        if len(public) != 3 or len(hidden) != 37: err.append(f'{pid}: needs 3 public and 37 hidden cases')
        for key, value in (('id', pid), ('slug', q['slug']), ('title', bc.norm(q['title'])),
                           ('description', bc.norm(q['description'])),
                           ('tests', bc.norm(json.dumps([[c['input'], c['output']] for c in cases])))):
            if value in seen[key]: err.append(f'{pid}: duplicate {key}')
            seen[key].add(value)
        if len({c['input'] for c in cases}) != len(cases): err.append(f'{pid}: repeated test input')
        if [(e['input'], e['output']) for e in q['examples']] != [(c['input'], c['output']) for c in public]:
            err.append(f'{pid}: examples differ from public cases')
        if set(q['starter']) != STARTERS: err.append(f'{pid}: starter languages incomplete')
        if len(q['hints']) != 3: err.append(f'{pid}: needs 3 hints')
        sizes = [len(c['input'].encode()) for c in cases]
        if max(sizes) > 65536 or sum(sizes) > 2 * 1024 * 1024: err.append(f'{pid}: exceeds judge input limits')
        if any(not c['output'] or len(c['output'].encode()) >= 65536 for c in cases): err.append(f'{pid}: empty or oversized output')
        if sum(len(c['output'].encode()) for c in cases) > 2_000_000: err.append(f'{pid}: total output too large')
        if len(json.dumps(bc.to_record(q, private))) > 3_900_000: err.append(f'{pid}: too large for the admin API')
    if total != 8000: err.append(f'expected 8000 test cases, found {total}')
    return err

def run_native(code_path, stdin):
    r = subprocess.run([sys.executable, str(code_path)], input=stdin, capture_output=True, text=True, timeout=60)
    return r.stdout.strip() if r.returncode == 0 else f'<error {r.stderr[-200:]}>'

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project', help='HIGHH folder: also check ids and titles against its catalog.json')
    ap.add_argument('--execute', action='store_true', help='run reference solutions on all cases')
    ap.add_argument('--brute', action='store_true', help='also run the independent checkers on the small cases')
    ap.add_argument('--engine', choices=('native', 'wasm'), default='native', help='wasm uses the HIGHH production Python runtime')
    ap.add_argument('--workers', type=int, default=os.cpu_count() or 2)
    args = ap.parse_args()
    manifest, bank = bc.load_bank()
    errors = structural_errors(manifest, bank)
    if args.project:
        catalog = bc.read_json(Path(args.project) / 'catalog.json')
        ids = {p['id'] for p in catalog}; titles = {bc.norm(p['title']) for p in catalog}
        errors += [f'{q["id"]}: collides with catalog.json' for _, q, _ in bank if q['id'] in ids or bc.norm(q['title']) in titles]
    print(f'Structure: {len(bank)} questions, {sum(3 + len(p["testcases"]) for _, _, p in bank)} test cases, {len(errors)} errors')
    if args.execute or args.brute:
        runner = None
        if args.engine == 'wasm':
            if not args.project: ap.error('--engine wasm needs --project')
            os.environ['HIGHHX_WASM_ENABLED'] = '1'
            sys.path.insert(0, str(Path(args.project).resolve()))
            import wasm_runner
            if not wasm_runner.available(): raise SystemExit('WASM runtime not installed in that project (see build-render.sh).')
            runner = wasm_runner
        done = 0
        with ThreadPoolExecutor(args.workers) as pool:
            for meta, q, private in bank:
                cases = q['public_testcases'] + private['testcases']
                jobs = []
                if args.execute:
                    path = bc.ROOT / meta['reference_file']
                    if runner:
                        code = path.read_text(encoding='utf-8')
                        rows = runner.execute_batch([(code, c['input']) for c in cases])
                        results = [r[1].strip() if r[0] == 'finished' else f'<{r[0]} {r[1][-200:]}>' for r in rows]
                    else:
                        results = list(pool.map(lambda c: run_native(path, c['input']), cases))
                    jobs.append(('reference', cases, results))
                if args.brute:
                    path = bc.ROOT / 'reference_solutions' / 'checkers' / f'{q["id"]}.py'
                    small = [c for c in cases if c.get('brute_checked', True)]
                    jobs.append(('checker', small, list(pool.map(lambda c: run_native(path, c['input']), small))))
                for label, group, results in jobs:
                    for i, (case, got) in enumerate(zip(group, results)):
                        done += 1
                        if got != case['output'].strip(): errors.append(f'{q["id"]}: {label} mismatch on case {i}: {got[:120]}')
                print(f'\r  {done} executions, {len(errors)} errors', end='', flush=True)
        print()
    for e in errors[:40]: print('  ' + e)
    print('PASSED' if not errors else f'FAILED with {len(errors)} errors')
    return 1 if errors else 0

if __name__ == '__main__':
    sys.exit(main())
