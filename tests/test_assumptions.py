"""
Tests for starmind/assumptions.py and the command-line interface.

These protect three things:
- the assumptions object behaves safely (validation, copies, saving/loading),
- the files in config/ and docs/ stay consistent with the code,
- the command-line options work.
"""

import dataclasses
import json
from pathlib import Path

import pytest

from starmind.assumptions import (
    REFERENCES,
    Assumptions,
    assumptions_markdown,
)
from starmind.thermal import build_assumptions, main

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
def test_defaults_follow_published_spacex_figures():
    """Documents the decision to follow SpaceX's CURRENT published AI1 numbers
    (the design revised in August 2026), not the superseded June 2026 ones."""
    a = Assumptions()
    assert a.power_w == 250e3            # peak compute payload
    assert a.avg_load_w == 175e3         # average compute payload
    assert a.rad_area_m2 == 160.0
    assert a.array_rated_w == 210e3
    assert a.array_specific_power_w_m2 == 250.0
    assert a.vehicle_kw_per_ton == 75.0
    assert a.altitude_km == 575.0        # middle of the FCC 565-585 km sun-synchronous shell


def test_design_temperature_is_junction_limit_minus_drop():
    a = Assumptions(t_junction_limit_c=95.0, dt_junction_to_rad_k=30.0)
    assert a.radiator_design_temp_c == 65.0


# ---------------------------------------------------------------------------
# Copies and immutability
# ---------------------------------------------------------------------------
def test_with_overrides_returns_a_copy_and_leaves_original_alone():
    base = Assumptions()
    changed = base.with_overrides(power_w=200e3, emissivity=0.85)
    assert changed.power_w == 200e3 and changed.emissivity == 0.85
    assert base.power_w == 250e3 and base.emissivity == 0.90


def test_assumptions_cannot_be_modified_in_place():
    a = Assumptions()
    with pytest.raises(dataclasses.FrozenInstanceError):
        a.power_w = 1.0


def test_text_numbers_are_converted():
    """Values arriving from the command line are text; they should convert."""
    a = Assumptions().with_overrides(power_w="200000", steps="360")
    assert a.power_w == 200000.0
    assert a.steps == 360 and isinstance(a.steps, int)


# ---------------------------------------------------------------------------
# Validation: bad input must be rejected with a clear error
# ---------------------------------------------------------------------------
def test_unknown_name_is_rejected_and_valid_names_are_listed():
    with pytest.raises(KeyError) as err:
        Assumptions().with_overrides(powr_w=1)
    assert "power_w" in str(err.value)


@pytest.mark.parametrize("name, bad_value", [
    ("power_w", 0),
    ("power_w", -5),
    ("rad_area_m2", 0),
    ("altitude_km", -1),
    ("emissivity", 0),
    ("emissivity", 1.5),
    ("solar_absorptivity", -0.1),
    ("solar_absorptivity", 1.1),
    ("earth_albedo", 2),
    ("steps", 10),
    ("avg_load_w", 0),
    ("eclipse_load_fraction", 0),
    ("eclipse_load_fraction", 1.2),
    ("battery_dod_max", 0),
    ("battery_dod_max", 1.5),
    ("battery_round_trip_eff", 1.1),
    ("array_degradation_per_year", -0.01),
    ("array_degradation_per_year", 0.5),
    ("design_life_years", 0),
    ("ltan_hours", 25),
    ("constellation_size", 0),
    ("shell_thickness_km", 0),
    ("satellite_mass_kg", 0),
    ("drag_coefficient", 0),
    ("failure_rate_per_year", -0.1),
    ("failure_rate_per_year", 1.5),
    ("avoidance_success", 0),
    ("avoidance_success", 1.2),
    ("lethal_fraction_small_hits", 1.5),
    ("relative_velocity_km_s", 0),
    ("license_years", 0),
    ("brightness_scatter_mag", -1),
    ("observer_latitude_deg", 95),
    ("observer_min_elevation_deg", 90),
    ("sso_ltan_spread_hours", 13),
    ("per_area_magnitude", -1),
    ("satellites_per_launch", 0),
    ("launch_co2_t_per_launch", 0),
    ("launch_climate_multiplier", 0),
    ("deployment_years", 0),
    ("aluminum_mass_fraction", 1.5),
    ("alumina_yield_per_kg_aluminum", 2.5),
    ("ground_pue", 0.9),
    ("grid_carbon_kg_per_kwh", -0.1),
    ("ground_capex_per_kw", 0),
    ("ground_life_years", 0),
    ("electricity_price_per_kwh", -1),
    ("launch_cost_per_kg", -5),
    ("spacecraft_build_cost_per_kw", -5),
    ("n_orbits", 0),
])
def test_out_of_range_values_are_rejected(name, bad_value):
    with pytest.raises(ValueError):
        Assumptions().with_overrides(**{name: bad_value})


def test_fractional_step_count_is_rejected():
    with pytest.raises(ValueError):
        Assumptions().with_overrides(steps=700.5)


def test_absurdly_cold_radiator_is_rejected():
    with pytest.raises(ValueError):
        Assumptions(t_junction_limit_c=50.0, dt_junction_to_rad_k=200.0)


# ---------------------------------------------------------------------------
# Saving and loading
# ---------------------------------------------------------------------------
def test_json_round_trip(tmp_path):
    original = Assumptions(power_w=123456.0, steps=360, emissivity=0.88)
    path = tmp_path / "case.json"
    original.to_json(path)
    assert Assumptions.from_json(path) == original


def test_partial_dict_uses_defaults_and_ignores_underscore_keys():
    a = Assumptions.from_dict({"_comment": "ignore me", "power_w": 99000})
    assert a.power_w == 99000
    assert a.altitude_km == Assumptions().altitude_km


# ---------------------------------------------------------------------------
# Files in the repository stay consistent with the code
# ---------------------------------------------------------------------------
CONFIG_FILES = sorted((REPO_ROOT / "config").glob("*.json"))


def test_config_folder_is_not_empty():
    assert CONFIG_FILES, "expected JSON files in config/"


@pytest.mark.parametrize("path", CONFIG_FILES, ids=lambda p: p.name)
def test_every_config_file_loads(path):
    Assumptions.from_json(path)


def test_default_config_file_matches_code_defaults():
    from_file = Assumptions.from_json(REPO_ROOT / "config" / "default_assumptions.json")
    assert from_file == Assumptions()


def test_assumptions_doc_is_up_to_date():
    """If this fails, run:  python -m starmind.assumptions --write-docs"""
    doc = (REPO_ROOT / "docs" / "assumptions.md").read_text(encoding="utf-8")
    assert doc == assumptions_markdown()


def test_every_assumption_has_units_description_and_source():
    for f in dataclasses.fields(Assumptions):
        for key in ("units", "description", "source"):
            assert f.metadata[key].strip(), f"{f.name} is missing '{key}'"


def test_no_unfinished_source_notes_remain():
    for f in dataclasses.fields(Assumptions):
        assert "TBD" not in f.metadata["source"], f.name


def test_every_cited_reference_exists():
    """Source notes like [R7] must point at a real entry in REFERENCES."""
    import re
    for f in dataclasses.fields(Assumptions):
        for tag in re.findall(r"\[(R\d+)\]", f.metadata["source"]):
            assert tag in REFERENCES, f"{f.name} cites missing {tag}"


def test_every_reference_is_used_somewhere():
    """Each reference must be cited in a source note or in an analysis document."""
    import re
    cited = set()
    for f in dataclasses.fields(Assumptions):
        cited.update(re.findall(r"\[(R\d+)\]", f.metadata["source"]))
    for doc in (REPO_ROOT / "docs").glob("analysis_*.md"):
        cited.update(re.findall(r"\[(R\d+)\]", doc.read_text(encoding="utf-8")))
    assert set(REFERENCES) <= cited, f"uncited: {set(REFERENCES) - cited}"


def test_documents_only_cite_existing_references():
    import re
    for doc in (REPO_ROOT / "docs").glob("analysis_*.md"):
        for tag in re.findall(r"\[(R\d+)\]", doc.read_text(encoding="utf-8")):
            assert tag in REFERENCES, f"{doc.name} cites missing {tag}"


def test_every_assumption_belongs_to_a_documented_group():
    from starmind.assumptions import GROUP_ORDER
    for f in dataclasses.fields(Assumptions):
        assert f.metadata["group"] in GROUP_ORDER, f.name


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------
def test_command_line_runs_and_prints_summary(capsys):
    main(["--beta", "0", "--no-plot"])
    out = capsys.readouterr().out
    assert "ORBITAL PASS" in out and "Eclipse Duration" in out


def test_command_line_set_overrides_value(capsys):
    main(["--beta", "0", "--no-plot", "--set", "rad_area_m2=200"])
    assert "(200 m²)" in capsys.readouterr().out


def test_command_line_config_file_is_used(tmp_path, capsys):
    path = tmp_path / "case.json"
    path.write_text(json.dumps({"altitude_km": 800}), encoding="utf-8")
    main(["--beta", "0", "--no-plot", "--config", str(path)])
    assert "Alt = 800.0 km" in capsys.readouterr().out


def test_set_beats_config_file(tmp_path):
    path = tmp_path / "case.json"
    path.write_text(json.dumps({"power_w": 100000}), encoding="utf-8")
    a = build_assumptions(str(path), ["power_w=250000"])
    assert a.power_w == 250000


def test_malformed_set_option_exits_with_message():
    with pytest.raises(SystemExit):
        build_assumptions(None, ["power_w"])


def test_bad_assumption_on_command_line_exits_cleanly():
    with pytest.raises(SystemExit):
        main(["--beta", "0", "--no-plot", "--set", "emissivity=1.5"])
