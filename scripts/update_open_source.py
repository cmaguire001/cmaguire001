#!/usr/bin/env python3
"""Regenerate the Open source list in the profile README.

Merged PRs authored by USER in other people's repos, newest first.
Only the text between the markers is touched; everything else in the
README (bio, built things, tools) stays exactly as handwritten.
Generated lines are ASCII-only so no encoding step can mangle them.
"""
import json
import os
import re
import sys
import unicodedata
import urllib.request

USER = "cmaguire001"
LIMIT = 8
START = "<!-- open-source:start -->"
END = "<!-- open-source:end -->"

# Handwritten one-liners, keyed "owner/repo#number". Anything not listed
# falls back to the PR title. Edit freely; the runner preserves these.
CURATED = {
    "MultiQC/MultiQC#3840": "fixed a QUAST module crash when predicted-genes rate is `-`",
    "agavra/tuicr#1083": "Forgejo/Codeberg as an officially supported review target",
    "kevinswiber/clutch.rex#40": "filesystem/executable checks on Alpine",
    "spiritledsoftware/neopane#328": "test harness prints recent notes and grid on timeout instead of a bare panic",
    "arrokh/rex-tg#145": "atomic pairing state transitions for the Rex Telegram bridge",
    "arrokh/rex-tg#149": "local `rex-tg unpair` to revoke the paired owner, with revocation-race regression tests",
    "andrew-babo/muse4ai#35": "CLI now shows Muse's offered options in `wait`/`task` output",
}


def ascii_safe(text):
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", text).strip()


def fetch_merged_prs():
    query = f"author:{USER}+type:pr+is:merged"
    url = (
        "https://api.github.com/search/issues"
        f"?q={query}&per_page=100&sort=updated&order=desc"
    )
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        data = json.load(resp)
    prs = []
    for item in data["items"]:
        owner, repo = item["repository_url"].rstrip("/").split("/")[-2:]
        if owner.lower() == USER.lower():
            continue  # other people's repos only
        merged_at = (item.get("pull_request") or {}).get("merged_at")
        if not merged_at:
            continue
        prs.append(
            {
                "owner": owner,
                "repo": repo,
                "number": item["number"],
                "title": item["title"],
                "url": item["html_url"],
                "merged_at": merged_at,
            }
        )
    prs.sort(key=lambda p: p["merged_at"], reverse=True)
    return prs[:LIMIT]


def render(prs):
    lines = []
    for pr in prs:
        key = f"{pr['owner']}/{pr['repo']}#{pr['number']}"
        desc = CURATED.get(key) or ascii_safe(pr["title"])
        desc = ascii_safe(desc)
        lines.append(f"- [{pr['repo']}]({pr['url']}) - {desc}")
    return "\n".join(lines)


def splice(readme, section):
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(readme):
        raise SystemExit(f"markers not found; add {START} ... {END} to README")
    return pattern.sub(f"{START}\n{section}\n{END}", readme, count=1)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "README.md"
    dry_run = "--dry-run" in sys.argv
    with open(path, encoding="utf-8") as fh:
        readme = fh.read()
    updated = splice(readme, render(fetch_merged_prs()))
    if dry_run:
        print(updated)
        return
    if updated != readme:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(updated)
        print("README updated")
    else:
        print("README already current")


if __name__ == "__main__":
    main()
