# `F0901` Account Master & `F0902` Account Balances

> [!NOTE]
> Synthesized from public Oracle JD Edwards EnterpriseOne documentation and [ERPRef](https://erpref.com/) **strictly for offline convenience**. See [`ATTRIBUTION.md`](ATTRIBUTION.md) for upstream credits, copyright notices, and usage/reproduction terms.

Back to the [functional reference index](README.md).

| Table | Name | Role |
|---|---|---|
| **`F0901`** | Account Master | Chart of accounts: business unit (`MCU`), object (`OBJ`), subsidiary (`SUB`), description (`GMDL01`), posting edit code (`GMPEC`), currency code (`GMCRCD`), account level of detail, and account type. Each account receives an instance-scoped short account ID (`GMAID`). |
| **`F0911`** | [`Account Ledger`](f0911-account-ledger.md) | General-ledger transaction lines (debits, credits, G/L dates, document types, batches, users). |
| **`F0902`** | Account Balances | Summarized period balances per account, fiscal year, and ledger type, maintained by post program `R09801`. |

## Functional Relationships

- **`F0901` is the parent of `F0911`:** Every ledger line in `F0911` references a chart-of-accounts entry through `F0911.GLAID = F0901.GMAID`.
- **Posting flow:** Journal entries are entered into `F0911` (for example via program `P0911`); batches are reviewed, approved, and posted by report `R09801`, which updates balances in `F0902` and marks `F0911` lines posted (`GLPOST = 'P'`).
- **Integrity verification:** Standard JDE integrity reports verify that every `F0911` line maps to a valid `F0901` account and that posted `F0911` lines reconcile with `F0902` balances.

## Lakehouse Modeling Notes

- **Per-backend full snapshots:** `F0901` changes slowly and is typically exported as full snapshots per backend ERP instance (`bck_sys`) under `bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0901-<bck-sys-id>-full-YYYY-MM-DD-NNNNNN.csv` (`F0901` overwrite / materialized view).
- **Scoped joins (`bck_sys` + `AID`):** Because short account IDs (`GMAID` / `GLAID`) are assigned locally per JDE instance, different backend systems can assign identical numeric `AID` strings to unrelated accounts. Always join on **both** `bck_sys` and account ID:

```sql
SELECT l.*, a.gmco, a.gmmcu, a.gmobj, a.gmsub, a.gmdl01
FROM f_e1_f0911_scd2 l
INNER JOIN e1_f0901 a
  ON l.bck_sys = a.bck_sys
 AND l.glaid = a.gmaid
WHERE l.is_latest = TRUE;
```

- **When `F0902` is omitted:** If a Lakehouse feed only ingests `F0901` and `F0911`, period balances must be aggregated from posted (`glpost = 'P'`) current `F0911` rows.

## Sources

- [ERPRef `F0901`](https://erpref.com/920/Table/Detail/F0901) · [ERPRef `F0902`](https://erpref.com/920/Table/Detail/F0902)
- [Oracle General Accounting (`1aga14.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1aga/htm/1aga14.htm)
- [Oracle Processing Journal Entries](https://docs.oracle.com/cd/E16582_01/doc.91/e15112/processjournalentries.htm)
- [Oracle Integrity Reports (`1aga37.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1aga/htm/1aga37.htm)
