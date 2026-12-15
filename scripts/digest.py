"""Weekly digest: what changed on the AI Frontier Board in the last 7 days.

Writes public/data/digest.json (shown on the site), public/feed.xml (RSS, anyone
can subscribe in a feed reader or an RSS-to-email service) and, if
BUTTONDOWN_API_KEY is set, emails the digest to subscribers through Buttondown.
Standard library only.
"""
import html, json, os, urllib.error, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "public" / "data"
SITE = os.environ.get("SITE_URL", "https://ai-frontier-board.onrender.com").rstrip("/")
TODAY = date.today()
WEEK_AGO = (TODAY - timedelta(days=7)).isoformat()
ST = {"solved": "Solved", "claimed": "Claimed, under review", "major": "Major progress", "active": "Early progress", "open": "Open"}


def load(name, default):
    p = DATA / name
    return json.loads(p.read_text()) if p.exists() else default


def main():
    problems = {p["id"]: p for p in load("problems.json", [])}
    papers = load("papers.json", [])
    signals = load("signals-top.json", [])
    history = load("history.json", {})

    # status changes: compare today's statuses with the oldest snapshot within the week
    past = sorted(d for d in history if d >= WEEK_AGO)
    base = history.get(past[0], {}) if past else {}
    changes = [dict(id=pid, title=p["title"], before=base[pid], after=p["status"])
               for pid, p in problems.items() if pid in base and base[pid] != p["status"]]
    new_problems = [dict(id=pid, title=p["title"], status=p["status"]) for pid, p in problems.items() if base and pid not in base]

    RECENT = (TODAY - timedelta(days=60)).isoformat()   # a milestone must be both newly added and recent
    reviewed = [a for a in papers if a.get("source") != "auto" and (a.get("added") or "") >= WEEK_AGO
                and str(a.get("date") or "") >= RECENT]
    auto = [a for a in papers if a.get("source") == "auto" and (a.get("added") or "") >= WEEK_AGO]
    claims = sorted([s for s in signals if (s.get("claim") or s.get("negative")) and (s.get("found") or "") >= WEEK_AGO
                     and s.get("kind") in ("authority", "journal", "preprint", "news", "reference")
                     and (problems.get(s["problem"], {}).get("status") != "solved" or s.get("negative"))],
                    key=lambda s: -s.get("score", 0))[:6]

    digest = dict(
        week_ending=TODAY.isoformat(),
        headline=(f"{changes[0]['title']}: now {ST[changes[0]['after']].lower()}" if changes
                  else f"{len(reviewed)} new milestones and {len(auto)} new papers" if reviewed or auto
                  else "A quiet week on the board"),
        changes=changes, new_problems=new_problems,
        milestones=[dict(problem=problems.get(a["problem"], {}).get("title", a["problem"]), id=a["problem"],
                         title=a["title"], url=a["url"], kind=a["kind"]) for a in reviewed[:8]],
        papers_added=len(auto),
        papers_by_problem=sorted(({"problem": problems.get(pid, {}).get("title", pid), "id": pid,
                                   "count": sum(a["problem"] == pid for a in auto)} for pid in {a["problem"] for a in auto}),
                                 key=lambda x: -x["count"])[:6],
        being_checked=[dict(problem=problems.get(s["problem"], {}).get("title", s["problem"]), id=s["problem"],
                            title=s["title"], url=s["url"], source=s.get("source"), objection=bool(s.get("negative")))
                       for s in claims])
    (DATA / "digest.json").write_text(json.dumps(digest, ensure_ascii=False, indent=1))

    # plain-language email / feed body (Markdown)
    L = [f"# {digest['headline']}", "", f"What changed on the AI Frontier Board in the week to {TODAY.strftime('%d %B %Y')}.", ""]
    if changes:
        L += ["## Status changes"] + [f"- **{c['title']}** moved from {ST[c['before']].lower()} to **{ST[c['after']].lower()}**. [See why]({SITE}/#p-{c['id']})" for c in changes] + [""]
    if new_problems:
        L += ["## New on the board"] + [f"- [{n['title']}]({SITE}/#p-{n['id']}) ({ST[n['status']].lower()})" for n in new_problems] + [""]
    if digest["milestones"]:
        L += ["## New milestones"] + [f"- {m['problem']}: [{m['title']}]({m['url']})" for m in digest["milestones"]] + [""]
    if digest["being_checked"]:
        L += ["## Claims we're checking (not verified yet)"] + [
            f"- {b['problem']}: [{b['title']}]({b['url']}) ({b['source']}){' — reports a problem with an earlier claim' if b['objection'] else ''}"
            for b in digest["being_checked"]] + [""]
    if auto:
        L += [f"## New research", f"{len(auto)} new papers were added, most on " +
              ", ".join(f"{x['problem'].lower()} ({x['count']})" for x in digest["papers_by_problem"][:3]) + ".", ""]
    L += ["---", f"[Open the board]({SITE}) · Statuses change only after independent checking. Chatter is shown as unverified."]
    body = "\n".join(L)
    (DATA / "digest.md").write_text(body)

    # RSS feed: keep the last 26 weekly entries
    feed_items = load("feed-items.json", [])
    feed_items = [i for i in feed_items if i["date"] != TODAY.isoformat()]
    feed_items.insert(0, {"date": TODAY.isoformat(), "title": digest["headline"], "body": body})
    feed_items = feed_items[:26]
    (DATA / "feed-items.json").write_text(json.dumps(feed_items, ensure_ascii=False, indent=1))
    items = "".join(
        f"<item><title>{html.escape(i['title'])}</title><link>{SITE}/#digest</link><guid isPermaLink=\"false\">digest-{i['date']}</guid>"
        f"<pubDate>{datetime.fromisoformat(i['date']).replace(tzinfo=timezone.utc).strftime('%a, %d %b %Y 06:00:00 +0000')}</pubDate>"
        f"<description>{html.escape(i['body'])}</description></item>" for i in feed_items)
    (ROOT / "public" / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>AI Frontier Board: weekly digest</title>'
        f"<link>{SITE}</link><description>Which hard problems AI has solved, claimed or moved forward this week.</description>"
        f"<language>en</language>{items}</channel></rss>")

    key = os.environ.get("BUTTONDOWN_API_KEY")
    subject = f"AI Frontier Board: {digest['headline']}"
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":   # manual test runs get a unique subject
        subject = f"[Test {datetime.now(timezone.utc).strftime('%H:%M UTC')}] " + subject
    if key and os.environ.get("SEND_EMAIL", "true") == "true":
        req = urllib.request.Request("https://api.buttondown.com/v1/emails", method="POST",
                                     data=json.dumps({"subject": subject, "body": body,
                                                      "status": "about_to_send"}).encode(),
                                     headers={"Authorization": f"Token {key}", "Content-Type": "application/json",
                                              # Buttondown asks API senders to confirm that sending (not drafting) is intended
                                              "X-Buttondown-Live-Dangerously": "true"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print("email queued:", r.status)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            if "email_duplicate" in detail:
                print("Skipped: Buttondown says this email was already sent.")
            else:
                print("Buttondown refused the email:", e.code, detail)
                raise
    print(digest["headline"])


if __name__ == "__main__":
    main()
