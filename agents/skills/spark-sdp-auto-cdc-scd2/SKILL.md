---
name: spark-sdp-auto-cdc-scd2
description: Build and test Slow-Changing Dimension Type 2 (SCD2) pipelines using Apache Spark 4.3+ Declarative Pipelines (SDP AUTO CDC), Delta Lake 4.5.0, and Unity Catalog 0.8.0—including composite business keys and selective history tracking such as JD Edwards EnterpriseOne (F0901 Account Master & F0911 Account Ledger). Use when setting up local or lakehouse Spark 4.3 SDP pipelines, choosing DSv2 connectors, or migrating batch Delta Lake MERGE SCD2 pipelines.
license: MIT
compatibility: "Requires: Java 21+, Python 3.12, uv, pyspark[connect,sql,pipelines]==4.3.0, delta-spark==4.5.0"
metadata:
  author: ai-helpers
  version: "0.2.1"
  keywords:
    - spark
    - declarative-pipelines
    - auto-cdc
    - scd2
    - delta-lake
    - unity-catalog
    - jde-enterpriseone
    - open-lakehouse
---

# Spark 4.3+ Declarative Pipelines (`AUTO CDC`) & SCD Type 2

## Overview

This skill covers building, configuring, and validating **Slowly Changing Dimension Type 2 (SCD2)** pipelines on **Apache Spark 4.3+**, **Delta Lake 4.5.0**, and **Unity Catalog 0.8.0**, using the declarative **`AUTO CDC`** API (`dp.create_auto_cdc_flow` / `AUTO CDC INTO ... STORED AS SCD TYPE 2`) as well as deterministic Delta Lake `MERGE` execution in local Lakehouse sandboxes.

### Key Ecosystem References

* **Apache Spark Declarative Pipelines (SDP) Programming Guide — Auto CDC & SCD Type 2:**
  * [`declarative-pipelines-programming-guide.html#change-data-capture-cdc-with-auto-cdc`](https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#change-data-capture-cdc-with-auto-cdc)
  * [SCD Type 2 specification (Lisa N. Cao)](https://github.com/lisancao/spark/blob/81ebf0d04f403f7510a33ce61ad6570786981df3/docs/declarative-pipelines-programming-guide.md#scd-type-2-keeping-history)
* **Open Lakehouse Community:**
  * [openlakehouse.io](https://openlakehouse.io/) · [Year-End Wrap: Agent Session Bonding, 2026 in Review & Our 2027](https://openlakehouse.io/podcast/year-end-wrap-agent-session-bonding-2026-in-review-and-our-2027)
* **Runnable Reference Implementation (`mds-in-a-box`):**
  * [`data-engineering-helpers/mds-in-a-box` — `001-scd2-w-delta`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/001-scd2-w-delta) (includes checked-in comma-CSV samples for Customer & **JDE EnterpriseOne `F0901`/`F0911`**)
  * [`000-data-setup`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/000-data-setup) (deterministic dataset generators)
* **Local JDE E1 Functional Reference Snapshots ([`reference/`](reference/README.md)):**
  * [`reference/jde-enterpriseone.md`](reference/jde-enterpriseone.md) — JDE module/table taxonomy (`F00xx`, `F0101`, `F03Bxx`, `F04xx`, `F09xx`, `F4008`) & extract layout
  * [`reference/f0901-account-master.md`](reference/f0901-account-master.md) — Chart of Accounts (`F0901`), Balances (`F0902`), and per-backend join keys
  * [`reference/f0911-account-ledger.md`](reference/f0911-account-ledger.md) & [`reference/f0911-account-ledger-details.md`](reference/f0911-account-ledger-details.md) — `F0911` functional semantics and 141-column schema snapshot
  * [`reference/ATTRIBUTION.md`](reference/ATTRIBUTION.md) — upstream credits and license/copyright notices (Oracle Docs & ERPRef)

---

## Verified Component Coordinates (Spark 4.3 / Delta 4.5 / UC 0.8)

| Layer | Package / Coordinate | Notes |
|---|---|---|
| **Python runtime** | `pyspark[connect,sql,pipelines,pandas_on_spark]==4.3.0`, `delta-spark==4.5.0` | Install with `uv sync --python 3.12` |
| **Delta Lake (Spark 4.3)** | `io.delta:delta-spark_4.3_2.13:4.5.0` | Spark Connect uses `delta-connect-server_4.3_2.13:4.5.0` + `delta-connect-client_4.3_2.13:4.5.0` + `com.google.protobuf:protobuf-java:3.25.5` (required by Delta 4.5.0's `MapFieldReflectionAccessor`; `3.24.4` fails with `ClassNotFoundException`) |
| **Unity Catalog (0.8.0)** | `io.unitycatalog:unitycatalog-spark_4.3_2.13:0.8.0` | **Important:** UC `>= 0.6` publishes Spark-minor-versioned coordinates (`unitycatalog-spark_4.3_2.13`, not `_2.13`); pair with a `0.8.0` UC server (optionally PostgreSQL-backed via [`postgresql-db-user-setup`](../postgresql-db-user-setup/SKILL.md)) |
| **Local UC Catalog Config** | `spark.sql.catalog.<cat>=io.unitycatalog.spark.UCSingleCatalog` | Paired with `.uri=http://localhost:8081`, `.token=""`, and `SupportsRowLevelOperations`-compatible catalog tables |

---

## Native Spark 4.3 `AUTO CDC` SCD Type 2 Pattern

`AUTO CDC` maintains `__START_AT` and `__END_AT` interval columns automatically, handles out-of-order late events, and coalesces duplicate or non-tracked updates when `track_history_column_list` or `track_history_except_column_list` is set.

### Python (`dp.create_auto_cdc_flow`)

```python
from pyspark import pipelines as dp
from pyspark.sql import DataFrame, SparkSession

spark = SparkSession.active()

@dp.table
def f_e1_f0911_raw_stream() -> DataFrame:
    return (
        spark.readStream.format("csv")
        .option("header", "true")
        .option("sep", ",")
        .option("recursiveFileLookup", "true")
        .load("samples/jde_e1/e1_f0911")
    )

dp.create_streaming_table(
    name="f_e1_f0911_scd2_auto_cdc",
    comment="JDE E1 F0911 SCD Type 2 history maintained via Spark 4.3 AUTO CDC",
)

dp.create_auto_cdc_flow(
    target="f_e1_f0911_scd2_auto_cdc",
    source="f_e1_f0911_raw_stream",
    keys=["bck_sys", "gldgj", "glkco", "gldct", "gldoc", "gljeln", "gllt", "glextl"],
    sequence_by="export_date",
    stored_as_scd_type=2,
    # Coalesce delivery-only refreshes so technical metadata updates in place
    track_history_except_column_list=[
        "export_date",
        "csv_filename",
        "csv_row_num",
        "extract_year",
        "extract_month",
        "extract_day",
    ],
)
```

### SQL (`CREATE STREAMING TABLE` + `CREATE FLOW ... AS AUTO CDC INTO`)

```sql
CREATE STREAMING TABLE f_e1_f0911_scd2_auto_cdc;

CREATE FLOW f_e1_f0911_scd2_auto_cdc_flow AS
AUTO CDC INTO f_e1_f0911_scd2_auto_cdc
FROM STREAM(f_e1_f0911_raw_stream)
KEYS (bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl)
SEQUENCE BY export_date
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (export_date, csv_filename, csv_row_num, extract_year, extract_month, extract_day);
```

---

## Domain Modeling Case Study: JDE EnterpriseOne (`F0901` & `F0911`)

ERP general ledgers exhibit patterns that break naive CDC pipelines. Standard public naming reserves the word **delta** strictly for **Delta Lake**, using **full** / **initial** (`init`) / **incremental** (`inc`) for extract exports:

1. **Snapshot Master vs. Incremental Ledger:**
   * `F0901` (Account Master): small dimension refreshed per backend system via full snapshots (`bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0901-<bck-sys-id>-full-YYYY-MM-DD-NNNNNN.csv` — columns `bck_sys`, `gmaid`, `gmco`, `gmmcu`, `gmobj`, `gmsub`, `gmdl01`, `gmpec`, `gmcrcd`).
   * `F0911` (Account Ledger): multi-key change log keyed by the 8-column composite identity `(bck_sys, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl)`, where `bck_sys` identifies the backend ERP instance (matching `F0901.bck_sys` when joining on `F0911.glaid = F0901.gmaid`).
2. **Public Comma-CSV Extract Layout:**
   * Uncompressed comma-delimited (`,`) CSV exports under `bck-sys=<bck-sys-id>/extract-year=YYYY/extract-month=MM/extract-day=DD/e1-f0911-<bck-sys-id>-{init,inc}-YYYY-MM-DD-NNNNNN.csv`.
   * Git-friendly small CSVs allow direct online rendering and inspection.
3. **Julian Dates (`GLDGJ` `CYYDDD`):** Convert integer JDE Julian dates (`124067` → `2024-03-07`, `127001` → `2027-01-01`) via:
   `date_add(make_date(1900 + floor(gldgj / 1000), 1, 1), cast(gldgj % 1000 as int) - 1)`.
4. **Coalescing Technical Re-emissions:** Upstream exports frequently re-emit unchanged rows across later dates/files. Excluding non-functional extract metadata (`export_date`, `csv_filename`, `csv_row_num`, `extract_year`, `extract_month`, `extract_day`) from history tracking ensures only real functional changes (e.g., `glaa` amounts or `glre = 'V'` reversals) open a new `__START_AT`/`__END_AT` interval.
5. **Intra-Batch Duplicates:** Always deduplicate duplicate identical keys within a micro-batch deterministically (`Window.partitionBy(*keys).orderBy(...)`) before merging.
6. **Terminology Note ("SCD2" on a Fact Table):** While classical Kimball SCD Type 2 applies to **dimension** entities and `F0911` is logically an accounting **fact** table (ledger transaction lines), Lakehouse and Spark `AUTO CDC` (`STORED AS SCD TYPE 2`) use **SCD2** as the standard shorthand for **keyed valid-time row versioning** (`__START_AT`, `__END_AT`). Because ERP systems mutate existing ledger lines under the same 8-field key rather than solely appending new keys, Type-2 valid-time intervals cleanly capture functional history (equivalent in strict dimensional modeling to a **Type-2 versioned / effective-dated fact history** table).

---

## Local Validation & Runtime Caveats

1. **`spark-pipeline.yml` Storage URI:** Spark 4.3 rejects bare paths; `storage:` must use an explicit scheme (`file:///abs/path/to/storage`).
2. **macOS / VPN Bind Error (`BindException`):** For local Spark Connect, set `SPARK_LOCAL_IP=127.0.0.1` alongside `spark.driver.host=127.0.0.1` and `spark.driver.bindAddress=127.0.0.1`. The standalone customer generator behind `make init-datasets` can fail with the same `sparkDriver` bind error; `SPARK_LOCAL_IP=127.0.0.1 make init-datasets` resolves the reproduced failure. This target overwrites generated datasets, so inspect its output paths before running it; reproduce in isolated storage if existing data must be preserved.
3. **DSv2 `SupportsRowLevelOperations` Requirement & Open-Source Delta 4.5 Workaround:**
   * `AUTO CDC` requires a catalog/table provider implementing DSv2 `SupportsRowLevelOperations` (for example Apache Iceberg or Databricks Lakeflow) with persistent catalog metadata between runs.
   * With open-source **Delta Lake `4.5.0`** (`DeltaTableV2` implements `Table, SupportsWrite, V2TableWithV1Fallback`, not `SupportsRowLevelOperations`), `spark-pipelines run` fails with `AUTOCDC_TARGET_DOES_NOT_SUPPORT_MERGE` (and OSS `pyspark==4.3.0` does not provide `@dp.foreach_batch_sink`).
   * **Runnable OSS workaround (`sdp-006-jde-e1-scd2` in Python & SQL):** Keep `AUTO CDC` reference specs (`sdp-007-jde-e1-auto-cdc`, validated via `spark-pipelines dry-run`) separate from runnable `transformations/` globs; for runnable open-source SDP execution on Spark 4.3 + Delta 4.5 + Unity Catalog, ingest streaming Bronze via `@dp.table` and compute coalesced SCD Type 2 (`__START_AT`, `__END_AT`, `is_latest`) in `@dp.materialized_view` (Python) and `CREATE MATERIALIZED VIEW` (SQL), or use batch `DeltaTable.merge()`. When referencing upstream pipeline datasets in Python over Spark Connect, avoid eager schema RPCs like `.drop(...)` inside `@dp.materialized_view` definitions (project with `.select(...)`), list transformation files explicitly in `libraries:` so streaming sources register cleanly, and pass static configs (`spark.sql.extensions`) on Spark Connect server / CLI `--conf` flags rather than `spark-pipeline.yml`.
4. **Unity Catalog port conflicts:** Start UC with `bin/start-uc-server --port 8081` to avoid conflicts on its default port 8080, which an optional service such as SeaweedFS may use. If 8081 is unavailable, choose another free port and use it consistently in the UC CLI, Spark Connect catalog URI, and each SDP `spark-pipeline.yml`. Existing Git-ignored pipeline files are not updated when samples change; check their catalog URI explicitly.
