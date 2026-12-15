"""Turns an accepted submission issue into a paper on the board.

Triggered when a maintainer adds the "accepted" label to an issue opened from the
"Submit a paper" form. Reads the issue body from the ISSUE_BODY env var.
Standard library only.
"""
import json, os, re, sys
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "public" / "data"
KINDS = {"Solves the problem": "solved", "Claims a full solution (not yet verified)": "claimed",
         "Major step": "major", "Contribution": "step"}


def fields(body):
    out, key = {}, None
    for line in body.splitlines():
        m = re.match(r"^###\s+(.*)$", line)
        if m:
            key = m.group(1).strip(); out[key] = []
        elif key is not None:
            out[key].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def main():
    f = fields(os.environ.get("ISSUE_BODY", ""))
    number = os.environ.get("ISSUE_NUMBER", "0")
    problems = json.loads((DATA / "problems.json").read_text())
    by_title = {p["title"]: p["id"] for p in problems}
    pid = by_title.get(f.get("Problem", ""))
    if not pid:
        print("Problem not on the board (new-problem suggestion?): nothing added.")
        sys.exit(0)
    url = f.get("Link (arXiv, DOI or journal)", "")
    if not url.startswith("https://"):
        sys.exit("Link must start with https://")
    papers = json.loads((DATA / "papers.json").read_text())
    if any(p.get("url") == url for p in papers):
        print("Already on the board."); sys.exit(0)
    papers.append({
        "id": f"community-{number}",
        "problem": pid,
        "title": f.get("Paper title", "")[:300],
        "authors": f.get("Authors", "")[:300],
        "group": f.get("Group or lab", "").replace("_No response_", "")[:200],
        "venue": f.get("Venue", "").replace("_No response_", "")[:120],
        "date": f.get("Publication date (YYYY-MM-DD)", "").replace("_No response_", "") or date.today().isoformat(),
        "url": url,
        "kind": KINDS.get(f.get("What it does", ""), "step"),
        "note": "Community submission, reviewed",
        "added": date.today().isoformat(),
        "source": "community",
    })
    (DATA / "papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=1))
    print(f"Added community-{number} to {pid}")


if __name__ == "__main__":
    main()
