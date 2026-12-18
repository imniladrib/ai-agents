"""Tests for budget_agent/charts.py (Task 4.2, Requirement 4).

Every test points CHARTS_DIR at pytest's tmp_path (a fresh, empty folder per test), so no test
ever writes into the real outputs/ folder.
"""

from pathlib import Path

import pytest

from agentlab.budget_agent import charts
from agentlab.budget_agent.charts import create_financial_chart

PNG_SIGNATURE = b"\x89PNG"  # every PNG file starts with these 4 bytes


@pytest.fixture(autouse=True)
def charts_in_tmp(tmp_path, monkeypatch):
    folder = tmp_path / "charts"
    monkeypatch.setattr(charts, "CHARTS_DIR", folder)
    return folder


def test_saves_a_png_and_returns_its_path(charts_in_tmp):
    result = create_financial_chart(
        data_dict={"Needs": 2500, "Wants": 1500, "Savings": 1000}, chart_title="Budget: $5,000"
    )
    assert result.startswith("Saved a pie chart of 3 items (total $5,000.00)")
    path = Path(result.split(" to ")[-1])
    assert path.parent == charts_in_tmp.resolve()
    assert path.name.startswith("budget-5-000-")  # slug of the title + timestamp
    assert path.read_bytes()[:4] == PNG_SIGNATURE


def test_same_title_twice_never_overwrites(charts_in_tmp):
    data = {"A": 1}
    create_financial_chart(data_dict=data, chart_title="Same")
    create_financial_chart(data_dict=data, chart_title="Same")
    assert len(list(charts_in_tmp.glob("same-*.png"))) == 2


def test_title_with_no_letters_gets_a_default_name(charts_in_tmp):
    create_financial_chart(data_dict={"A": 1}, chart_title="$$$")
    assert list(charts_in_tmp.glob("chart-*.png"))


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({}, "data_dict is empty"),
        ({"Rent": -100, "Food": 200}, "negative"),
        ({"Rent": "lots"}, "not a number"),
        ({"Rent": True}, "not a number"),  # True is technically an int in Python
        ({"Rent": float("nan")}, "not a finite number"),
        ({"Rent": 0, "Food": 0}, "all amounts are 0"),
    ],
)
def test_bad_data_returns_error_and_writes_nothing(charts_in_tmp, data, message):
    result = create_financial_chart(data_dict=data)
    assert result.startswith("Error")
    assert message in result
    assert not charts_in_tmp.exists() or not any(charts_in_tmp.iterdir())
