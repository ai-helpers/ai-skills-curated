---
name: postgresql-db-user-setup
description: Provision PostgreSQL databases, roles/users, schemas, and privileges idempotently across macOS local, Linux local, and managed RDS/proxy instances—including standard Lakehouse recipes for Unity Catalog (ucdb/ucdba), Iceberg/Lakehouse catalogs, Hive Metastore, SQLMesh, Airflow, and UUID service-principal roles. Use when preparing backend metadata databases or application schemas on PostgreSQL.
license: MIT
compatibility: "Requires psql client and admin credentials on target PostgreSQL server"
metadata:
  author: ai-helpers
  version: "0.1.0"
  keywords:
    - postgresql
    - unity-catalog
    - sql
    - database-setup
    - lakehouse
    - schema
---

# PostgreSQL Database, User & Schema Setup

## Overview

This skill provides repeatable `psql` provisioning recipes for creating isolated application **databases**, **roles/users**, and **schemas** on PostgreSQL (`15+`–`18`), following [`ks-cheat-sheets/db/postgresql`](https://github.com/data-engineering-helpers/ks-cheat-sheets/tree/main/db/postgresql).

If PostgreSQL is not installed or running yet, use **`postgresql-local-server`** first.

---

## 1. Environment Targeting

Set host and admin user before running commands:

```bash
# macOS (Homebrew)
export PG_SVR="localhost"
export PG_ADM_USR="$USER"

# Linux (Fedora / RHEL / Ubuntu / Debian)
export PG_SVR="localhost"
export PG_ADM_USR="postgres"   # or prefix psql calls with `sudo -u postgres` if using peer socket auth

# Managed RDS / Proxy
export PG_SVR="my-db-proxy.proxy-example.us-east-1.rds.amazonaws.com"
export PG_ADM_USR="postgres"
```

---

## 2. Standard Provisioning Pattern (PostgreSQL 15+)

Since PostgreSQL 15 revoked `CREATE` on the `public` schema for non-owners (`PUBLIC`), explicitly grant schema permissions (and optionally create an application-owned schema):

```bash
APP_DB="appdb"
APP_USR="appuser"
APP_PWD="<strong-password>"

psql -h "$PG_SVR" -U "$PG_ADM_USR" -d postgres -v ON_ERROR_STOP=1 <<SQL
SELECT 'CREATE DATABASE ${APP_DB}'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${APP_DB}')\gexec

DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${APP_USR}') THEN
    CREATE USER ${APP_USR} WITH ENCRYPTED PASSWORD '${APP_PWD}';
  END IF;
END
\$\$;

GRANT ALL PRIVILEGES ON DATABASE ${APP_DB} TO ${APP_USR};
SQL

psql -h "$PG_SVR" -U "$PG_ADM_USR" -d "${APP_DB}" -v ON_ERROR_STOP=1 <<SQL
GRANT ALL ON SCHEMA public TO ${APP_USR};
CREATE SCHEMA IF NOT EXISTS ${APP_USR} AUTHORIZATION ${APP_USR};
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA ${APP_USR} TO ${APP_USR};
ALTER DEFAULT PRIVILEGES IN SCHEMA ${APP_USR} GRANT ALL ON TABLES TO ${APP_USR};
SQL
```

Verify connectivity as the new role:

```bash
psql -h "$PG_SVR" -U "$APP_USR" -d "$APP_DB" -c "SELECT 42 AS nb;"
```

---

## 3. Ready-to-Use Recipes

### Unity Catalog (`ucdb` / `ucdba`)

Used by the Unity Catalog OSS server (`etc/conf/hibernate.properties` or Flyway PostgreSQL configuration):

```bash
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d postgres -c "CREATE DATABASE ucdb;"
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d postgres -c "CREATE USER ucdba WITH ENCRYPTED PASSWORD '<ucdba-pass>'; GRANT ALL PRIVILEGES ON DATABASE ucdb TO ucdba;"
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d ucdb -c "GRANT ALL ON SCHEMA public TO ucdba; CREATE SCHEMA IF NOT EXISTS ucdba AUTHORIZATION ucdba; GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA ucdba TO ucdba;"
```

Verify:

```bash
psql -h "$PG_SVR" -U ucdba -d ucdb -c "SELECT 42 AS nb;"
```

Corresponding `hibernate.properties` settings in Unity Catalog:

```properties
hibernate.connection.driver_class=org.postgresql.Driver
hibernate.connection.url=jdbc:postgresql://localhost:5432/ucdb
hibernate.connection.user=ucdba
hibernate.connection.password=<ucdba-pass>
```

> **Note:** When upgrading between major Unity Catalog server versions (for example `0.5.x` → `0.8.0` which introduces Flyway PostgreSQL migrations), either let Flyway initialize a fresh empty `ucdb` database or test migration compatibility before pointing at an existing `ucdb`.

### Lakehouse & Iceberg REST Catalog (`lakehouse`, `iceberg_catalog`)

```bash
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d postgres -c "CREATE DATABASE lakehouse; CREATE DATABASE iceberg_catalog;"
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d postgres -c "CREATE USER lakehouse WITH ENCRYPTED PASSWORD '<lakehouse-pass>'; GRANT ALL PRIVILEGES ON DATABASE lakehouse TO lakehouse; GRANT ALL PRIVILEGES ON DATABASE iceberg_catalog TO lakehouse;"
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d lakehouse -c "GRANT ALL ON SCHEMA public TO lakehouse; CREATE SCHEMA IF NOT EXISTS lakehouse AUTHORIZATION lakehouse; GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA lakehouse TO lakehouse;"
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d iceberg_catalog -c "GRANT ALL ON SCHEMA public TO lakehouse;"
```

### Other Common Data Stack Services

| Service | Database(s) | User | Notes |
|---|---|---|---|
| **SQLMesh** | `sqlmesh` | `sqlmesh` | `GRANT ALL ON SCHEMA public TO sqlmesh` |
| **Hive Metastore** | `hivemetastore` | `hive` | Store Thrift metastore metadata cleanly outside Derby |
| **Airflow** | `airflow` | `airflow` | SQLAlchemy metadata backend |
| **MinIO / LakeFS** | `minio` / `lakefs` | `minio` / `lakefs` | Metadata / KV store |
| **OpenTREP** | `trep0`, `trep1` | `trep` | Dual DB layout (`trep0` / `trep1`) |

---

## 4. Hyphenated / UUID Role Names (Cloud Service Principals)

Cloud identity systems (Databricks Apps, Azure/AWS/OIDC service principals) often generate UUID role names containing hyphens (`-`), which cause syntax errors if unquoted in SQL. Double-quote the identifier inside shell-escaped quotes:

```bash
PG_USR_SP="7feb8928-6e75-439f-b9bc-9317dfebd2f6"
psql -h "$PG_SVR" -U "$PG_ADM_USR" -d appdb -c \
  "GRANT ALL PRIVILEGES ON DATABASE appdb TO \"${PG_USR_SP}\"; \
   GRANT ALL ON SCHEMA appdb TO \"${PG_USR_SP}\"; \
   GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA appdb TO \"${PG_USR_SP}\";"
```

## Related Skills

* [`postgresql-local-server`](../postgresql-local-server/SKILL.md) — install and run local PostgreSQL on macOS, Fedora/RHEL, or Ubuntu/Debian.
* [`ks-cheat-sheets/db/postgresql`](https://github.com/data-engineering-helpers/ks-cheat-sheets/tree/main/db/postgresql#unity-catalog-database-and-user) — full cheat sheet reference.
