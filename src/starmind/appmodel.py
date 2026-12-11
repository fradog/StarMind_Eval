"""The logic behind the Streamlit app, kept separate so it can be tested
without Streamlit installed.

The app (``app/streamlit_app.py``) only draws widgets. Everything that decides
*what* to draw or *what a change means* lives here:

* ``input_specs``   one description per assumption: label, units, bounds,
                    step, help text, group (all read from the metadata in
                    ``assumptions.py``, so a new assumption appears in the
                    app automatically);
* ``build``         turns the user's edited values into a validated
                    ``Assumptions``, or an error message;
* ``changed``       which values differ from the defaults;
* ``comparison_rows`` headline numbers for the user's values next to the
                    defaults.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, fields
from typing import Any

from starmind.assumptions import GROUP_ORDER, Assumptions


@dataclass(frozen=True)
class InputSpec:
    name: str
    label: str
    units: str
    group: str
    default: float | int
    is_int: bool
    min_value: float | None
    max_value: float | None
    step: float
    help: str


def step_for(value: float, is_int: bool) -> float:
    """A step about one hundredth of the value's size (1 for whole numbers)."""
    if is_int:
        return 1
    if value == 0:
        return 0.1
    return 10.0 ** (math.floor(math.log10(abs(value))) - 1)


def input_specs(defaults: Assumptions | None = None) -> list[InputSpec]:
    """One spec per assumption, in the order of ``GROUP_ORDER``."""
    base = defaults or Assumptions()
    specs = []
    for f in fields(base):
        meta = f.metadata
        value = getattr(base, f.name)
        is_int = f.type is int
        lo, hi = meta["min_value"], meta["max_value"]
        if lo is None and meta["positive"]:
            lo = 0.0  # "greater than 0" is enforced by Assumptions itself
        help_text = (f"{meta['description']}\n\nSource and notes: {meta['source']}")
        specs.append(InputSpec(
            name=f.name, label=meta["description"], units=meta["units"],
            group=meta["group"], default=value, is_int=is_int,
            min_value=lo, max_value=hi, step=step_for(value, is_int),
            help=help_text))
    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    return sorted(specs, key=lambda s: order.get(s.group, len(order)))


def specs_by_group(specs: list[InputSpec]) -> list[tuple[str, list[InputSpec]]]:
    groups: dict[str, list[InputSpec]] = {}
    for s in specs:
        groups.setdefault(s.group, []).append(s)
    return list(groups.items())


def changed(values: dict[str, Any], defaults: Assumptions | None = None) -> dict[str, Any]:
    """The entries of ``values`` that differ from the defaults."""
    base = (defaults or Assumptions()).to_dict()
    out = {}
    for name, v in values.items():
        if name in base and v != base[name]:
            out[name] = v
    return out


def build(values: dict[str, Any]) -> tuple[Assumptions | None, str | None]:
    """Create ``Assumptions`` from edited values.

    Returns ``(assumptions, None)`` on success or ``(None, message)`` if the
    values are not allowed (out of range, wrong layer order, and so on).
    """
    try:
        return Assumptions().with_overrides(**changed(values)), None
    except (ValueError, KeyError) as exc:
        return None, str(exc)


def config_json(values: dict[str, Any]) -> str:
    """Only the changed values, in the format ``--config`` reads."""
    return json.dumps(changed(values), indent=2, sort_keys=True) + "\n"


def comparison_rows(mine: Assumptions, defaults: Assumptions | None = None):
    """Headline numbers for both settings, grouped by analysis.

    Returns ``[(analysis, [(label, yours, default, differs), ...]), ...]``.
    """
    from starmind import summary

    base = defaults or Assumptions()
    theirs = {h.key: h for h in summary.headline_numbers(mine)}
    ours = summary.headline_numbers(base)
    grouped: dict[str, list] = {}
    for h in ours:
        y = theirs[h.key].text
        grouped.setdefault(h.analysis, []).append((h.label, y, h.text, y != h.text))
    return list(grouped.items())
