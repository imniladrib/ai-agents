"""The chart tool (design §6, Requirement 4).

WHY A SEPARATE FILE
    The other tools are pure functions (numbers in, text out). This one WRITES A FILE, a PNG
    image, so it has side effects and a dependency on matplotlib. Keeping it apart keeps
    tools.py simple and fast to import.

HEADLESS RENDERING (Requirement 4.3), THE MODERN WAY
    "Headless" means drawing an image without opening a window, which is what an agent needs
    (it may run in a terminal, a server or a test, where there is no screen).

    Tutorials usually use `import matplotlib.pyplot as plt` and `plt.pie(...)`. pyplot keeps a
    hidden global "current figure" and may try to open a GUI window, which is why the design
    says to call matplotlib.use("Agg") first. We use the newer, recommended approach for
    programs instead: create a `Figure` object directly. It never touches a GUI, has no global
    state (safer when several agents run at once), and needs no backend switch at all.
"""

from __future__ import annotations

import math
import re
from datetime import datetime
from pathlib import Path

from matplotlib.figure import Figure
from strands import tool

# Where charts are saved, relative to the folder you run `lab` from. Tests point this at a
# temporary folder instead (monkeypatch), so they never litter the project. `outputs/` is in
# .gitignore, so charts are never committed.
CHARTS_DIR = Path("outputs/charts")


@tool
def create_financial_chart(
    data_dict: dict[str, float], chart_title: str = "Financial Chart"
) -> str:
    """Draw a pie chart of amounts (for example a budget split) and save it as a PNG image.

    Use this when the user asks to see, chart, plot or visualize a budget or spending.
    Pass the amounts from another tool's result; don't make numbers up.

    Args:
        data_dict: Label -> amount in dollars, for example
            {"Needs": 2500, "Wants": 1500, "Savings": 1000}. Amounts must be numbers, 0 or more,
            and at least one must be greater than 0.
        chart_title: The title shown on the chart and used in the file name.
    """
    # --- 1. Check the data BEFORE drawing, so bad input never creates a file (Req. 4.4). ---
    error = _check_data(data_dict)
    if error:
        return f"Error: {error}"

    labels = list(data_dict)
    values = [float(v) for v in data_dict.values()]

    # --- 2. Draw the pie chart. ---
    fig = Figure(figsize=(6, 6))  # 6 x 6 inches
    ax = fig.subplots()  # the drawing area ("axes") inside the figure
    # autopct="%1.1f%%" prints each slice's percentage with 1 decimal, e.g. "50.0%".
    # startangle=90 starts the first slice at 12 o'clock, which reads more naturally.
    ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.set_title(chart_title)

    # --- 3. Save it: outputs/charts/<title-slug>-<yyyymmdd-hhmmss>.png ---
    path = _new_chart_path(chart_title)
    fig.savefig(path, dpi=150, bbox_inches="tight")  # bbox_inches trims empty margins

    total = sum(values)
    return f"Saved a pie chart of {len(values)} items (total ${total:,.2f}) to {path.resolve()}"


def _check_data(data_dict: object) -> str | None:
    """Return an error message if the data can't be charted, or None if it's fine."""
    if not isinstance(data_dict, dict) or not data_dict:
        return "data_dict is empty. Pass label -> amount pairs, e.g. {'Needs': 2500}."
    for label, value in data_dict.items():
        # bool is a subclass of int in Python (True == 1), so reject it explicitly.
        if isinstance(value, bool) or not isinstance(value, int | float):
            return f"the amount for {label!r} is not a number: {value!r}."
        if not math.isfinite(value):
            return f"the amount for {label!r} is not a finite number: {value!r}."
        if value < 0:
            return f"the amount for {label!r} is negative ({value}). A pie chart needs 0 or more."
    if sum(data_dict.values()) <= 0:
        return "all amounts are 0, so there is nothing to draw."
    return None


def _new_chart_path(title: str) -> Path:
    """A fresh file path from the title and the current time, never overwriting a chart."""
    # A "slug" is a file-name-safe version of the title: "Budget: $5,000!" -> "budget-5-000".
    # re.sub replaces every run of characters that is NOT a-z or 0-9 with one dash.
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] or "chart"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)  # create outputs/charts/ if missing
    path = CHARTS_DIR / f"{slug}-{stamp}.png"  # `/` joins paths with pathlib
    counter = 2
    while path.exists():  # two charts in the same second: add -2, -3, ...
        path = CHARTS_DIR / f"{slug}-{stamp}-{counter}.png"
        counter += 1
    return path
