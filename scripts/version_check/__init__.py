"""Exploratory robustness check: the paper's own measurement code, run under two sets of package versions.

The code that measures is not copied here. The workflow checks out the exact commit that the paper used
(PAPER, CONCEPT) and runs it. Only the installed package versions differ, with one stated exception in
worker.py: the file that loads a model, which refused every load under transformers 5.27.1.
Nothing here writes to trace_out/ or data/simulated/, reads a repository secret, or calls a paid service.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/exploratory/version_check"
REQUEST = DATA / "run_request.json"
RAW = DATA / "raw"
BRANCH = "claude/neuronpedia-update-bcaxqu"
PAPER = "e7c8ea90c441a89c3c1890a60091d67897ce4fad"  # claude/project-thread-yipj9h, 2026-12-24
CONCEPT = "19b242f12c5b327a119741ebbecf75841b2e439e"  # astra/chil-concept-test, the commit that the paper's claims.csv names
ENVIRONMENTS = {"old": ("3.11", "old.txt"), "new": ("3.13", "new.txt"), "graphs-old": ("3.11", "old.txt"), "graphs-new": ("3.12", "graphs_new.txt")}
