# -*- coding: utf-8 -*-
"""
Check that the web links cited by the project still work.

The project rests on published sources, and web pages move or disappear. This
looks at every link in the reference list (assumptions.py) and in the README
and docs/*.md, and reports the ones that no longer load.

Three outcomes for each link:
  ok       the page loaded
  blocked  the site refused an automated visitor (403, 429, 999) or timed out
           or had a server error. This is often a false alarm, so it is
           reported but does NOT fail the check
  broken   the page is gone (404, 410, other client errors) or the address
           does not exist. These fail the check

Run it with:
    python -m starmind.linkcheck
    python -m starmind.linkcheck --report links_report.md
"""

import argparse
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL_PATTERN = re.compile(r"https?://[^\s<>()\[\]\"'`]+")
TRAILING = ".,;:!?*"
SKIP_HOSTS = ("localhost", "127.0.0.1", "example.com")
BLOCKED_CODES = {401, 403, 429, 999}
USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 starmind-linkcheck")


def extract_urls(text):
    """Return the web addresses in a piece of text, without trailing punctuation."""
    urls = []
    for match in URL_PATTERN.findall(text):
        url = match.rstrip(TRAILING)
        host = url.split("/")[2].split(":")[0].lower() if url.count("/") >= 2 else ""
        if url and not any(host == h or host.endswith("." + h) for h in SKIP_HOSTS):
            urls.append(url)
    return urls


def collect_links(root):
    """Map each link to the files that contain it."""
    root = Path(root)
    found = {}
    files = [root / "README.md"] + sorted((root / "docs").glob("*.md"))
    files.append(root / "src" / "starmind" / "assumptions.py")
    for path in files:
        if not path.exists():
            continue
        for url in extract_urls(path.read_text(encoding="utf-8")):
            found.setdefault(url, set()).add(str(path.relative_to(root)))
    return found


def check_url(url, opener=urllib.request.urlopen, timeout=20, retries=2, pause=2.0):
    """Return (status, detail) with status 'ok', 'blocked' or 'broken'."""
    detail = ""
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with opener(request, timeout=timeout) as response:
                code = getattr(response, "status", 200)
            return "ok", f"HTTP {code}"
        except urllib.error.HTTPError as err:
            detail = f"HTTP {err.code}"
            if err.code in BLOCKED_CODES:
                return "blocked", detail
            if err.code >= 500:
                status = "blocked"          # server trouble, probably temporary
            else:
                return "broken", detail
        except urllib.error.URLError as err:
            reason = getattr(err, "reason", err)
            detail = f"{type(reason).__name__}: {reason}"
            if isinstance(reason, socket.gaierror):
                return "broken", "address does not exist"
            status = "blocked"
        except (TimeoutError, socket.timeout):
            detail, status = "timed out", "blocked"
        except Exception as err:            # anything unexpected is not a verdict
            detail, status = f"{type(err).__name__}: {err}", "blocked"
        if attempt < retries:
            time.sleep(pause)
    return status, detail


def check_all(links, opener=urllib.request.urlopen, workers=8, **kwargs):
    """Check every link; return a list of (url, status, detail, files)."""
    urls = sorted(links)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda u: check_url(u, opener=opener, **kwargs), urls))
    return [(u, s, d, sorted(links[u])) for u, (s, d) in zip(urls, results)]


def format_report(results):
    """A markdown report, longest problems first."""
    broken = [r for r in results if r[1] == "broken"]
    blocked = [r for r in results if r[1] == "blocked"]
    ok = [r for r in results if r[1] == "ok"]
    lines = [f"Checked {len(results)} links: {len(ok)} ok, {len(blocked)} blocked or "
             f"unreachable, {len(broken)} broken.", ""]
    for title, rows in (("Broken (the page is gone)", broken),
                        ("Blocked or unreachable (check by hand; may be a false alarm)", blocked)):
        if rows:
            lines += [f"## {title}", ""]
            for url, _, detail, files in rows:
                lines.append(f"- {url}  \n  {detail}; cited in {', '.join(files)}")
            lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the web links the project cites")
    parser.add_argument("--root", default=".", help="project folder (default: current)")
    parser.add_argument("--report", help="also write a markdown report to this file")
    args = parser.parse_args(argv)

    links = collect_links(args.root)
    if not links:
        raise SystemExit("No links found; run this from the project folder or pass --root.")
    results = check_all(links)
    report = format_report(results)
    print(report)
    if args.report:
        Path(args.report).write_text(report + "\n", encoding="utf-8")
    return 1 if any(r[1] == "broken" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
