# `F0911` Account Ledger — Functional & SCD2 Modeling Notes

> [!NOTE]
> Synthesized from public Oracle JD Edwards EnterpriseOne documentation and [ERPRef](https://erpref.com/) **strictly for offline convenience**. See [`ATTRIBUTION.md`](ATTRIBUTION.md) for upstream credits, copyright notices, and usage/reproduction terms.

Back to the [functional reference index](README.md) · Full 141-column schema snapshot: [`f0911-account-ledger-details.md`](f0911-account-ledger-details.md).

## Business Meaning

**`F0911`** is the JD Edwards EnterpriseOne **Account Ledger**: the general-ledger (G/L) transaction detail table containing one row per journal-entry line. It captures manual journal entries (`P0911`) alongside G/L distributions posted from subledgers such as Accounts Payable (`F0411`) and Accounts Receivable (`F03B11`).

- Entries are grouped into **batches**. The post program (`R09801`) posts a batch, updates period balances in [`F0902`](f0901-account-master.md), and marks lines posted (`GLPOST = 'P'`).
- Each line references a chart-of-accounts record in [`F0901`](f0901-account-master.md) via `GLAID = F0901.GMAID`.
- Standard JDE Release 9.20 `F0911` defines **141 columns** and **24 indexes** (see [`f0911-account-ledger-details.md`](f0911-account-ledger-details.md)).

## Business Identity & Extract Key

JDE's native primary unique index on `F0911` comprises **7 columns**:

| Order | Column | Meaning |
|---|---|---|
| 1 | `GLDCT` | Document Type |
| 2 | `GLDOC` | Document Number (Voucher / Invoice / Journal Entry) |
| 3 | `GLKCO` | Document Company |
| 4 | `GLDGJ` | Date - For G/L (Julian `CYYDDD`) |
| 5 | `GLJELN` | Journal Entry Line Number |
| 6 | `GLLT` | Ledger Type (e.g. `AA` actual amounts, `CA` foreign currency; UDC `09/LT`) |
| 7 | `GLEXTL` | Line Extension Code |

In a multi-instance Lakehouse pipeline:

1. **Prepend `bck_sys` (8-column business key):** Separate backend JDE instances can generate overlapping document companies and document numbers, so `(bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl)` is the composite SCD Type 2 business key (`keys` in Spark `AUTO CDC`).
2. **Sequence by `export_date`:** `export_date` (ISO-8601 extract timestamp) is the ordering attribute (`sequence_by`) rather than part of the entity identity.

## Frequently Used Columns

| Column(s) | Meaning |
|---|---|
| `GLKCO`, `GLDCT`, `GLDOC`, `GLJELN`, `GLEXTL` | Document company, type, number, journal line, and line extension |
| `GLDGJ` | G/L accounting date in JDE Julian format (`CYYDDD`) |
| `GLLT` | Ledger type (`AA`, `CA`, `RA`, etc., per UDC `09/LT`) |
| `GLPOST` | Posted status (`P` = posted) |
| `GLICU`, `GLICUT` | Batch number and batch type |
| `GLAID` | Short account ID referencing `F0901.GMAID` (scoped by `bck_sys`) |
| `GLMCU`, `GLOBJ`, `GLSUB` | Business unit, object account, and subsidiary |
| `GLSBL`, `GLSBLT` | Subledger and subledger type |
| `GLAA` | Amount (scaled by currency decimal precision rules in `F0013` or exported scaled) |
| `GLCRCD`, `GLCRR` | Currency code and exchange rate |
| `GLFY`, `GLPN`, `GLCTRY` | Fiscal year, fiscal period, and century |
| `GLRE` | Reverse or Void code (`R` / `V`) |
| `GLAN8` | Address book number (customer, supplier, employee) |
| `GLEXA`, `GLEXR` | Alpha explanation and remark |
| `GLUSER`, `GLPID`, `GLUPMJ`, `GLUPMT` | Audit fields: user ID, program ID, update date (Julian), and update time |

Common pipeline lineage additions (non-ERP columns): `bck_sys`, `export_date`, `csv_filename`, `csv_row_num`, and partition fields `extract_year`, `extract_month`, `extract_day`.

### Converting JDE Julian Dates (`CYYDDD`)

JDE dates such as `GLDGJ` and `GLUPMJ` are stored as 6-digit integers `CYYDDD` where `C` is the century offset from `1900`, `YY` is the two-digit year, and `DDD` is the 1-based day of year (`124067` → `2024-03-07`, `127001` → `2027-01-01`). In Spark SQL:

```sql
date_add(make_date(1900 + floor(gldgj / 1000), 1, 1), cast(gldgj % 1000 as int) - 1)
```

## Change-Log vs. Snapshot Semantics

Incremental `F0911` extracts behave as an **append change log**, not a clean CDC stream with `BEFORE`/`AFTER` flags:

1. **Backdated & Future G/L Dates:** An extract written on `2026-12-02` can contain adjustments for historical accounting dates (`GLDGJ = 124067` → `2024-03-07`) or future accruals (`GLDGJ = 127001` → `2027-01-01`). **Extract dates are not accounting dates.**
2. **Repeated Re-emissions:** Unchanged ledger lines frequently re-appear across later daily exports with only updated `export_date` / `csv_filename` / `csv_row_num` values. Naive SCD2 splits history on every delivery and explodes table size.
   - **Solution in Spark 4.3 `AUTO CDC`:** Use `track_history_except_column_list=["export_date", "csv_filename", "csv_row_num", "extract_year", "extract_month", "extract_day"]` so only functional mutations (such as `glaa` restatements or `glre = 'V'` reversals) close the old `__END_AT` interval and open a new version.
3. **Intra-Batch Duplicates:** Duplicate identical rows can occur within the same CSV export; collapse deterministically (`Window.partitionBy(*keys).orderBy(...)`) prior to Delta Lake `MERGE`.
4. **Simple `count(*)` Overstates Ledger Volume:** Query current state by filtering `WHERE __END_AT IS NULL` (in native `AUTO CDC` tables) or `WHERE is_latest = TRUE` (in explicit Delta Lake `MERGE` tables).

## Sources

- [Oracle General Accounting (`1aga14.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1aga/htm/1aga14.htm)
- [Oracle Processing Journal Entries](https://docs.oracle.com/cd/E16582_01/doc.91/e15112/processjournalentries.htm)
- [ERPRef `F0911` (Release 9.20)](https://erpref.com/920/Table/Detail/F0911)
