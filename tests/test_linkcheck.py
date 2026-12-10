"""Tests for starmind/linkcheck.py. No network: a fake opener stands in for it."""

import socket
import urllib.error

import pytest

from starmind import linkcheck
from starmind.assumptions import REFERENCES
from starmind.linkcheck import (check_all, check_url, collect_links, extract_urls,
                                format_report, main)


class FakeResponse:
    status = 200
    def __enter__(self): return self
    def __exit__(self, *a): return False


def opener_raising(exc):
    def _open(request, timeout=None):
        raise exc
    return _open


def http_error(code):
    return urllib.error.HTTPError("http://x", code, "msg", {}, None)


def test_extract_strips_punctuation_and_markdown():
    text = "See [paper](https://a.org/p?x=1). Also https://b.org/c, and <https://c.org/d>; end https://d.org/e."
    assert extract_urls(text) == ["https://a.org/p?x=1", "https://b.org/c", "https://c.org/d", "https://d.org/e"]


def test_extract_skips_local_and_example_hosts():
    assert extract_urls("http://localhost:8000/x https://example.com/y https://www.example.com/z") == []


def test_ok_page():
    assert check_url("https://a.org", opener=lambda r, timeout=None: FakeResponse()) == ("ok", "HTTP 200")


@pytest.mark.parametrize("code,expected", [(404, "broken"), (410, "broken"), (403, "blocked"),
                                           (429, "blocked"), (999, "blocked"), (503, "blocked")])
def test_status_codes(code, expected):
    status, _ = check_url("https://a.org", opener=opener_raising(http_error(code)), retries=0)
    assert status == expected


def test_missing_domain_is_broken():
    err = urllib.error.URLError(socket.gaierror(-2, "Name or service not known"))
    assert check_url("https://nope.invalid", opener=opener_raising(err), retries=0)[0] == "broken"


def test_timeout_is_not_a_verdict():
    assert check_url("https://a.org", opener=opener_raising(TimeoutError()), retries=0)[0] == "blocked"


def test_retries_then_succeeds():
    calls = []
    def flaky(request, timeout=None):
        calls.append(1)
        if len(calls) < 3:
            raise http_error(503)
        return FakeResponse()
    assert check_url("https://a.org", opener=flaky, retries=2, pause=0)[0] == "ok"
    assert len(calls) == 3


def test_collect_links_finds_the_reference_urls(tmp_path):
    (tmp_path / "docs").mkdir(); (tmp_path / "src" / "starmind").mkdir(parents=True)
    (tmp_path / "README.md").write_text("[x](https://a.org/1)")
    (tmp_path / "docs" / "d.md").write_text("see https://a.org/1 and https://b.org/2")
    (tmp_path / "src" / "starmind" / "assumptions.py").write_text('"https://c.org/3"')
    links = collect_links(tmp_path)
    assert set(links) == {"https://a.org/1", "https://b.org/2", "https://c.org/3"}
    assert links["https://a.org/1"] == {"README.md", "docs/d.md"}


def test_every_reference_has_an_https_url():
    bad = [k for k, (_, url) in REFERENCES.items() if not url.startswith("https://")]
    assert not bad, bad


def test_report_and_exit_code(tmp_path, monkeypatch):
    results = [("https://a", "ok", "HTTP 200", ["x"]), ("https://b", "broken", "HTTP 404", ["y"]),
               ("https://c", "blocked", "HTTP 403", ["z"])]
    report = format_report(results)
    assert "3 links: 1 ok, 1 blocked or unreachable, 1 broken" in report
    assert "https://b" in report and "HTTP 404" in report

    (tmp_path / "docs").mkdir()
    (tmp_path / "README.md").write_text("https://b.org/x")
    monkeypatch.setattr(linkcheck, "check_all", lambda links, **k: [("https://b.org/x", "broken", "HTTP 404", ["README.md"])])
    assert main(["--root", str(tmp_path), "--report", str(tmp_path / "r.md")]) == 1
    assert (tmp_path / "r.md").exists()
    monkeypatch.setattr(linkcheck, "check_all", lambda links, **k: [("https://b.org/x", "ok", "HTTP 200", ["README.md"])])
    assert main(["--root", str(tmp_path)]) == 0
