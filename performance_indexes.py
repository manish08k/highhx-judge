"""Additive indexes for existing query shapes (SQLite / PostgreSQL).

Run after all application tables exist. No data migration or destructive DDL.
"""
INDEXES = (
    ('highh_submissions_owner_created', 'submissions', 'name, created DESC, id'),
    ('highh_submissions_contest_created', 'submissions', 'contest, created, id'),
    ('highh_submissions_contest_recent', 'submissions', 'contest, created DESC, id'),
    ('highh_submissions_owner_problem_lang', 'submissions', 'name, problem, language, created DESC'),
    ('highh_ratings_owner_created', 'ratings18', 'name, created'),
    ('highh_ratings_contest', 'ratings18', 'contest'),
    ('highh_posts_problem', 'posts', 'problem'),
    ('highh_battle_queue_ranked_joined', 'battle_queue', 'ranked, joined'),
    ('highh_battle_queue_seen', 'battle_queue', 'seen'),
    ('highh_battle_match_state_deadline', 'battle_match', 'state, deadline'),
    ('highh_battle_match_a_state', 'battle_match', 'a, state, deadline DESC'),
    ('highh_battle_match_b_state', 'battle_match', 'b, state, deadline DESC'),
    ('highh_battle_rating_rank', 'battle_rating', 'rating DESC, name'),
    ('highh_friendships_b', 'friendships', 'b'),
    ('highh_lld_owner', 'lld_submissions', 'owner'),
    ('highh_contests_start', 'contests', 'start'),
)


def init(c):
    for name, table, columns in INDEXES:
        c.execute(f'create index if not exists {name} on {table} ({columns})')
