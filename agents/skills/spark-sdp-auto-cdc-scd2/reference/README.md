# JD Edwards EnterpriseOne (`F0901` & `F0911`) Functional Reference

> [!NOTE]
> Reference documentation and Markdown snapshots preserved here **strictly for offline convenience and link-rot resilience**. See [`ATTRIBUTION.md`](ATTRIBUTION.md) for upstream source credits, copyright/license summaries, and prompt-removal policy. Refer to the original upstream sources ([Oracle JDE E1 Docs](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1aga/htm/1aga14.htm) and [ERPRef](https://erpref.com/)) for authoritative terms on usage and reproduction.

Domain background for modeling **Oracle JD Edwards EnterpriseOne (JDE E1)** financial extracts (`F0901` Account Master, `F0911` Account Ledger, and related foundation tables) in **Apache Spark 4.3+ Declarative Pipelines (`AUTO CDC`)** and **Delta Lake SCD Type 2** pipelines.

## Contents

| Document | Description |
|---|---|
| [`jde-enterpriseone.md`](jde-enterpriseone.md) | Overview of JDE E1 table naming conventions (`F<system><number>`), General Ledger / A/P / A/R / Foundation / Tax table roles, and public Lakehouse CSV extract layout |
| [`f0901-account-master.md`](f0901-account-master.md) | `F0901` Account Master and `F0902` Account Balances: chart of accounts, posting flow (`P0911` → `R09801` → `F0902`), and per-backend-system join semantics (`bck_sys` + `GLAID = GMAID`) |
| [`f0911-account-ledger.md`](f0911-account-ledger.md) | `F0911` Account Ledger: business meaning, 8-column Lakehouse composite key, Julian dates (`CYYDDD`), change-log re-emission behavior, and SCD Type 2 coalescing patterns |
| [`f0911-account-ledger-details.md`](f0911-account-ledger-details.md) | Archived Markdown export of the standard JDE 9.20 `F0911` table schema (all 141 columns and 24 indexes) captured from [ERPRef](https://erpref.com/920/Table/Detail/F0911) |
| [`ATTRIBUTION.md`](ATTRIBUTION.md) | Upstream credits, legal/copyright summaries for Oracle Docs & ERPRef, convenience-snapshot rationale, and removal commitment |

## Upstream Public Sources

- [Oracle JD Edwards EnterpriseOne General Accounting Documentation (`1aga14.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1aga/htm/1aga14.htm)
- [Oracle JD Edwards EnterpriseOne Console Table Appendix (`1acn07.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1acn/chapter.htm?File=1acn/htm/1acn07.htm)
- [Oracle JD Edwards Processing Journal Entries](https://docs.oracle.com/cd/E16582_01/doc.91/e15112/processjournalentries.htm)
- [Oracle JD Edwards Integrity Reports (`1aga37.htm`)](https://docs.oracle.com/cd/E15156_01/e1apps90pbr0/eng/psbooks/1aga/htm/1aga37.htm)
- [ERPRef JD Edwards Schema Reference](https://erpref.com/) ([`F0911`](https://erpref.com/920/Table/Detail/F0911), [`F0901`](https://erpref.com/920/Table/Detail/F0901), [`F0902`](https://erpref.com/920/Table/Detail/F0902))
