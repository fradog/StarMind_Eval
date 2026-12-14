"""Stage the documentation as a GitHub Pages site.

The repo keeps its documents in ``docs/`` and its figures in ``figures/``,
with links written so they work when browsing GitHub. A website needs
slightly different links, so this script copies everything into a fresh
folder and rewrites the copies. The originals are never changed.

    python -m starmind.site --out site_build

The GitHub Actions workflow ``pages.yaml`` runs this and then lets GitHub's
Jekyll turn the staged folder into the website.
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

REPO_URL = "https://github.com/fradog/StarMind_Eval"

# Paste the address of the deployed Streamlit app here (for example
# "https://starmind-eval.streamlit.app"). While empty, the index page shows no link.
APP_URL = ""

# Order shown in the site menu and on the index page.
PAGE_ORDER = (
    ("summary", "Summary"),
    ("analysis_junction_temperature", "Heat: junction temperature"),
    ("analysis_power", "Power and capacity factor"),
    ("analysis_debris", "Debris"),
    ("analysis_astronomy", "Astronomy"),
    ("analysis_terrestrial", "Terrestrial comparison"),
    ("analysis_reentry", "Re-entry alumina and ozone"),
    ("analysis_radiation", "Radiation damage"),
    ("assumptions", "Assumptions and sources"),
)

_MD_LINK = re.compile(r"\]\(([A-Za-z0-9_\-]+)\.md((?:#[^)]*)?)\)")
_FIGURE_LINK = re.compile(r"\]\(\.\./figures/")
_FIRST_H1 = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)


def rewrite_links(text: str) -> str:
    """Point links at the website's pages and figure folder.

    ``](assumptions.md#x)`` becomes ``](assumptions.html#x)`` and
    ``](../figures/a.png)`` becomes ``](figures/a.png)``. Web addresses
    (https://...) are left alone because the pattern only matches bare names.
    """
    text = _MD_LINK.sub(r"](\1.html\2)", text)
    return _FIGURE_LINK.sub("](figures/", text)


def page_title(text: str, fallback: str) -> str:
    m = _FIRST_H1.search(text)
    return m.group(1) if m else fallback


def _yaml_quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def with_front_matter(text: str, title: str) -> str:
    """Jekyll only converts files that start with a front-matter block."""
    return f"---\nlayout: default\ntitle: {_yaml_quote(title)}\n---\n\n{text}"


def config_text(baseurl: str = "/StarMind_Eval") -> str:
    nav = "\n".join(f"  - {name}.html" for name, _ in PAGE_ORDER)
    return (
        "title: StarMind Eval\n"
        "description: An independent evaluation of SpaceX StarMind orbital AI satellites\n"
        f"baseurl: \"{baseurl}\"\n"
        "theme: minima\n"
        "markdown: kramdown\n"
        f"github_repo: {REPO_URL}\n"
        "header_pages:\n" + nav + "\n"
    )


def index_text(app_url: str | None = None) -> str:
    app_url = APP_URL if app_url is None else app_url
    app = (f"## Try it\n\n[Change the assumptions yourself]({app_url}): an "
           "interactive app that re-runs the models and shows how each "
           "headline number moves.\n\n") if app_url else ""
    rows = "\n".join(f"- [{label}]({name}.html)" for name, label in PAGE_ORDER)
    return (
        "# StarMind Eval\n\n"
        "> **Status: preliminary.** This is an independent, open evaluation of "
        "SpaceX's StarMind orbital AI data-center satellites (first design, "
        "\"AI1\"). It uses SpaceX's published figures as reported by secondary "
        "sources, plus clearly marked placeholders where nothing is published. "
        "Read every number as \"what follows from these assumptions\", not as a "
        "prediction.\n\n"
        "Six analyses (heat, power, debris, astronomy, terrestrial impact and "
        "radiation), plus a look at re-entry alumina, are tied together in the summary. Every "
        "assumption is an adjustable input with its units, range and source.\n\n"
        "## Read\n\n" + rows + "\n\n"
        + app +
        "## Reproduce it\n\n"
        f"All code, tests and figures are in the [GitHub repository]({REPO_URL}). "
        "Each page's numbers are computed by the models there, and a test fails "
        "if the summary and the models disagree.\n"
    )


def build_site(repo_root: Path, out_dir: Path) -> list[Path]:
    """Create the staged site in ``out_dir`` (emptied first). Returns files written."""
    docs = repo_root / "docs"
    figures = repo_root / "figures"
    if not docs.is_dir():
        raise FileNotFoundError(f"no docs folder at {docs}")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    written: list[Path] = []

    for md in sorted(docs.glob("*.md")):
        body = rewrite_links(md.read_text(encoding="utf-8"))
        title = page_title(body, md.stem)
        target = out_dir / md.name
        target.write_text(with_front_matter(body, title), encoding="utf-8")
        written.append(target)

    index = out_dir / "index.md"
    index.write_text(with_front_matter(index_text(), "StarMind Eval"), encoding="utf-8")
    written.append(index)

    cfg = out_dir / "_config.yml"
    cfg.write_text(config_text(), encoding="utf-8")
    written.append(cfg)

    if figures.is_dir():
        fig_out = out_dir / "figures"
        fig_out.mkdir()
        for png in sorted(figures.glob("*.png")):
            shutil.copy2(png, fig_out / png.name)
            written.append(fig_out / png.name)
    return written


def broken_local_links(out_dir: Path) -> list[str]:
    """List links in the staged pages that point at a file that is not there."""
    problems = []
    pattern = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
    for md in sorted(out_dir.glob("*.md")):
        for target in pattern.findall(md.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            name = target[:-5] + ".md" if target.endswith(".html") else target
            if not (out_dir / name).exists():
                problems.append(f"{md.name}: {target}")
    return problems


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", default="site_build", help="folder to create (default site_build)")
    p.add_argument("--root", default=".", help="repo root (default: current folder)")
    args = p.parse_args(argv)
    out = Path(args.out)
    files = build_site(Path(args.root), out)
    problems = broken_local_links(out)
    print(f"Wrote {len(files)} files to {out}")
    for line in problems:
        print("BROKEN LINK:", line)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
