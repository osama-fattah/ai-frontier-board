# AI Frontier Board

A live map of hard problems across science, maths, medicine and engineering that AI could plausibly solve, with each problem's status (solved, claimed, major progress, early progress, open), the papers behind it, and a leaderboard of research groups.

- **Site:** a single static page in `public/` that reads `public/data/*.json`.
- **Daily verification:** `.github/workflows/verify.yml` runs `scripts/verify.py` every day at 11:23 IST. It searches arXiv, OpenAlex (journals and preprint servers), Google News, Hacker News, Reddit, Bluesky, Mastodon, GitHub and, if a token is set, X; it watches each problem's Wikipedia article and the pages of the authorities that decide status (Clay Institute, FDA, benchmark owners) for changes. Everything it finds goes to `public/data/signals.json`; new AI research papers are added to the board as `auto`.
- **Status reviews:** when evidence passes the bar below, the run opens a "Status review" issue with the evidence and a checklist. Statuses never change automatically.
- **Submissions:** researchers use the "Submit a paper" issue form. Adding the `accepted` label to a submission runs `scripts/accept.py`, which adds the paper and closes the issue.
- **Hosting:** Render static site (free), publish directory `public`, auto-deploys on every push.

- **Weekly digest:** `.github/workflows/digest.yml` runs `scripts/digest.py` every Monday at 09:13 IST. It compares statuses with a week ago (`public/data/history.json`, written by the daily run), writes `public/data/digest.json` (the site's "This week" section) and `public/feed.xml` (RSS), and emails subscribers through Buttondown when `BUTTONDOWN_API_KEY` is set. Put your Buttondown username in `public/data/config.json` to show the sign-up form.

## Evidence ladder
| Level | Meaning | Examples |
|---|---|---|
| 1 Rumour | Social posts only | X/Bluesky/Reddit threads |
| 2 Claimed | Identifiable author and a primary document | Preprint, lab announcement, Lean archive, trial press release |
| 3 Independently checked | Others have verified it | Formal proof certified by independent checkers, replication, several independent experts |
| 4 Recognised | Peer review or the deciding authority | Journal publication, prize body, regulator approval, benchmark owner |

A problem is **claimed** at level 2 and **solved** at level 3 or 4 with no unresolved credible objection.

## When a review opens
- any authority-page change or journal item that reads like a claim, or
- claim-like items from at least two independent outlets, at least one of them news, preprint, Wikipedia or an authority, with a weighted score of 6 or more (authority 5, journal 4, Wikipedia 3, preprint 2.5, news 2, code 1.5, forum 1, social 0.75, boosted for viral posts), or
- for a problem marked solved or claimed: a retraction, flaw or refutation reported by a non-social source.

Social posts and code repositories alone never open a review: they show on the site as unverified chatter.

## Optional extras (repository secrets)
- `ANTHROPIC_API_KEY`: Claude writes an advisory triage note on each review.
- `X_BEARER_TOKEN`: adds X (Twitter) search, which needs a paid API plan.
- `BUTTONDOWN_API_KEY`: sends the weekly digest by email (Buttondown is free up to 100 subscribers).
- `BSKY_HANDLE` + `BSKY_APP_PASSWORD`: authenticated Bluesky search if the public endpoint is restricted.
## Editing data
Edit `public/data/problems.json` or `public/data/papers.json` directly on GitHub. Statuses: `solved | claimed | major | active | open`. Paper kinds: `solved | claimed | major | step` (10/6/4/2 points).

## Scoring
Leaderboard points are summed per group (split on `;`) across reviewed papers (`source` = `curated` or `community`).
