# `spark-sdp-auto-cdc-scd2`

Public AI agent skill for **Apache Spark 4.3+ Declarative Pipelines (`AUTO CDC` / `STORED AS SCD TYPE 2`)**, **Delta Lake 4.5.0**, and **Unity Catalog 0.8.0**, grounded in:

- [Apache Spark Declarative Pipelines Programming Guide — Auto CDC & SCD Type 2](https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#scd-type-2-keeping-history)
- [Open Lakehouse Community](https://openlakehouse.io/)
- [`data-engineering-helpers/mds-in-a-box` — `001-scd2-w-delta`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/001-scd2-w-delta) (including synthetic Customer & **JDE EnterpriseOne `F0901`/`F0911`** pipelines)
- [`reference/`](reference/README.md) — JDE EnterpriseOne (`F0901` & `F0911`) functional notes and third-party schema reference snapshots (see [`reference/ATTRIBUTION.md`](reference/ATTRIBUTION.md))

## Install

```bash
npx skills add ai-helpers/ai-skills-curated spark-sdp-auto-cdc-scd2 --global
```
