"""Tests for starmind/site.py (the GitHub Pages staging script)."""

from pathlib import Path

from starmind import site

ROOT = Path(__file__).resolve().parents[1]


def test_rewrite_md_links_and_keep_anchor():
    assert site.rewrite_links("[a](assumptions.md#r39)") == "[a](assumptions.html#r39)"


def test_rewrite_figure_paths():
    assert site.rewrite_links("![x](../figures/a.png)") == "![x](figures/a.png)"


def test_web_links_untouched():
    s = "[x](https://example.org/readme.md) and [y](http://a.b/c.md)"
    assert site.rewrite_links(s) == s


def test_front_matter_escapes_quotes():
    out = site.with_front_matter("body", 'A "quoted" title')
    lines = out.split("\n")
    assert lines[0] == "---" and lines[1] == "layout: default"
    assert lines[2] == 'title: "A \\"quoted\\" title"'
    assert lines[3] == "---"
    assert out.endswith("body")


def test_page_title_from_first_heading():
    assert site.page_title("intro\n# Real title\n## sub", "x") == "Real title"
    assert site.page_title("no heading", "fallback") == "fallback"


def test_config_has_baseurl_and_lists_pages():
    lines = site.config_text().splitlines()
    assert 'baseurl: "/StarMind_Eval"' in lines
    assert "  - summary.html" in lines
    assert all(":" in l or l.startswith("  - ") for l in lines)


def test_every_ordered_page_exists_in_docs():
    for name, _ in site.PAGE_ORDER:
        assert (ROOT / "docs" / f"{name}.md").exists(), name


def test_every_doc_is_in_the_menu():
    docs = {p.stem for p in (ROOT / "docs").glob("*.md")}
    assert docs == {n for n, _ in site.PAGE_ORDER}


def test_full_build_has_no_broken_links(tmp_path):
    out = tmp_path / "s"
    files = site.build_site(ROOT, out)
    assert (out / "index.md").exists() and (out / "_config.yml").exists()
    assert (out / "figures").is_dir() and len(list((out / "figures").glob("*.png"))) >= 12
    assert site.broken_local_links(out) == []
    assert files


def test_build_leaves_originals_unchanged(tmp_path):
    before = (ROOT / "docs" / "analysis_power.md").read_text(encoding="utf-8")
    site.build_site(ROOT, tmp_path / "s")
    assert (ROOT / "docs" / "analysis_power.md").read_text(encoding="utf-8") == before
    assert "../figures/" in before


def test_staged_pages_use_site_links(tmp_path):
    site.build_site(ROOT, tmp_path / "s")
    text = (tmp_path / "s" / "analysis_power.md").read_text(encoding="utf-8")
    assert "../figures/" not in text and "(figures/" in text
    assert "](assumptions.html" in text and "](assumptions.md" not in text


def test_broken_link_is_detected(tmp_path):
    (tmp_path / "a.md").write_text("[x](missing.html) [y](a.html)", encoding="utf-8")
    assert site.broken_local_links(tmp_path) == ["a.md: missing.html"]


def test_main_returns_zero_on_good_repo(tmp_path):
    assert site.main(["--root", str(ROOT), "--out", str(tmp_path / "o")]) == 0


def test_index_links_to_app_only_when_address_is_set():
    assert "Try it" not in site.index_text("")
    text = site.index_text("https://example.streamlit.app")
    assert "(https://example.streamlit.app)" in text and "## Try it" in text
