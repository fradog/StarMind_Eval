"""StarMind Eval: try your own assumptions.

Run locally:   streamlit run app/streamlit_app.py
Hosted:        Streamlit Community Cloud, main file path app/streamlit_app.py
"""

import sys
from pathlib import Path

import streamlit as st

try:
    import starmind  # noqa: F401  (installed with `pip install -e .`)
except ImportError:  # hosted app: use the source folder next to this one
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from starmind import appmodel  # noqa: E402
from starmind.assumptions import Assumptions  # noqa: E402

SITE = "https://fradog.github.io/StarMind_Eval/"
REPO = "https://github.com/fradog/StarMind_Eval"

st.set_page_config(page_title="StarMind Eval: try your own assumptions", layout="wide")


@st.cache_data(show_spinner=False)
def compute(changes_json: str):
    """Headline numbers for a set of changed values (cached by the values)."""
    import json
    mine, error = appmodel.build(json.loads(changes_json))
    if error:
        return None, error
    try:
        return appmodel.comparison_rows(mine), None
    except Exception as exc:  # a model rejected a combination of values
        return None, f"{type(exc).__name__}: {exc}"


specs = appmodel.input_specs()


def reset_to_defaults():
    """Runs before the page is redrawn, so the boxes pick up the new values."""
    for s in specs:
        st.session_state[f"in_{s.name}"] = s.default

# ---- sidebar: one box per assumption, grouped -------------------------------
with st.sidebar:
    st.header("Assumptions")
    st.caption("Change any value. Hover over the (?) for its source. "
               "Defaults are SpaceX's published figures as reported by "
               "secondary sources, plus marked placeholders.")
    st.button("Reset everything to defaults", on_click=reset_to_defaults)
    values = {}
    for group, items in appmodel.specs_by_group(specs):
        with st.expander(group, expanded=(group == "Mission")):
            for s in items:
                label = f"{s.label} ({s.units})" if s.units else s.label
                kwargs = dict(label=label, value=s.default, help=s.help,
                              key=f"in_{s.name}")
                if s.is_int:
                    kwargs.update(step=1)
                else:
                    kwargs.update(step=float(s.step), format="%g")
                if s.min_value is not None:
                    kwargs["min_value"] = type(s.default)(s.min_value)
                if s.max_value is not None:
                    kwargs["max_value"] = type(s.default)(s.max_value)
                values[s.name] = st.number_input(**kwargs)

# ---- main page --------------------------------------------------------------
st.title("StarMind Eval: try your own assumptions")
st.warning(
    "**Preliminary.** An independent, open evaluation of SpaceX's StarMind "
    "orbital AI satellites (first design, AI1). Results show what follows "
    "from the assumptions, not predictions. Several inputs are placeholders "
    "where nothing is published.")
st.markdown(f"Read the full analyses on the [project website]({SITE}) "
            f"or see the code on [GitHub]({REPO}).")

changes = appmodel.changed(values)
mine, error = appmodel.build(values)

if error:
    st.error(f"That combination of values is not allowed: {error}")
    st.stop()

import json  # noqa: E402

with st.spinner("Running the models..."):
    rows, run_error = compute(json.dumps(changes, sort_keys=True))
if run_error:
    st.error(f"The models could not run with these values: {run_error}")
    st.stop()

if changes:
    st.subheader(f"Results with your {len(changes)} changed value"
                 f"{'s' if len(changes) != 1 else ''}")
    st.download_button("Download your changes as a config file",
                       appmodel.config_json(values),
                       file_name="my_assumptions.json", mime="application/json",
                       help="Use it locally with: python -m starmind.summary --config my_assumptions.json")
else:
    st.subheader("Results at the defaults")
    st.info("Change a value in the sidebar to see how each result moves.")

for analysis, items in rows:
    st.markdown(f"#### {analysis}")
    table = {
        "Result": [lbl for lbl, *_ in items],
        "Your assumptions": [y for _, y, _, _ in items],
        "Defaults": [d for _, _, d, _ in items],
        "Changed": ["changed" if diff else "" for *_, diff in items],
    }
    st.table(table)

st.caption("Numbers come from the same models and tests as the project "
           "website. Source for every input: hover its (?) in the sidebar, "
           "or see the assumptions page on the website.")
