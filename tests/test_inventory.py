"""Automated tests for the StockWise analysis script (run with: pytest)."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import inventory_analysis as ia  # noqa: E402


@pytest.fixture
def products():
    return pd.DataFrame({
        "ProductID": ["P1", "P2", "P3"],
        "ProductName": ["Rice", "Oil", "Sugar"],
        "UnitPrice": [3.9, 2.1, 0.95],
        "MinLevel": [10, 10, 5],
    })


@pytest.fixture
def movements():
    data = pd.DataFrame({
        "MovementID": ["M1", "M2", "M3", "M4", "M5"],
        "Date": ["2026-12-01", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-03"],
        "ProductID": ["P1", "P2", "P1", "P2", "P3"],
        "Type": ["In", "In", "Out", "Out", "In"],
        "Quantity": [30, 12, 5, 9, 4],
    })
    return ia.validate_movements(data)


def test_current_stock_is_in_minus_out(products, movements):
    """T-PY1: stock = received - sold (same rule as the AppSheet virtual column)."""
    summary = ia.calculate_stock(products, movements).set_index("ProductID")
    assert summary.loc["P1", "CurrentStock"] == 25   # 30 in - 5 out
    assert summary.loc["P2", "CurrentStock"] == 3    # 12 in - 9 out


def test_stock_status_labels(products, movements):
    """T-PY2: products below their minimum are flagged Low."""
    summary = ia.calculate_stock(products, movements).set_index("ProductID")
    assert summary.loc["P1", "StockStatus"] == "OK"
    assert summary.loc["P2", "StockStatus"] == "Low"
    assert summary.loc["P3", "StockStatus"] == "Low"   # 4 is below minimum 5
    assert ia.stock_status(0, 5) == "Out of stock"


def test_invalid_movements_are_rejected():
    """T-PY3: invalid type or zero/negative quantity raises an error."""
    bad_type = pd.DataFrame({"MovementID": ["M1"], "Date": ["2026-12-01"],
                             "ProductID": ["P1"], "Type": ["Sold"], "Quantity": [2]})
    with pytest.raises(ValueError):
        ia.validate_movements(bad_type)

    bad_qty = pd.DataFrame({"MovementID": ["M2"], "Date": ["2026-12-01"],
                            "ProductID": ["P1"], "Type": ["Out"], "Quantity": [0]})
    with pytest.raises(ValueError):
        ia.validate_movements(bad_qty)


def test_reorder_list_only_includes_low_stock(products, movements):
    """T-PY4: only Low / Out of stock products appear, with a positive order quantity."""
    summary = ia.calculate_stock(products, movements)
    reorder = ia.reorder_list(summary, movements)
    assert set(reorder["ProductID"]) == {"P2", "P3"}
    assert (reorder["SuggestedOrder"] > 0).all()


def test_missing_file_gives_clear_error(tmp_path):
    """T-PY5: a missing data file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        ia.load_csv(tmp_path / "missing.csv", ia.REQUIRED_PRODUCT_COLUMNS)


def test_full_run_creates_output_files(tmp_path):
    """T-PY6: the full analysis on the sample data writes all output files."""
    data_dir = Path(__file__).resolve().parents[1] / "data"
    ia.run(data_dir, tmp_path)
    for name in ["stock_summary.csv", "reorder_list.csv", "stock_levels.png", "daily_sales.png"]:
        assert (tmp_path / name).exists()
