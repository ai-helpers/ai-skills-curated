# JD Edwards EnterpriseOne (`JDE E1`) Financial Table Architecture

> [!NOTE]
> Synthesized from public Oracle JD Edwards EnterpriseOne documentation and [ERPRef](https://erpref.com/) **strictly for offline convenience**. See [`ATTRIBUTION.md`](ATTRIBUTION.md) for upstream credits, copyright notices, and usage/reproduction terms.

Back to the [functional reference index](README.md).

**Oracle JD Edwards EnterpriseOne** (`JDE E1`) organizes financial and operational tables using the naming scheme `F<system><number>`, where the leading digits denote the ERP module (`00` foundation, `01` address book, `03B` accounts receivable, `04` accounts payable, `09` general accounting, `40` inventory/tax setup). System codes `55`–`59` are reserved for customer-specific extensions. Every column in a table carries a two-letter prefix (for example `GL` in `F0911`, yielding `GLAA`, `GLDOC`, `GLDGJ`, and `GM` in `F0901`, yielding `GMAID`, `GMCO`, `GMMCU`).

## Core Accounting & Foundation Tables

| Area | Table | Role |
|---|---|---|
| General ledger | **[`F0911`](https://erpref.com/920/Table/Detail/F0911)** Account Ledger | Detailed G/L transactions, one record per journal-entry line. See [`f0911-account-ledger.md`](f0911-account-ledger.md) and [`f0911-account-ledger-details.md`](f0911-account-ledger-details.md) |
| General ledger | **[`F0901`](https://erpref.com/920/Table/Detail/F0901)** Account Master | Chart of accounts: business unit, object account, and subsidiary combinations. See [`f0901-account-master.md`](f0901-account-master.md) |
| General ledger | **[`F0902`](https://erpref.com/920/Table/Detail/F0902)** Account Balances | Aggregated balances per account, fiscal year, and ledger type, maintained by post program `R09801` |
| General ledger | **[`F0911Z1`](https://erpref.com/920/Table/Detail/F0911Z1)** | Batch-input (Z-file) interface table used to stage journal entries prior to loading `F0911` |
| Accounts payable | **[`F0411`](https://erpref.com/920/Table/Detail/F0411)** Accounts Payable Ledger | Open and paid supplier vouchers |
| Accounts payable | **[`F0413`](https://erpref.com/920/Table/Detail/F0413)** A/P Matching Document | Payment headers (checks, electronic transfers) |
| Accounts payable | **[`F0414`](https://erpref.com/920/Table/Detail/F0414)** A/P Matching Document Detail | Payment lines linking `F0413` headers to `F0411` vouchers |
| Accounts payable | **[`F0401`](https://erpref.com/920/Table/Detail/F0401)** Supplier Master | Supplier purchasing and payment defaults (tax codes, payment terms) |
| Accounts receivable | **[`F03B11`](https://erpref.com/920/Table/Detail/F03B11)** Customer Ledger | Customer invoices |
| Accounts receivable | **[`F03B13`](https://erpref.com/920/Table/Detail/F03B13)** Receipts Header | Customer payments and cash receipts |
| Accounts receivable | **[`F03B14`](https://erpref.com/920/Table/Detail/F03B14)** Receipts Detail | Receipt lines applied to customer invoices |
| Foundation | **[`F0101`](https://erpref.com/920/Table/Detail/F0101)** Address Book Master | Customers, suppliers, employees, and companies (`AN8` referenced across `F0911`, `F0411`, `F03B11`) |
| Foundation | **[`F0006`](https://erpref.com/920/Table/Detail/F0006)** Business Unit Master | Organizational hierarchy (`MCU`: branches, plants, stores, cost centers) |
| Foundation | **[`F0008`](https://erpref.com/920/Table/Detail/F0008)** Date Fiscal Patterns | Maps calendar dates to fiscal periods and years per company (absent it, derive fiscal periods from `GLFY`/`GLPN` on `F0911`) |
| Foundation | **[`F0009`](https://erpref.com/920/Table/Detail/F0009)** General Constants | System-wide accounting configuration flags |
| Foundation | **[`F0010`](https://erpref.com/920/Table/Detail/F0010)** Company Constants | Company base currency, current fiscal year, and period count |
| Foundation | **[`F0012`](https://erpref.com/920/Table/Detail/F0012)** Automatic Accounting Instructions | Rules mapping business events to G/L accounts |
| Foundation | **[`F0013`](https://erpref.com/920/Table/Detail/F0013)** Currency Codes | ISO currency codes and decimal precision scaling rules (needed to scale `GLAA`) |
| Foundation | **[`F0014`](https://erpref.com/920/Table/Detail/F0014)** Payment Terms | Due-date and discount rules |
| Foundation | **[`F0015`](https://erpref.com/920/Table/Detail/F0015)** Currency Exchange Rates | Historical and current exchange rates between currency pairs |
| Tax | **[`F4008`](https://erpref.com/920/Table/Detail/F4008)** Tax Areas / Rates | Tax authorities, rates, and G/L offset rules |

> Official Oracle table names follow the [JD Edwards EnterpriseOne Console Table Appendix (`1acn07.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1acn/chapter.htm?File=1acn/htm/1acn07.htm) and [Oracle JDE 9.2 Tables and Descriptions](https://docs.oracle.com/en/applications/jd-edwards/supply-chain-manufacturing/9.2/eoacm/tables-and-descriptions.html), supplemented by [ERPRef](https://erpref.com/) (release 9.20).

## Lakehouse Extract & Partitioning Conventions

In multi-instance ERP landscapes, a single Lakehouse bronze/silver layer typically ingests exports from multiple backend JDE instances (`bck_sys`, such as regional ERPs `ERP_EU_01`, `ERP_EU_02`, `ERP_NA_01`):

1. **Snapshot Dimensions (`full`) vs. Incremental Change Logs (`init` / `inc`):**
   - Small master tables such as `F0901`, `F0010`, `F0013`, and `F4008` are refreshed as periodic **full snapshots** per backend system.
   - Large transaction tables such as `F0911` emit an **initial load** (`init`) followed by daily **incremental exports** (`inc`).
   - Standard public terminology reserves **delta** strictly for **Delta Lake**, avoiding confusion between extract batches and storage tables.
2. **Public Comma-CSV Directory Layout (Git-friendly & Spark `readStream`-friendly):**
   - **Account Master (`F0901`):**
     `e1_f0901/bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0901-<bck-sys-id>-full-YYYY-MM-DD-NNNNNN.csv`
   - **Account Ledger (`F0911`):**
     `e1_f0911/bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0911-<bck-sys-id>-{init,inc}-YYYY-MM-DD-NNNNNN.csv`
   - Partition dates (`extract-year`, `extract-month`, `extract-day`) represent when the extract ran, **not** the financial G/L posting date (`GLDGJ`). Always filter accounting reports by `GLDGJ`, `GLFY`, and `GLPN`.

## Sources

- [Oracle: Tables used by the JD Edwards EnterpriseOne Console (`1acn07.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1acn/chapter.htm?File=1acn/htm/1acn07.htm)
- [Oracle JD Edwards 9.2 Tables and Descriptions](https://docs.oracle.com/en/applications/jd-edwards/supply-chain-manufacturing/9.2/eoacm/tables-and-descriptions.html)
- [Oracle Financial Management Reports Guide](https://docs.oracle.com/en/applications/jd-edwards/financials/9.2/eoafg/financial-management-reports-guide.pdf)
- [ERPRef JD Edwards Table Reference](https://erpref.com/)
