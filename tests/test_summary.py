"""Tests that docs/summary.md agrees with the models."""

from pathlib import Path

import pytest

from starmind.summary import headline_numbers

SUMMARY = Path(__file__).resolve().parent.parent / "docs" / "summary.md"


@pytest.fixture(scope="module")
def rows():
    return headline_numbers()


def test_summary_document_exists():
    assert SUMMARY.exists()


def test_every_headline_number_appears_in_the_document(rows):
    text = SUMMARY.read_text(encoding="utf-8")
    missing = [f"{r.analysis}: {r.label} = {r.text!r}" for r in rows if r.text not in text]
    assert not missing, "docs/summary.md is out of step with the models:\n" + "\n".join(missing)


def test_all_five_analyses_are_covered(rows):
    assert {r.analysis for r in rows} == {"Thermal", "Power", "Debris", "Astronomy", "Terrestrial"}


def test_keys_are_unique(rows):
    keys = [r.key for r in rows]
    assert len(keys) == len(set(keys))


def test_headline_numbers_change_when_assumptions_change():
    from starmind.assumptions import Assumptions
    base = {r.key: r.text for r in headline_numbers()}
    changed = {r.key: r.text for r in headline_numbers(Assumptions().with_overrides(rad_area_m2=200.0))}
    assert base["peak_margin"] != changed["peak_margin"]


def test_every_reference_cited_in_summary_exists():
    import re
    from starmind.assumptions import REFERENCES
    cited = set(re.findall(r"R\d+", SUMMARY.read_text(encoding="utf-8")))
    assert cited and cited <= set(REFERENCES)
