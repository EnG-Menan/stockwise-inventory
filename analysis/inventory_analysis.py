"""
StockWise - inventory analysis script
=====================================

Reads the CSV files exported from the StockWise Google Sheet
(Products.csv and Stock_Movements.csv) and produces:

  1. A stock summary for every product (current stock, status, value)
  2. A reorder list for products that need restocking
  3. Two charts: current stock vs minimum level, and daily units sold

The stock rules match the AppSheet app:
  - Current stock = total stock received ("In") - total sold ("Out")
  - Status is "Out of stock" (0 or less), "Low" (below MinLevel) or "OK"

Usage (from the repository folder):
    python analysis/inventory_analysis.py
    python analysis/inventory_analysis.py --data data --output output
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

VALID_TYPES = {"In", "Out"}
REQUIRED_PRODUCT_COLUMNS = {"ProductID", "ProductName", "UnitPrice", "MinLevel"}
REQUIRED_MOVEMENT_COLUMNS = {"MovementID", "Date", "ProductID", "Type", "Quantity"}


# ---------------------------------------------------------------------------
# 1. Loading and validating data
# ---------------------------------------------------------------------------

def load_csv(path, required_columns):
    """Load a CSV file and check that the required columns are present.

    Raises FileNotFoundError if the file is missing and ValueError if
    a required column is missing, with a clear message for the user.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")

    df = pd.read_csv(path)
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing columns: {sorted(missing)}")
    return df


def validate_movements(movements):
    """Check stock movements for invalid data before they are used.

    Mirrors the validation rules in the AppSheet app:
      - Type must be "In" or "Out"
      - Quantity must be a whole number greater than 0
    Returns the cleaned movements with Date converted to a date type.
    """
    bad_types = movements[~movements["Type"].isin(VALID_TYPES)]
    if not bad_types.empty:
        ids = bad_types["MovementID"].tolist()
        raise ValueError(f"Invalid movement type in rows: {ids}")

    quantities = pd.to_numeric(movements["Quantity"], errors="coerce")
    bad_qty = movements[quantities.isna() | (quantities <= 0)]
    if not bad_qty.empty:
        ids = bad_qty["MovementID"].tolist()
        raise ValueError(f"Quantity must be greater than 0 in rows: {ids}")

    cleaned = movements.copy()
    cleaned["Quantity"] = quantities.astype(int)
    cleaned["Date"] = pd.to_datetime(cleaned["Date"])
    return cleaned


# ---------------------------------------------------------------------------
# 2. Stock calculations
# ---------------------------------------------------------------------------

def stock_status(current_stock, min_level):
    """Return the stock status label used in the app."""
    if current_stock <= 0:
        return "Out of stock"
    if current_stock < min_level:
        return "Low"
    return "OK"


def calculate_stock(products, movements):
    """Calculate current stock, status and stock value for every product.

    Products with no movements get a current stock of 0.
    """
    signed = movements.copy()
    signed["Signed"] = signed["Quantity"].where(signed["Type"] == "In", -signed["Quantity"])
    totals = signed.groupby("ProductID")["Signed"].sum()

    summary = products.copy()
    summary["CurrentStock"] = summary["ProductID"].map(totals).fillna(0).astype(int)
    summary["StockStatus"] = [
        stock_status(stock, minimum)
        for stock, minimum in zip(summary["CurrentStock"], summary["MinLevel"])
    ]
    summary["StockValue"] = (summary["CurrentStock"] * summary["UnitPrice"]).round(3)
    return summary


def units_sold_per_day(movements):
    """Total units sold ("Out") for each date, in date order."""
    sales = movements[movements["Type"] == "Out"]
    return sales.groupby(sales["Date"].dt.date)["Quantity"].sum().sort_index()


def reorder_list(summary, movements, days=14, cover_days=7):
    """Suggest how many units to reorder for products that are Low or Out of stock.

    Suggested quantity = enough to cover `cover_days` of average sales
    (based on the last `days` days) plus the minimum level, minus current stock.
    """
    end = movements["Date"].max()
    recent = movements[(movements["Type"] == "Out") & (movements["Date"] > end - pd.Timedelta(days=days))]
    avg_daily = recent.groupby("ProductID")["Quantity"].sum() / days

    needs = summary[summary["StockStatus"] != "OK"].copy()
    needs["AvgDailySales"] = needs["ProductID"].map(avg_daily).fillna(0).round(2)
    target = needs["AvgDailySales"] * cover_days + needs["MinLevel"]
    needs["SuggestedOrder"] = (target - needs["CurrentStock"]).clip(lower=0).round().astype(int)
    return needs[["ProductID", "ProductName", "CurrentStock", "MinLevel",
                  "AvgDailySales", "SuggestedOrder"]].reset_index(drop=True)


# ---------------------------------------------------------------------------
# 3. Charts and output files
# ---------------------------------------------------------------------------

def save_charts(summary, daily_sales, output_dir):
    """Save the two charts as PNG files and return their paths."""
    import matplotlib
    matplotlib.use("Agg")  # draw without a screen (needed on GitHub Actions)
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    paths = []

    # Chart 1: current stock against minimum level
    data = summary.sort_values("CurrentStock")
    colours = ["#C0392B" if s != "OK" else "#2F4F6F" for s in data["StockStatus"]]
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(data["ProductName"], data["CurrentStock"], color=colours, label="Current stock")
    ax.scatter(data["MinLevel"], data["ProductName"], color="black", marker="|", s=300,
               label="Minimum level", zorder=3)
    ax.set_xlabel("Units")
    ax.set_title("Current stock vs minimum level (red = needs reorder)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    path = output_dir / "stock_levels.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)

    # Chart 2: units sold per day
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(list(daily_sales.index), daily_sales.values, marker="o", color="#2F4F6F")
    ax.set_ylabel("Units sold")
    ax.set_title("Units sold per day")
    fig.autofmt_xdate()
    fig.tight_layout()
    path = output_dir / "daily_sales.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)

    return paths


def run(data_dir="data", output_dir="output"):
    """Run the full analysis and write the results to `output_dir`."""
    products = load_csv(Path(data_dir) / "Products.csv", REQUIRED_PRODUCT_COLUMNS)
    movements = load_csv(Path(data_dir) / "Stock_Movements.csv", REQUIRED_MOVEMENT_COLUMNS)
    movements = validate_movements(movements)

    summary = calculate_stock(products, movements)
    reorder = reorder_list(summary, movements)
    daily = units_sold_per_day(movements)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary.to_csv(out / "stock_summary.csv", index=False)
    reorder.to_csv(out / "reorder_list.csv", index=False)
    save_charts(summary, daily, out)

    print(f"Products analysed: {len(summary)}")
    print(f"Total stock value: {summary['StockValue'].sum():.3f} OMR")
    print(f"Products needing reorder: {len(reorder)}")
    if not reorder.empty:
        print(reorder.to_string(index=False))
    print(f"Results saved in: {out.resolve()}")
    return summary, reorder


def main():
    parser = argparse.ArgumentParser(description="StockWise inventory analysis")
    parser.add_argument("--data", default="data", help="folder with the exported CSV files")
    parser.add_argument("--output", default="output", help="folder for the results")
    args = parser.parse_args()
    try:
        run(args.data, args.output)
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
