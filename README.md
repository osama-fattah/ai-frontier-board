# AI Frontier Board

A live map of hard problems across science, maths, medicine and engineering that AI could plausibly solve, with each problem's status (solved, claimed, major progress, early progress, open), the papers behind it, and a leaderboard of research groups.

- **Site:** a single static page in `public/` that reads `public/data/*.json`.
- **Weekly scan:** `.github/workflows/scan.yml` runs `scripts/scan.py` every Monday, queries arXiv for each problem (queries in `scripts/queries.json`), and commits new papers as `source: "auto"`. Auto papers appear in timelines but earn no leaderboard points until a maintainer edits them to `curated`.
- **Submissions:** researchers use the "Submit a paper" issue form. Adding the `accepted` label to a submission runs `scripts/accept.py`, which adds the paper and closes the issue.
- **Hosting:** Render static site (free), publish directory `public`, auto-deploys on every push.

## Editing data
Edit `public/data/problems.json` or `public/data/papers.json` directly on GitHub. Statuses: `solved | claimed | major | active | open`. Paper kinds: `solved | claimed | major | step` (10/6/4/2 points).

## Scoring
Leaderboard points are summed per group (split on `;`) across reviewed papers (`source` = `curated` or `community`).
