"""Regenerates the GitHub 'Submit a paper' issue form from problems.json so its problem list stays current."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
P = sorted(json.loads((ROOT / "public/data/problems.json").read_text()), key=lambda p: p["title"])
q = lambda s: json.dumps(s, ensure_ascii=False)
opts = "\n".join(f"        - {q(p['title'])}" for p in P) + "\n        - \"Suggest a new problem\""
out = f"""name: Submit a paper
description: Add a paper that solves, claims to solve or advances a problem on the AI Frontier Board
title: "[Submission] "
labels: ["submission"]
body:
  - type: markdown
    attributes:
      value: "Thanks for contributing. A maintainer checks the paper against your summary; accepted papers appear on the board and count toward your group's leaderboard score."
  - type: dropdown
    id: problem
    attributes:
      label: Problem
      options:
{opts}
    validations:
      required: true
  - type: input
    id: paper_title
    attributes:
      label: Paper title
    validations:
      required: true
  - type: input
    id: authors
    attributes:
      label: Authors
      placeholder: "Surname, Surname, Surname"
    validations:
      required: true
  - type: input
    id: group
    attributes:
      label: Group or lab
      description: "Used for the leaderboard. Separate several with a semicolon."
  - type: input
    id: link
    attributes:
      label: Link (arXiv, DOI or journal)
      placeholder: "https://"
    validations:
      required: true
  - type: input
    id: venue
    attributes:
      label: Venue
  - type: input
    id: pubdate
    attributes:
      label: Publication date (YYYY-MM-DD)
  - type: dropdown
    id: kind
    attributes:
      label: What it does
      options:
        - "Contribution"
        - "Major step"
        - "Claims a full solution (not yet verified)"
        - "Solves the problem"
    validations:
      required: true
  - type: textarea
    id: claim
    attributes:
      label: What did you show?
      description: "Two or three sentences. If you're suggesting a new problem, describe it here."
    validations:
      required: true
"""
(ROOT / ".github/ISSUE_TEMPLATE/submit-paper.yml").write_text(out)
print("template written with", len(P), "problems")
