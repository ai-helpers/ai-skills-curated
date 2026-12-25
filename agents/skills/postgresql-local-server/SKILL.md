---
name: postgresql-local-server
description: Install, initialize, configure, and run a local PostgreSQL server and client tools on macOS (Homebrew), Fedora/RHEL/Alma/Rocky (dnf + systemd + SELinux), and Ubuntu/Debian (apt + systemd), including pg_hba.conf, custom PGDATA relocation, ~/.pgpass credentials, optional Nginx TCP stream reverse-proxying, and Spark JDBC setup. Use when bootstrapping a local PostgreSQL instance for development, Lakehouse catalogs (Unity Catalog, Iceberg, Hive Metastore), or orchestrators.
license: MIT
compatibility: "macOS (Homebrew), Fedora/RHEL/Alma/Rocky (dnf), or Ubuntu/Debian (apt)"
metadata:
  author: ai-helpers
  version: "0.1.0"
  keywords:
    - postgresql
    - database
    - macos
    - fedora
    - ubuntu
    - systemd
    - jdbc
---

# Local PostgreSQL Server & Client Setup

## Overview

This skill installs and verifies a local **PostgreSQL** server and `psql` client across **macOS**, **Fedora / RHEL-family Linux**, and **Ubuntu / Debian Linux**, following the reference recipes in [`ks-cheat-sheets/db/postgresql`](https://github.com/data-engineering-helpers/ks-cheat-sheets/tree/main/db/postgresql).

After bootstrapping the server, use the companion **`postgresql-db-user-setup`** skill to provision databases, users, and schemas (such as `ucdb`/`ucdba` for Unity Catalog, `lakehouse`, or `airflow`).

---

## 1. Platform Installation & Service Startup

### macOS (Homebrew)

Homebrew installs both the PostgreSQL server and client utilities (`psql`, `pg_isready`, `pg_dump`):

```bash
brew install postgresql@18
brew services start postgresql@18
```

Add the formula binaries to `PATH` if Homebrew marks it keg-only (`brew --prefix postgresql@18`):

```bash
export PATH="$(brew --prefix postgresql@18)/bin:$PATH"
psql --version
pg_isready
```

* Default admin role on macOS Homebrew installs: your local Unix user (`$USER`), connecting over TCP `localhost:5432` or `/tmp` Unix domain socket.

### Fedora / RHEL / Rocky / Alma Linux (`dnf` + `systemd`)

Install client/server packages and initialize the cluster:

```bash
sudo dnf -y install postgresql-server postgresql-contrib libpq-devel
sudo /usr/bin/postgresql-setup --initdb
sudo systemctl enable --now postgresql
sudo systemctl status -l postgresql
```

* Default admin OS & DB user on Linux: `postgres`. Set a password before enabling password auth:

```bash
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '<admin-passwd>';"
```

#### Optional: Relocating `PGDATA` & Enabling Remote TCP Access (SELinux-safe)

When storing cluster data on a separate partition (e.g. `/home/postgres/db`):

```bash
PG_DATA_DIR="/home/postgres/db"
sudo mkdir -p "$PG_DATA_DIR"
sudo systemctl stop postgresql

# Optional: configure port / listen addresses / md5 or scram-sha-256 auth
sudo sed -i -e "s/^#listen_addresses = 'localhost'/listen_addresses = '*'/" /var/lib/pgsql/data/postgresql.conf
# Adjust pg_hba.conf carefully for your trusted CIDR only

sudo rsync -av --quiet /var/lib/pgsql/ "${PG_DATA_DIR}/"
sudo chown -R postgres:postgres "${PG_DATA_DIR}"
sudo semanage fcontext --add --equal /var/lib/pgsql "${PG_DATA_DIR}"
sudo restorecon -rv "${PG_DATA_DIR}"

sudo sed -i -e "s|Environment=PGDATA=.*|Environment=PGDATA=${PG_DATA_DIR}/data|" /usr/lib/systemd/system/postgresql.service
sudo systemctl daemon-reload
sudo systemctl start postgresql
```

#### Optional: Nginx TCP Stream Reverse Proxy (`5432` → `6543`)

If front-ending PostgreSQL (`port = 6543` in `postgresql.conf`) with Nginx (`port 5432` stream block):

```bash
sudo dnf -y install nginx nginx-mod-stream
sudo setsebool -P httpd_can_network_connect 1
sudo nginx -t && sudo systemctl enable --now nginx
```

Configure a `stream { include /etc/nginx/conf.d/stream.*.conf; }` block in `/etc/nginx/nginx.conf` upstreaming port `5432` to `127.0.0.1:6543`.

### Ubuntu / Debian Linux (`apt` + `systemd`)

```bash
sudo apt-get update
sudo apt-get install -y postgresql postgresql-contrib libpq-dev
sudo systemctl enable --now postgresql
sudo systemctl status -l postgresql
```

Set an admin password for TCP (`-h localhost`) connections (default local `pg_hba.conf` uses `peer` over Unix sockets and `scram-sha-256` on `127.0.0.1/32`):

```bash
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '<admin-passwd>';"
```

---

## 2. Passwordless Local CLI via `~/.pgpass`

Store non-interactive credentials with strict permissions (`0600` required by `libpq`/`psql`):

```bash
cat >> ~/.pgpass <<'EOF'
localhost:5432:*:postgres:<admin-passwd>
localhost:5432:ucdb:ucdba:<ucdba-passwd>
EOF
chmod 600 ~/.pgpass
```

Verify connection without interactive prompts:

```bash
psql -h localhost -U "${PG_ADM_USR:-postgres}" -d postgres -c "SELECT version();"
```

*(On macOS Homebrew, substitute `$USER` for `postgres` unless a `postgres` superuser role was created.)*

---

## 3. PostgreSQL JDBC Connector (Apache Spark / Lakehouse)

Download from [jdbc.postgresql.org](https://jdbc.postgresql.org/download/) or pass Maven coordinates directly to Spark / SBT / Ivy:

* Maven coordinate: `org.postgresql:postgresql:42.7.14` (check latest `42.7.x` at Maven Central)
* REPL usage:

```bash
spark-sql --packages org.postgresql:postgresql:42.7.14
```

---

## 4. Troubleshooting Checklist

| Symptom | Likely Cause | Fix |
|---|---|---|
| `connection to server on socket "/tmp/.s.PGSQL.5432" failed` | Service stopped or socket dir differs (`/var/run/postgresql` vs `/tmp`) | Start service (`brew services start` / `systemctl start postgresql`) or pass `-h localhost` |
| `Peer authentication failed for user "postgres"` | Linux socket `peer` auth requires matching OS user (`sudo -u postgres`) | Run with `-h localhost` (TCP auth) or `sudo -u postgres psql` |
| `password file "~/.pgpass" has group or world access` | Permissions looser than `0600` | Run `chmod 600 ~/.pgpass` |
| `Permission denied` starting with custom `PGDATA` on Fedora/RHEL | Missing SELinux label | Run `semanage fcontext --add --equal /var/lib/pgsql "$PG_DATA_DIR"` and `restorecon -rv "$PG_DATA_DIR"` |

## Related Skills

* [`postgresql-db-user-setup`](../postgresql-db-user-setup/SKILL.md) — create application databases, roles, schemas, and privileges (including Unity Catalog `ucdb`/`ucdba`).
* [`ks-cheat-sheets/db/postgresql`](https://github.com/data-engineering-helpers/ks-cheat-sheets/tree/main/db/postgresql) — upstream full cheat sheet.
