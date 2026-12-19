#!/usr/bin/env python3
"""Conventions check (conventions repo: A7, A15, B1, B4). Runs on every push and pull request.

Fails when a change breaks one of the house rules that a machine can check:
1. no em dashes in text (README, Markdown, HTML, LaTeX, text files)
2. no employer or work address in the repository (B1)
3. every link that opens a new tab carries rel="noopener" (A15)
4. a Zenodo badge is labelled "Zenodo", not "DOI" (A7)
5. commits are authored and committed by Agisilaos Papadogiannis (or GitHub's own merge identity)
   and carry no tool trailer (Co-Authored-By, Claude-Session, "Generated with") (A15, B1)
Usage: python3 .github/conventions_lint.py [BASE_SHA]   (commits after BASE_SHA are checked)
"""
import os, re, subprocess, sys

ROOT = os.getcwd()
TEXT = (".md", ".html", ".htm", ".tex", ".txt")
SKIP_DIRS = {".git", "node_modules", "vendor", "data", "raw"}
OWNER = "Agisilaos Papadogiannis"
OK_IDENT = {OWNER, "GitHub"}
errors = []


def err(where, msg):
    errors.append(f"{where}: {msg}")


for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in SKIP_DIRS]
    for f in fn:
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, ROOT)
        low = f.lower()
        if not (low.endswith(TEXT) or low.endswith((".py", ".yml", ".yaml", ".json", ".js", ".css"))):
            continue
        try:
            s = open(p, encoding="utf-8").read()
        except Exception:
            continue
        if rel == os.path.join(".github", "conventions_lint.py"):
            continue
        if low.endswith(TEXT):
            for i, line in enumerate(s.splitlines(), 1):
                if "\u2014" in line:
                    err(f"{rel}:{i}", "em dash (use a comma, colon or parentheses)")
        for pat in (r"European Patent Office", r"epo\.org", r"Patentlaan", r"Rijswijk"):
            for m in re.finditer(pat, s, re.I):
                line = s.count("\n", 0, m.start()) + 1
                err(f"{rel}:{line}", f"employer or work address ({m.group(0)})")
        if low.endswith((".html", ".htm", ".js")):
            for m in re.finditer(r"<a\b[^>]*target=[\"']_blank[\"'][^>]*>", s, re.I):
                if not re.search(r"rel=[\"'][^\"']*noopener", m.group(0), re.I):
                    line = s.count("\n", 0, m.start()) + 1
                    err(f"{rel}:{line}", 'new-tab link without rel="noopener"')
        if low == "readme.md":
            for m in re.finditer(r"!\[DOI\]\([^)]*\)\]\(https://doi\.org/10\.5281/zenodo", s):
                err(rel, 'Zenodo badge labelled "DOI"; label it "Zenodo"')

base = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] and not set(sys.argv[1]) <= {"0"} else None
rng = f"{base}..HEAD" if base else "-1"
try:
    out = subprocess.run(["git", "log", rng, "--format=%H%x1f%an%x1f%cn%x1f%B%x1e"], capture_output=True, text=True, check=True).stdout
except subprocess.CalledProcessError:
    out = subprocess.run(["git", "log", "-1", "--format=%H%x1f%an%x1f%cn%x1f%B%x1e"], capture_output=True, text=True).stdout
for rec in filter(None, (r.strip() for r in out.split("\x1e"))):
    sha, an, cn, body = (rec.split("\x1f") + ["", "", "", ""])[:4]
    if an not in OK_IDENT:
        err(sha[:7], f"author is '{an}', not {OWNER}")
    if cn not in OK_IDENT:
        err(sha[:7], f"committer is '{cn}', not {OWNER}")
    if re.search(r"^(Co-Authored-By|Claude-Session):|Generated with \[?Claude", body, re.I | re.M):
        err(sha[:7], "commit carries a tool trailer")

if errors:
    print("Conventions check failed:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("Conventions check passed.")
