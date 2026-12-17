# StockWise – Inventory Management for Small Businesses

StockWise helps small shops in Oman track stock, avoid running out of popular items,
and see sales at a glance. It was built for the Emerging Software Techniques (IT06-6)
group project at Majan University College.

## What is in this repository

| Folder | Contents |
|---|---|
| `appsheet/` | The AppSheet app definition: tables, formulas, rules, bots and a change log |
| `analysis/` | Python script that analyses the exported data and produces a reorder list and charts |
| `tests/` | Automated tests (pytest) for the analysis script |
| `data/` | Sample data exported from the app's Google Sheet as CSV |
| `docs/screenshots/` | Screenshots of the app used in the report |
| `.github/workflows/` | GitHub Actions workflow that runs the tests on every push |

## The app

The main application is built with **Google AppSheet** (no-code) on a Google Sheets data source.
It provides owner and staff roles, stock in and sales recording, a block on sales above
available stock, low-stock email alerts, a weekly PDF report and an owner dashboard.
See [`appsheet/app-definition.md`](appsheet/app-definition.md) for the full configuration.

## Running the analysis

1. In the Google Sheet, export the `Products` and `Stock_Movements` tabs as CSV
   (File → Download → Comma-separated values) into the `data/` folder.
2. Install the requirements and run the script:

```bash
pip install -r requirements.txt
python analysis/inventory_analysis.py
```

Results are saved in `output/`: `stock_summary.csv`, `reorder_list.csv`,
`stock_levels.png` and `daily_sales.png`.

## Running the tests

```bash
pytest -v
```

The same tests run automatically on GitHub Actions for every push and pull request
(see the **Actions** tab).

## Team

| Member | Main responsibilities |
|---|---|
| Menna | Requirements and design, AppSheet app development, automation, GitHub and CI setup |
| Yara | Introduction and problem definition, testing, documentation |
| Shams | Evaluation, security and sustainability, report editing |


| Yara | Introduction and problem definition, testing, documentation |
| Shams | Evaluation, security and sustainability, report editing |
