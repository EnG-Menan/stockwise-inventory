# StockWise – AppSheet app definition

AppSheet apps cannot be stored in Git directly, so this file records the app's
configuration. Every change to the app should also be recorded here, so the
version history shows how the app developed.

## Data source

Google Sheet `Inventory_Data` with one tab per table.

| Table | Key | Label | Columns |
|---|---|---|---|
| Users | Email | Name | Email, Name, Role (Enum: Owner, Staff), Active (Yes/No) |
| Categories | CategoryID | CategoryName | CategoryID, CategoryName |
| Suppliers | SupplierID | SupplierName | SupplierID, SupplierName, Phone, Email |
| Products | ProductID | ProductName | ProductID, ProductName, CategoryID (Ref), SupplierID (Ref), UnitPrice (Decimal, 3 digits), MinLevel, Unit |
| Stock_Movements | MovementID | ProductID | MovementID, Date, ProductID (Ref), Type (Enum: In, Out), Quantity, RecordedBy, Note |

Initial values: IDs = `UNIQUEID()`, Date = `TODAY()`, RecordedBy = `USEREMAIL()` (not editable).

## Virtual columns (Products)

| Column | Type | Formula |
|---|---|---|
| CurrentStock | Number | `SUM(SELECT(Stock_Movements[Quantity], AND([ProductID] = [_THISROW].[ProductID], [Type] = "In"))) - SUM(SELECT(Stock_Movements[Quantity], AND([ProductID] = [_THISROW].[ProductID], [Type] = "Out")))` |
| StockStatus | Text | `IF([CurrentStock] <= 0, "Out of stock", IF([CurrentStock] < [MinLevel], "Low", "OK"))` |
| StockValue | Decimal | `[CurrentStock] * [UnitPrice]` |
| UnitsSold | Number | `SUM(SELECT(Stock_Movements[Quantity], AND([ProductID] = [_THISROW].[ProductID], [Type] = "Out")))` |

## Validation and security

| Rule | Where | Expression |
|---|---|---|
| Block a sale above available stock | Stock_Movements → Quantity → Valid If | `AND([_THIS] > 0, OR([Type] = "In", [_THIS] <= [ProductID].[CurrentStock]))` |
| Error message | Quantity → Invalid value error | `"Not enough stock. Available: " & [ProductID].[CurrentStock]` |
| Audit trail | Stock_Movements → Are updates allowed? | Adds only |
| Owner-only editing | Products, Suppliers, Categories, Users → Are updates allowed? | `IF(LOOKUP(USEREMAIL(), "Users", "Email", "Role") = "Owner", "ALL_CHANGES", "READ_ONLY")` |
| Owner-only views and StockValue | Show if / Show? | `LOOKUP(USEREMAIL(), "Users", "Email", "Role") = "Owner"` |
| Low stock highlight | Format rule on Products | `[StockStatus] <> "OK"` → red, bold, warning icon |

## Automation bots

| Bot | Event | Condition / schedule | Task |
|---|---|---|---|
| Low Stock Alert | Data change, Stock_Movements, adds only | `AND([Type] = "Out", [ProductID].[CurrentStock] < [ProductID].[MinLevel])` | Email to Owner with product, stock, minimum and supplier |
| Weekly Report | Schedule | Weekly, Sunday 08:00, Asia/Muscat | Email to Owner with PDF from a Google Doc template |

## Views

- Primary: Dashboard (Owner only), Products, Stock Movements
- Menu: Categories, Suppliers, Users (Owner only)
- Reference (inside Dashboard): Stock Levels chart, Top Sellers chart, Low Stock List (slice `[StockStatus] <> "OK"`)

## Change log

| Date | Change |
|---|---|
| 2026-12-14 | Tables, column types, Ref columns and virtual columns created |
| 2026-12-14 | Validation, Adds only, format rule, owner/staff roles added |
| 2026-12-14 | Low Stock Alert and Weekly Report bots added |
| 2026-12-15 | Dashboard, hidden ID columns, app renamed StockWise, deployment check |
