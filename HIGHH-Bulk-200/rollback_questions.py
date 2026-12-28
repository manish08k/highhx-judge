#!/usr/bin/env python3
"""Undo an import using its journal. Dry run unless --apply is given.

Only rows that still match what was imported are touched. A question that users
have activity on is unpublished rather than deleted, so their data is preserved."""
import argparse, sys
import bulk_common as bc

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    bc.add_target_arguments(ap)
    ap.add_argument('--journal', help='journal file (default: newest in import_journal/)')
    ap.add_argument('--batch', type=int, help='roll back only this batch number')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--delete', action='store_true', help='API mode: delete instead of unpublish (the API cannot check for user activity)')
    args = ap.parse_args()
    found = sorted(bc.JOURNALS.glob('import-*.json'), key=lambda p: p.stat().st_mtime)
    path = args.journal or (found[-1] if found else None)
    if not path: raise SystemExit('No import journal found.')
    journal = bc.read_json(path)
    items = [i for b in journal['batches'] if args.batch in (None, b['n']) for i in b['items']]
    store = bc.open_store(args)
    if store.describe()['kind'] != journal['target']['kind']:
        raise SystemExit(f'This journal was made against a {journal["target"]["kind"]} target.')
    existing = store.existing()
    mine, missing, changed = [], 0, []
    for item in items:
        row = existing.get(item['id'])
        if row is None: missing += 1
        elif bc.digest(row) != item['sha']: changed.append(item['id'])
        else: mine.append(item['id'])
    used = store.references(mine)
    if used is None: used = set() if args.delete else set(mine)
    remove = [i for i in mine if i not in used]
    hide = [i for i in mine if i in used and existing[i].get('published')]
    print(f'Journal: {path}')
    print(f'Delete: {len(remove)}   unpublish: {len(hide)}   edited since import (kept): {len(changed)}   not present: {missing}')
    for pid in changed[:10]: print(f'  kept (edited): {pid}')
    if not args.apply:
        print('Dry run: nothing was changed. Add --apply.'); return 0
    saved = store.backup()
    if saved: print(f'Backup written: {saved}')
    for pid in remove: store.delete(pid)
    for pid in hide: store.update({**existing[pid], 'published': False})
    print('Rollback complete.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
