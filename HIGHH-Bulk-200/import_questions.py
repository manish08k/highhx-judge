#!/usr/bin/env python3
"""Bulk-insert the question bank into HIGHH. Dry run unless --apply is given."""
import argparse, gzip, json, sys, time
import bulk_common as bc
from validate_questions import structural_errors

def plan(records, existing, republish):
    titles = {bc.norm(d.get('title')): i for i, d in existing.items()}
    slugs = {bc.norm(d.get('slug') or i): i for i, d in existing.items()}
    texts = {bc.norm(d.get('description')): i for i, d in existing.items() if d.get('description')}
    new, same, restore, clash = [], [], [], []
    for r in records:
        old = existing.get(r['id'])
        if old is not None:
            if bc.digest(old) != bc.digest(r): clash.append((r['id'], 'id already used by different content'))
            elif republish and r['published'] and not old.get('published'): restore.append(r)
            else: same.append(r['id'])
            continue
        other = titles.get(bc.norm(r['title'])) or slugs.get(bc.norm(r['slug'])) or texts.get(bc.norm(r['description']))
        if other: clash.append((r['id'], f'duplicate title, slug or description of existing problem "{other}"'))
        else: new.append(r)
    return new, same, restore, clash

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    bc.add_target_arguments(ap)
    ap.add_argument('--apply', action='store_true', help='write changes (otherwise dry run)')
    ap.add_argument('--batch-size', type=int, default=25)
    ap.add_argument('--difficulty', choices=bc.LEVELS)
    ap.add_argument('--limit', type=int, help='import at most this many new questions')
    ap.add_argument('--draft', action='store_true', help='import unpublished')
    ap.add_argument('--republish', action='store_true', help='publish identical questions that are unpublished')
    ap.add_argument('--skip-conflicts', action='store_true', help='import the rest even if some conflict')
    ap.add_argument('--no-backup', action='store_true', help='skip the automatic SQLite backup')
    args = ap.parse_args()
    if args.batch_size < 1: ap.error('--batch-size must be at least 1')

    manifest, bank = bc.load_bank()
    errors = structural_errors(manifest, bank)
    if errors: raise SystemExit('Validation failed:\n  ' + '\n  '.join(errors[:20]))
    records = [bc.to_record(q, p, args.draft) for _, q, p in bank if not args.difficulty or q['difficulty'] == args.difficulty]

    store = bc.open_store(args)
    existing = store.existing()
    new, same, restore, clash = plan(records, existing, args.republish)
    if args.limit is not None: new = new[:args.limit]
    print(f'Target: {store.describe()}')
    print(f'Existing problems: {len(existing)}')
    print(f'To insert: {len(new)}   already imported: {len(same)}   to republish: {len(restore)}   conflicts: {len(clash)}')
    for pid, why in clash[:20]: print(f'  conflict {pid}: {why}')
    payload = json.dumps(new).encode()
    print(f'New data: {len(payload)/1e6:.1f} MB ({len(gzip.compress(payload))/1e6:.2f} MB gzipped)')
    if store.kind == 'sqlite' and new:
        total = store.size_estimate(payload)
        if total > 5_000_000:
            print(f'WARNING: database would be about {total/1e6:.1f} MB gzipped. HIGHH\'s Appwrite snapshot limit is 5 MB.')
    if store.kind == 'api':
        print('Note: if this site uses Appwrite snapshots, the whole database must stay under 5 MB gzipped.')
    if clash and not args.skip_conflicts:
        print('Nothing was written. Resolve the conflicts or use --skip-conflicts.'); return 2
    if not args.apply:
        print('Dry run: nothing was written. Add --apply to import.'); return 0
    if not new and not restore:
        print('Nothing to do.'); return 0

    if not args.no_backup:
        saved = store.backup()
        if saved: print(f'Backup written: {saved}  (contains user data; keep it private)')
    journal_path = bc.JOURNALS / f'import-{time.strftime("%Y%m%d-%H%M%S")}-{time.time_ns()%10**6}.json'
    journal = {'package': manifest['package'], 'target': store.describe(), 'batches': []}
    inserted = 0
    for start in range(0, len(new), args.batch_size):
        chunk = new[start:start + args.batch_size]
        entry = {'n': len(journal['batches']) + 1, 'status': 'pending', 'items': [{'id': r['id'], 'sha': bc.digest(r)} for r in chunk]}
        journal['batches'].append(entry); bc.write_json(journal_path, journal)   # recorded before writing
        try:
            store.insert(chunk)
        except (Exception, KeyboardInterrupt, SystemExit) as e:
            print(f'Batch {entry["n"]} failed: {e}\nEarlier batches are committed. Undo with:\n  python rollback_questions.py --journal {journal_path} --apply')
            return 1
        entry['status'] = 'committed'; bc.write_json(journal_path, journal)
        inserted += len(chunk)
        print(f'  batch {entry["n"]}: {inserted}/{len(new)}', flush=True)
    for r in restore: store.update(r)
    after = store.existing()
    bad = [r['id'] for r in new + restore if r['id'] not in after or bc.digest(after[r['id']]) != bc.digest(r)]
    if bad:
        print(f'Verification FAILED for {len(bad)} questions, e.g. {bad[:3]}'); return 1
    print(f'Done. Inserted {inserted}, republished {len(restore)}. Read-back verified.')
    if new: print(f'Rollback journal: {journal_path}')
    return 0

if __name__ == '__main__':
    sys.exit(main())
