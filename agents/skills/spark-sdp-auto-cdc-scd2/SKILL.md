---
name: spark-sdp-auto-cdc-scd2
description: Build and test Slow-Changing Dimension Type 2 (SCD2) pipelines using Apache Spark 4.3+ Declarative Pipelines (SDP AUTO CDC), Delta Lake 4.5.0, and Unity Catalog 0.8.0—including composite business keys and selective history tracking such as JD Edwards EnterpriseOne (F0901 Account Master & F0911 Account Ledger). Use when setting up local or lakehouse Spark 4.3 SDP pipelines, choosing DSv2 connectors, or migrating batch Delta MERGE SCD2 pipelines.
license: MIT
compatibility: "Requires: Java 21+, Python 3.12, uv, pyspark[connect,sql,pipelines]==4.3.0, delta-spark==4.5.0"
metadata:
  author: ai-helpers
  version: "0.1.0"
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

This skill covers building, configuring, and validating **Slowly Changing Dimension Type 2 (SCD2)** pipelines on **Apache Spark 4.3+**, **Delta Lake 4.5.0**, and **Unity Catalog 0.8.0**, using the declarative **`AUTO CDC`** API (`dp.create_auto_cdc_flow` / `AUTO CDC INTO ... STORED AS SCD TYPE 2`) as well as deterministic Delta `MERGE` execution in local Lakehouse sandboxes.

### Key Ecosystem References

* **Apache Spark Declarative Pipelines (SDP) Programming Guide — Auto CDC & SCD Type 2:**
  * [`declarative-pipelines-programming-guide.html#change-data-capture-cdc-with-auto-cdc`](https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#change-data-capture-cdc-with-auto-cdc)
  * [SCD Type 2 specification (Lisa N. Cao)](https://github.com/lisancao/spark/blob/81ebf0d04f403f7510a33ce61ad6570786981df3/docs/declarative-pipelines-programming-guide.md#scd-type-2-keeping-history)
* **Open Lakehouse Community:**
  * [openlakehouse.io](https://openlakehouse.io/) · [Year-End Wrap: Agent Session Bonding, 2026 in Review & Our 2027](https://openlakehouse.io/podcast/year-end-wrap-agent-session-bonding-2026-in-review-and-our-2027)
* **Runnable Reference Implementation (`mds-in-a-box`):**
  * [`data-engineering-helpers/mds-in-a-box` — `001-scd2-w-delta`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/001-scd2-w-delta) (includes synthetic Customer & **JDE EnterpriseOne `F0901`/`F0911`** pipelines)
  * [`000-data-setup`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/000-data-setup) (deterministic dataset generators)

---

## Verified Component Coordinates (Spark 4.3 / Delta 4.5 / UC 0.8)

| Layer | Package / Coordinate | Notes |
|---|---|---|
| **Python runtime** | `pyspark[connect,sql,pipelines,pandas_on_spark]==4.3.0`, `delta-spark==4.5.0` | Install with `uv sync --python 3.12` (PySpark checks `pandas < 3.0.0` warnings) |
| **Delta Lake (Spark 4.3)** | `io.delta:delta-spark_4.3_2.13:4.5.0` | Spark Connect uses `delta-connect-server_4.3_2.13:4.5.0` + `delta-connect-client_4.3_2.13:4.5.0` + `com.google.protobuf:protobuf-java:3.24.4` |
| **Unity Catalog (0.8.0)** | `io.unitycatalog:unitycatalog-spark_4.3_2.13:0.8.0` | **Important:** UC `>= 0.6` publishes Spark-minor-versioned coordinates (`unitycatalog-spark_4.3_2.13`, not `_2.13`) |
| **Local UC Catalog Config** | `spark.sql.catalog.<cat>=io.unitycatalog.spark.UCSingleCatalog` | Paired with `.uri=http://localhost:8080`, `.token=""`, and `SupportsRowLevelOperations`-compatible catalog tables |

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
    return spark.readStream.format("parquet").load("../data/jde_e1/e1_f0911/init")

dp.create_streaming_table(
    name="f_e1_f0911_scd2_auto_cdc",
    comment="JDE E1 F0911 SCD Type 2 history maintained via Spark 4.3 AUTO CDC",
)

dp.create_auto_cdc_flow(
    target="f_e1_f0911_scd2_auto_cdc",
    source="f_e1_f0911_raw_stream",
    keys=["src_env", "gldgj", "glkco", "gldct", "gldoc", "gljeln", "gllt", "glextl"],
    sequence_by="date_upd_dw",
    stored_as_scd_type=2,
    # Coalesce delivery-only refreshes so technical metadata updates in place
    track_history_except_column_list=[
        "date_upd_dw",
        "flag_dw",
        "num_lines",
        "csv_filename",
        "extract_date",
    ],
)
```

### SQL (`CREATE STREAMING TABLE ... FLOW AUTO CDC`)

```sql
CREATE STREAMING TABLE f_e1_f0911_scd2_auto_cdc
FLOW AUTO CDC
FROM STREAM(f_e1_f0911_raw_stream)
KEYS (src_env, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl)
SEQUENCE BY date_upd_dw
STORED AS SCD TYPE 2
TRACK HISTORY ON * EXCEPT (date_upd_dw, flag_dw, num_lines, csv_filename, extract_date);
```

---

## Domain Modeling Case Study: JDE EnterpriseOne (`F0901` & `F0911`)

ERP general ledgers exhibit patterns that break naive CDC pipelines:

1. **Snapshot Master vs. Incremental Ledger:**
   * `F0901` (Account Master): small dimension refreshed by full snapshots (`gmaid` short account ID, `gmco`, `gmmcu`, `gmobj`, `gmsub`, `gmdl01`).
   * `F0911` (Account Ledger): multi-key change log keyed by the 8-column composite identity `(src_env, gldgj, glkco, gldct, gldoc, gljeln, gllt, glextl)`.
2. **Julian Dates (`GLDGJ` `CYYDDD`):** Convert integer JDE Julian dates (`124067` → `2024-03-07`, `127001` → `2027-01-01`) via:
   `date_add(make_date(1900 + floor(gldgj / 1000), 1, 1), cast(gldgj % 1000 as int) - 1)`.
3. **Coalescing Technical Re-emissions:** Upstream extracts frequently re-emit unchanged rows across later dates/files. Excluding technical columns (`date_upd_dw`, `extract_date`, `csv_filename`, `num_lines`, `flag_dw`) from history tracking ensures only real functional changes (e.g., `glaa` zeroings or `glre = 'V'` reversals) open a new `__START_AT`/`__END_AT` interval.
4. **Intra-Batch Duplicates:** Always deduplicate duplicate identical keys within a micro-batch deterministically (`Window.partitionBy(*keys).orderBy(...)`) before merging.

---

## Local Validation & Runtime Caveats

1. **`spark-pipeline.yml` Storage URI:** Spark 4.3 rejects bare paths; `storage:` must use an explicit scheme (`file:///abs/path/to/storage`).
2. **macOS / VPN Bind Error (`BindException`):** Set `SPARK_LOCAL_IP=127.0.0.1` alongside `spark.driver.host=127.0.0.1` and `spark.driver.bindAddress=127.0.0.1`.
3. **DSv2 `SupportsRowLevelOperations` Requirement:**
   * `AUTO CDC` requires a catalog/table provider implementing DSv2 `SupportsRowLevelOperations` (for example Apache Iceberg or Databricks Lakeflow) with persistent catalog metadata between runs.
   * With open-source **Delta Lake `4.5.0`** (`DeltaCatalog`), default streaming tables fail at runtime with `AUTOCDC_TARGET_DOES_NOT_SUPPORT_MERGE`. Enabling `DeltaV2TransactionalCatalog` (`spark.databricks.delta.v2.enableMode=STRICT`, `spark.databricks.delta.v2.transactions.enabled=true`) unlocks DSv2 registration, though full `AUTO CDC` micro-batch `ReplaceData` currently hits an upstream Catalyst `MISSING_ATTRIBUTES` issue on DeltaV2 auxiliary state tables; validate graphs with `spark-pipelines dry-run` locally and use deterministic `DeltaTable.merge()` (`@dp.foreach_batch_sink` or batch jobs) when targeting OSS Delta `4.5.0` until resolved upstream.
