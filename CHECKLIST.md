# V18 checklist
Checked = verified by automated unit test for the stated feature. Partial = new code, not end-to-end verified. Unchecked = not verified; may already exist in V17.

## Problemset
- [ ] 001 Search by name and ID — partial / unverified integration
- [ ] 002 Difficulty filters — not verified
- [ ] 003 Topic filters — not verified
- [ ] 004 Status filters — partial / unverified integration
- [ ] 005 Acceptance rate — partial / unverified integration
- [ ] 006 Numerical rating — not verified
- [ ] 007 Random selection — not verified
- [ ] 008 Company preparation — not verified
- [ ] 009 Similar problems — partial / unverified integration
- [ ] 010 Editorials — not verified
- [ ] 011 Complexity explanations — not verified
- [ ] 012 Progressive hints — partial / unverified integration
## Editor
- [ ] 013 Monaco — not verified
- [ ] 014 Seven languages — not verified
- [ ] 015 Starter code — not verified
- [ ] 016 Autosave — not verified
- [ ] 017 Run and Submit — not verified
- [ ] 018 Multiple custom cases — partial / unverified integration
- [ ] 019 Expected vs actual — not verified
- [ ] 020 Error details — not verified
- [ ] 021 Resizable panels — not verified
- [ ] 022 Shortcuts — not verified
- [ ] 023 Reset — not verified
- [ ] 024 Full screen — not verified
- [ ] 025 Themes — not verified
- [ ] 026 Submission comparison — partial / unverified integration
- [ ] 027 Formatting — partial / unverified integration
## Judge
- [ ] 028 Isolation — not verified
- [x] 029 Hidden cases — HTTP integration test (Python, trusted local; not full browser verification)
- [x] 030 Output validation — HTTP integration test (Python, trusted local; not full browser verification)
- [ ] 031 Time limit — not verified
- [ ] 032 Memory limit — not verified
- [ ] 033 Compilation errors — not verified
- [x] 034 Runtime errors — HTTP integration test (Python, trusted local; not full browser verification)
- [ ] 035 Infinite loop termination — not verified
- [ ] 036 Concurrent submissions — not verified
- [ ] 037 Queue — not verified
- [ ] 038 Large inputs — not verified
- [x] 039 Float validation — HTTP integration test (Python, trusted local; not full browser verification)
- [ ] 040 Custom validators — not verified
- [ ] 041 Rejudging — not verified
- [ ] 042 Test generation — not verified
- [ ] 043 Stress testing — not verified
- [ ] 044 Runtime and memory statistics — not verified
## Submissions
- [x] 045 History — HTTP integration test (Python, trusted local; not full browser verification)
- [x] 046 View code — HTTP integration test (Python, trusted local; not full browser verification)
- [ ] 047 Date and language — not verified
- [x] 048 Passed count — HTTP integration test (Python, trusted local; not full browser verification)
- [ ] 049 Failed details — not verified
- [ ] 050 Runtime and memory — not verified
- [ ] 051 Filtering — not verified
- [ ] 052 Resubmit — partial / unverified integration
- [ ] 053 Runtime distribution — not verified
- [ ] 054 Memory distribution — not verified
## Contests
- [ ] 055 Upcoming — not verified
- [ ] 056 Registration — not verified
- [ ] 057 Countdown — not verified
- [ ] 058 Contest problems — not verified
- [ ] 059 Leaderboard — not verified
- [ ] 060 Scoring — not verified
- [ ] 061 Penalties — not verified
- [ ] 062 Rated/unrated — partial / unverified integration
- [ ] 063 Virtual — not verified
- [ ] 064 Weekly/biweekly — not verified
- [ ] 065 Divisions — not verified
- [ ] 066 Private — not verified
- [ ] 067 Post-contest practice — not verified
- [ ] 068 Editorials — not verified
- [ ] 069 Rating changes — partial / unverified integration
- [ ] 070 Frozen leaderboard — not verified
- [ ] 071 Clarifications — not verified
## Ratings
- [x] 072 Newbie — unit-tested tier boundary
- [x] 073 Pupil — unit-tested tier boundary
- [x] 074 Specialist — unit-tested tier boundary
- [x] 075 Expert — unit-tested tier boundary
- [x] 076 Candidate Master — unit-tested tier boundary
- [x] 077 Master — unit-tested tier boundary
- [x] 078 Grandmaster — unit-tested tier boundary
- [x] 079 Legend — unit-tested tier boundary
- [ ] 080 History graph — partial / unverified integration
- [ ] 081 Global — partial / unverified integration
- [ ] 082 Country — partial / unverified integration
- [ ] 083 College — partial / unverified integration
- [ ] 084 Contest — not verified
- [ ] 085 Personal best — partial / unverified integration
- [ ] 086 Percentile — partial / unverified integration
## Integrity
- [ ] 087 Exact duplicate — not verified
- [ ] 088 Token similarity — not verified
- [ ] 089 AST similarity — partial / unverified integration
- [ ] 090 Renaming — not verified
- [ ] 091 Structural similarity — not verified
- [ ] 092 Clustering — implemented in integrity.py and developer UI; not tested
- [ ] 093 Evidence dashboard — not verified
- [ ] 094 Multiple accounts — not verified
- [ ] 095 Manual review — not verified
- [ ] 096 Disqualification and correction — not verified
- [ ] 097 Appeals — participant submission/status and admin resolution implemented; not tested
## Dashboard
- [ ] 098 Solved total — not verified
- [ ] 099 Difficulty statistics — not verified
- [ ] 100 Heatmap — not verified
- [ ] 101 Streak — not verified
- [ ] 102 Recent submissions — not verified
- [ ] 103 Topic progress — not verified
- [ ] 104 Contest history — not verified
- [ ] 105 Rating graph — not verified
- [ ] 106 Bookmarks — not verified
- [ ] 107 Needs practice — not verified
- [ ] 108 Notes — not verified
- [ ] 109 Badges — not verified
## Navigation
- [ ] 110 Dashboard — not verified
- [ ] 111 Problemset — not verified
- [ ] 112 Daily Challenge — not verified
- [ ] 113 Study Plans — not verified
- [ ] 114 Contests — not verified
- [ ] 115 Rankings — not verified
- [ ] 116 Submissions — not verified
- [ ] 117 Bookmarks — not verified
- [ ] 118 Playground — not verified
- [ ] 119 Settings — not verified

## Deliverables
- [ ] All eight groups complete
- [ ] Final navigation verified
- [ ] Secure judge
- [x] Individual checklist
- [x] Test report
- [x] Source ZIP
- [ ] macOS startup verified
- [x] Documentation of limitations

Total features: 119. Eight tier boundaries unit-tested; no complete end-to-end release.

V19: 15 checked at unit/API level; 104 unchecked. No full end-to-end release.

## V20 backend verification supplement
The following IDs have additional passing backend unit tests, not full browser verification: 001, 002, 003, 004, 005, 006, 008, 098, 099, 100, 101, 102, 103, 106, 107. Company filtering is tested using fixture metadata, not a verified company problem library. Bookmark persistence is tested through database fixtures, not the HTTP interface. No additional full end-to-end checklist items are claimed. See test_v20.py and TEST-REPORT.txt.

## V24 implementation additions (not tested)
- 059, 060, 061: standings include registered nonvirtual participants and apply scoring and penalties.
- 065: registration enforces rating bands for Open and Div. 1–4.
- 069: contest creation links rated settings to the rating engine; finalization endpoint added.
- 070: time-based public standings freeze and frontend standings control.
These are implementation changes, not a claim of complete verification. Other checklist entries remain outstanding.
