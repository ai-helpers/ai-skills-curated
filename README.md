# Knowledge sharing - Curated AI Skills

## Table of Content (ToC)

* [Knowledge sharing \- Curated AI Skills](#knowledge-sharing---curated-ai-skills)
  * [Table of Content (ToC)](#table-of-content-toc)
  * [Overview](#overview)
  * [References](#references)
    * [AI skills](#ai-skills)
      * [Vercel labs](#vercel-labs)
      * [Agent skill formatting](#agent-skill-formatting)
      * [Skills related to dbt](#skills-related-to-dbt)
      * [AI helpers skill sets](#ai-helpers-skill-sets)
        * [Managing Python projects with uv](#managing-python-projects-with-uv)
        * [OpenTREP](#opentrep)
        * [Finance Coach](#finance-coach)
        * [Spark Declarative Pipelines (`AUTO CDC`) & SCD2](#spark-declarative-pipelines-auto-cdc--scd2)
        * [Unity Catalog setup](#unity-catalog-setup)
        * [PostgreSQL Local Server & Database/User Provisioning](#postgresql-local-server--databaseuser-provisioning)
        * [Chrome tab export, Notes queue & Notes repo](#chrome-tab-export-notes-queue--notes-repo)
    * [Data Engineering Helpers](#data-engineering-helpers)
  * [Getting started](#getting-started)
    * [List the skills already installed](#list-the-skills-already-installed)
    * [Install a skill locally](#install-a-skill-locally)
    * [Remove a skill](#remove-a-skill)
    * [Update skills](#update-skills)

Created by [gh-md-toc](https://github.com/ekalinin/github-markdown-toc.go)

## Overview

[This project](https://github.com/ai-helpers/ai-skills-curated)
aims at collecting so-called AI agent/assistant skills (and associated rules).
Each skill set may be installed either locally in a given project or in the user
space, for instance in the `~/.agents/skills/`, where typical assistants/agents
(_e.g._, Copilot, Gemini, Claude) will find them and will be able to use them.

Even though the members of the GitHub organization may be employed by
some companies, they speak on their personal behalf and do not represent
these companies.

## References

### AI skills

#### Vercel labs

* [Vercel labs - Skills homepage](https://skills.sh)
* [GitHub - Vercel labs - Skills](https://github.com/vercel-labs/skills)

#### Agent skill formatting

* [Agent Skills - Specification](https://agentskills.io/specification)

#### Skills related to dbt

* [dbt doc - dbt agent skills](https://docs.getdbt.com/blog/dbt-agent-skills)

#### AI helpers skill sets

* [GitHub - AI Helpers - AI skills curated (this Git repository)](https://github.com/ai-helpers/ai-skills-curated)
* [GitHub - AI Helpers - AI skills curated - Overview notebook](https://github.com/ai-helpers/ai-skills-curated/blob/main/notebooks/000%20-%20KS%20-%20Curated%20AI%20Skills%20-%20Overview.ipynb)

##### Managing Python projects with uv

* [GitHub - AI Helpers / AI Skills curated - `managing-python-projects-with-uv` skill set](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/managing-python-projects-with-uv)
* [Skills.sh - AI Helpers / AI Skills curated - `managing-python-projects-with-uv` skill set](https://skills.sh/ai-helpers/ai-skills-curated/managing-python-projects-with-uv)

##### OpenTREP

* [OpenTREP](https://github.com/trep/opentrep) is a C++/Python travel-request
  interpretation and geographical point-of-reference (POR) search library, indexing
  [OpenTravelData (OPTD)](https://github.com/opentraveldata/opentraveldata) data with
  Xapian, and optionally backed by SQLite3, MySQL/MariaDB, or PostgreSQL.
* [GitHub - AI Helpers / AI Skills curated - `opentrep` skill set](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/opentrep)

##### Finance Coach

* [ai-finance-coach](https://github.com/mmornati/ai-finance-coach) is an open-source,
  privacy-first personal finance platform and MCP server created by Marco Mornati.
  It pulls transactions via EU open banking (PSD2), stores data locally in SQLCipher,
  redacts sensitive PII, and exposes read-only analytical tools over MCP.
* [GitHub - AI Helpers / AI Skills curated - `finance-coach` skill set](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/finance-coach)

##### Spark Declarative Pipelines (`AUTO CDC`) & SCD2

* End-to-end SCD Type 2 patterns on **Apache Spark 4.3+**, **Delta Lake 4.5.0**, and
  **Unity Catalog 0.8.0** (including **JDE EnterpriseOne `F0901` & `F0911`**) based on the
  [`AUTO CDC` SCD Type 2 specification](https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#scd-type-2-keeping-history),
  [Open Lakehouse](https://openlakehouse.io/), and
  [`mds-in-a-box` `001-scd2-w-delta`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/001-scd2-w-delta).
* [GitHub - AI Helpers / AI Skills curated - `spark-sdp-auto-cdc-scd2` skill set](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/spark-sdp-auto-cdc-scd2)

##### Unity Catalog setup

* [`unity-catalog-setup`](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/unity-catalog-setup) — set up Unity Catalog from Homebrew or a Git checkout, including ports and H2/PostgreSQL backends.

##### PostgreSQL Local Server & Database/User Provisioning

* [`postgresql-local-server`](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/postgresql-local-server) — install, configure, and run local PostgreSQL on macOS (Homebrew), Fedora/RHEL (`dnf` + `systemd` + SELinux), and Ubuntu/Debian (`apt` + `systemd`).
* [`postgresql-db-user-setup`](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/postgresql-db-user-setup) — provision PostgreSQL databases, roles, schemas, and privileges (including Unity Catalog `ucdb`/`ucdba`, Iceberg, SQLMesh, Airflow, OpenTREP, and UUID service principals).

##### Chrome tab export, Notes queue & Notes repo

* [`chrome-tab-export`](agents/skills/chrome-tab-export) - standalone Chrome tab
  exporter for signed-in HTML pages and PDF/OpenDocument attachments with
  Markdown metadata (supports separated `--docs-dir`).
* [`notes-queue`](agents/skills/notes-queue) - dependency-free URL saving and
  retry-safe batch processing through the separately installed exporter.
* [`notes-repo`](agents/skills/notes-repo) - initialize, migrate binary
  documents out of Git (`memory/kb/documents/local/`), register cloud-only
  drives (`driveNNN`), build a local SQLite FTS5 + optional RDF/Turtle index,
  and run `search:` queries across local notes, documents, `--driveNNN`,
  `--wd` (QLever Wikidata), and `--osm` (QLever OpenStreetMap).
* Saving works on any host with Python. Browser processing runs on the user's
  macOS laptop with Chrome and `uv`; neither skill performs Git operations.
  Private notes remain in the user's chosen notes directory, never this public
  skills repository by default.

### Data Engineering Helpers

* [Data Engineering Helpers - Knowledge Sharing - AI Skills](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/ai/rules-skills/)
* [Data Engineering Helpers - Knowledge Sharing - Databricks AI Dev Kit](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/ai/databricks-ai-dev-kit/)
* [Data Engineering Helpers - Knowledge Sharing - JavaScript (JS) world](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/programming/js-world/)

## Getting started

### List the skills already installed

* List the skills brought by the current project:

```bash
npx skills list
```

* List the skills installed globally (in the user directory, that is,
  in the `$HOME/.agents/skills/` directory):

```bash
npx skills list -g
```

### Install a skill locally

* The available skill sets may be browsed online: all the skill sets are in the
  [`agents/skills/` directory](https://github.com/ai-helpers/ai-skills-curated/blob/main/agents/skills/)

* In order to install a skill set for generic agents (the `--global` parameter
  will have the skill set installed in the `$HOME/.agents/skills/` global user
  directory):

```bash
npx skills add ai-helpers/ai-skills-curated <sill-set> --global
```

* For instance, for the
  [`managing-python-projects-with-uv`](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/managing-python-projects-with-uv/)
  skill set:

```bash
npx skills add ai-helpers/ai-skills-curated managing-python-projects-with-uv --global
```

### Remove a skill

* In order to remove an installed skill set, use `npx skills remove <skill>`.
  For instance, to remove the `managing-python-projects-with-uv` skill set:

```bash
npx skills remove managing-python-projects-with-uv -g
```

### Update skills

* Upgrade the skills (it fetches potential new releases of the installed skills
  and installs those latest versions):

```bash
npx skills update
```
