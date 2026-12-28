# HIGHH-Bulk-200

200 questions (60 Easy, 100 Medium, 40 Hard), 40 test cases each (3 public, 37 hidden), 8,000 in total.
Needs Python 3.10+. PostgreSQL also needs `pip install "psycopg[binary]"`.

## Install
Unzip inside the HIGHH project folder, so that `HIGHH/HIGHH-Bulk-200/` exists. No existing file is changed.

    cd HIGHH
    unzip HIGHH-Bulk-200.zip
    cd HIGHH-Bulk-200
    python3 validate_questions.py --project ..                       # structure, hashes, clashes with catalog.json
    python3 validate_questions.py --project .. --execute --brute     # re-run all solutions (a few minutes)

On Windows use `py` in place of `python3`.

## Import
Every command is a dry run until you add `--apply`. Start HIGHH once first so the database exists.

Local or self-hosted SQLite (`$HIGHHX_DB_PATH`, otherwise `<project>/judge.sqlite3`):

    python3 import_questions.py --project ..
    python3 import_questions.py --project .. --apply

PostgreSQL:

    export HIGHHX_DATABASE_URL='postgresql://USER:PASSWORD@HOST:5432/DBNAME'
    python3 import_questions.py --apply

Hosted site where you cannot reach the database (for example Render's free plan):

    export ADMIN_KEY='your production admin key'
    python3 import_questions.py --api https://your-site.example
    python3 import_questions.py --api https://your-site.example --apply

PowerShell: `$env:ADMIN_KEY='...'`. Do not edit problems in the admin panel while an API import is running,
because the site's admin endpoint overwrites by id.

Options: `--difficulty Easy|Medium|Hard`, `--limit N`, `--batch-size 25`, `--draft`, `--republish`,
`--skip-conflicts`, `--no-backup`.

Behaviour: existing rows are never overwritten by an import. Identical questions are skipped. A clash of id,
title, slug or description is reported and nothing is written. Each batch is one transaction (database modes).
SQLite imports first make `<database>.bak-<time>`, which contains user data, so keep it private.

## Roll back

    python3 rollback_questions.py --project ..              # dry run, newest journal
    python3 rollback_questions.py --project .. --apply
    python3 rollback_questions.py --api https://your-site.example --apply            # unpublishes
    python3 rollback_questions.py --api https://your-site.example --delete --apply   # deletes

Add `--journal import_journal/FILE.json` or `--batch N` to choose. Edited questions are kept.
In database mode, a question referenced by submissions, contests or lists is unpublished, not deleted.
The API cannot check that, so it unpublishes unless you pass `--delete`.
Keep `import_journal/`: rollback depends on it.

## Before importing to production
* **Snapshot size.** With Appwrite snapshots, HIGHH refuses a database over 5 MB gzipped. The catalog plus
  all 200 questions measured 2.7 MB gzipped with no user data. Check your current size first. The SQLite
  dry run warns you; API mode cannot. `--difficulty` lets you import a part.
* **Private files.** `private_testcases/` and `reference_solutions/` must never go into `frontend/` or a
  public GitHub repository. The importer stores hidden cases in the database and never stores solutions.
* **Weekly contests and the daily problem** may start picking the new questions once published.

## Format and limits
* Questions use HIGHH's `stdin` mode with the `exact` checker: read standard input, print the answer.
  This lets all eight starter languages work. (Much of the existing catalog uses `class Solution` style.)
* HIGHH has no per-question time or memory limit. `time_limit_ms` and `memory_limit_mb` describe the
  judge's defaults and are not separately enforced.
* "Space" in editorials means extra space beyond the input.
* Reference solutions suit the stated constraints; a few are not the asymptotically best known method.
* Constraints are sized for the judge's 64 KiB-per-case limit and the snapshot limit, so passing the tests
  does not prove that a solution has the intended complexity.
* The questions are newly written around standard DSA techniques. They were checked for duplicates within
  this package and against `catalog.json`, not against other websites.
* Difficulty ratings are estimates.

## How the tests were verified
All 8,000 expected outputs come from running the reference solutions, and were re-run both with CPython and
with HIGHH's WASM Python runtime. A second, separately written checker agrees on 4,600 cases (the examples
and the small ones). The other 3,400 medium and large cases have no independent cross-check.
Files under `reference_solutions/checkers/` are those checkers.
