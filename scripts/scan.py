"""Weekly research scan: finds new arXiv papers for each problem and appends them to papers.json.

Runs in GitHub Actions (see .github/workflows/scan.yml). Standard library only.
Auto-found papers are marked source="auto" and kind="step"; they appear in the
"Latest" feed and problem timelines but do not earn leaderboard points until a
maintainer promotes them.
"""
import json, re, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "public" / "data"
QUERIES = json.loads((Path(__file__).parent / "queries.json").read_text())
API = "https://export.arxiv.org/api/query?"
NS = {"a": "http://www.w3.org/2005/Atom"}
PER_PROBLEM = 2      # max new papers per problem per run
MAX_TOTAL = 30       # max new papers per run
AI_WORDS = re.compile(r"\b(ai|artificial intelligence|machine learning|deep learning|neural|language model|llm|transformer|reinforcement learning|generative|diffusion|foundation model)", re.I)


def load(name, default):
    p = DATA / name
    return json.loads(p.read_text()) if p.exists() else default


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def fetch(q):
    url = API + urllib.parse.urlencode({
        "search_query": q, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 15})
    req = urllib.request.Request(url, headers={"User-Agent": "ai-frontier-board-scanner/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return ET.fromstring(r.read())


def main():
    problems = {p["id"]: p for p in load("problems.json", [])}
    papers = load("papers.json", [])
    meta = load("meta.json", {})
    since = meta.get("lastRun", "2026-01-01")
    seen_urls = {norm(p.get("url", "")) for p in papers}
    seen_titles = {norm(p.get("title", "")) for p in papers}
    today = date.today().isoformat()
    added = []

    for pid, cfg in QUERIES.items():
        if pid not in problems or len(added) >= MAX_TOTAL:
            continue
        try:
            feed = fetch(cfg["q"])
        except Exception as e:  # keep going if one query fails
            print(f"[warn] {pid}: {e}")
            time.sleep(3)
            continue
        must = re.compile(cfg.get("must", "."), re.I)
        n = 0
        for e in feed.findall("a:entry", NS):
            published = e.findtext("a:published", "", NS)[:10]
            if published <= since:
                break  # results are newest first
            title = " ".join(e.findtext("a:title", "", NS).split())
            summary = " ".join(e.findtext("a:summary", "", NS).split())
            text = title + " " + summary
            if not must.search(text) or not AI_WORDS.search(text):
                continue
            abs_url = e.findtext("a:id", "", NS).replace("http://", "https://")
            abs_url = re.sub(r"v\d+$", "", abs_url)
            if norm(abs_url) in seen_urls or norm(title) in seen_titles:
                continue
            authors = [a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)]
            first = authors[0].split()[-1] if authors else "Unknown"
            item = {
                "id": "auto-" + abs_url.rsplit("/", 1)[-1].replace(".", "-"),
                "problem": pid,
                "title": title,
                "authors": first + (" et al." if len(authors) > 1 else ""),
                "group": "",
                "venue": "arXiv preprint",
                "date": published,
                "url": abs_url,
                "kind": "step",
                "note": "Found by the weekly scan; not yet reviewed",
                "added": today,
                "source": "auto",
            }
            papers.append(item)
            added.append(item)
            seen_urls.add(norm(abs_url)); seen_titles.add(norm(title))
            n += 1
            if n >= PER_PROBLEM or len(added) >= MAX_TOTAL:
                break
        time.sleep(3)  # arXiv asks for at most one request every 3 seconds

    (DATA / "papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=1))
    meta.update({"lastRun": today, "summary": f"Weekly scan added {len(added)} papers",
                 "ranAt": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    (DATA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"Added {len(added)} papers")
    for a in added:
        print(f" - [{a['problem']}] {a['title']} {a['url']}")


if __name__ == "__main__":
    main()
