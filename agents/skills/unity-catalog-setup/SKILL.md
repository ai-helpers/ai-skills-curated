---
name: unity-catalog-setup
description: Install, configure, and run the open-source Unity Catalog server from Homebrew on macOS or from a Git checkout, including alternative HTTP ports, launchd services, and H2 or PostgreSQL metadata backends. Use when setting up, starting, or troubleshooting a local Unity Catalog server.
license: MIT
compatibility: "macOS Homebrew or a Unity Catalog Git checkout; Java and build tools required by the selected release"
metadata:
  author: ai-helpers
  version: "0.1.2"
  keywords:
    - unity-catalog
    - macos
    - homebrew
    - postgresql
    - h2
    - lakehouse
---

# Unity Catalog Setup

## Scope and safeguards

Check the installed UC release and its documentation before changing settings:
commands and schema migrations can differ by release. Identify the running
server, its working directory, port, and backend before stopping it or starting
another. Do not overwrite existing configuration, delete a database, migrate
data, or run a schema upgrade without confirming the target and backing it up
when applicable. Never commit credentials or signing keys.

The server reads `etc/conf/server.properties` and
`etc/conf/hibernate.properties` relative to its working directory. H2 database
paths may also be relative to that directory. A missing Hibernate configuration
may cause an in-memory fallback: verify the selected backend rather than
assuming the service name identifies it. Source checkouts and Homebrew installs
can have different configuration and data.

## Install and start

### macOS Homebrew

```bash
brew install unitycatalog
brew info unitycatalog
brew services info unitycatalog
```

`brew services start unitycatalog` uses the packaged service definition, which
passes no port and therefore uses UC's default 8080. For a foreground server on
another port, start the Homebrew executable from its configured working
directory, for example on Apple Silicon:

```bash
cd /opt/homebrew/etc/unitycatalog
/opt/homebrew/opt/unitycatalog/bin/start-uc-server --port 8081
```

Use `brew --prefix` to locate Homebrew on other machines. To run an alternative
port under `brew services`, copy the installed
`$(brew --prefix)/opt/unitycatalog/sh.brew.unitycatalog.plist` to a separate
file, add `--port` and `8081` as separate `ProgramArguments`, and retain its
service label and appropriate working directory. Then run:

```bash
brew services start unitycatalog --file=/absolute/path/to/custom.plist
brew services info unitycatalog
```

Stop the existing UC server before switching definitions; the service files
and ports cannot be used concurrently. The reference example provides H2 and
PostgreSQL profiles and setup instructions in
[`confs/local/`](https://github.com/data-engineering-helpers/mds-in-a-box/tree/main/lakehouse-use-cases-w-spark-ecosystem/001-scd2-w-delta/confs/local).
Check for port conflicts with `lsof -nP -iTCP:8081 -sTCP:LISTEN`. Port 8080 can
already be used by services such as SeaweedFS; if 8081 is occupied, choose a
different free port and configure all clients and pipeline files consistently.

`brew services start` reporting success means launchd accepted the job, not
that UC is running. Check `brew services info unitycatalog` and the API. If it
shows `Loaded: yes` but `Running: no`, inspect the loaded job:

```bash
launchctl print "gui/$(id -u)/sh.brew.unitycatalog" |
  grep -E 'state =|last exit code|working directory =|path ='
```

In the reference PostgreSQL profile, exit 78 with `spawn failed` can mean
`/opt/homebrew/etc/unitycatalog-pg` does not exist. Create its working
directory and private configuration before starting the service; check the
loaded plist's actual working directory rather than relying solely on Homebrew's
formula defaults. If the job launched but exited, inspect its configured
logs and check the Hibernate driver, database access, and schema readiness.
After correcting the configuration, restart with the same custom file and
verify the API again:

```bash
brew services restart unitycatalog --file=/absolute/path/to/custom.plist
```

### Git checkout

Clone [unitycatalog/unitycatalog](https://github.com/unitycatalog/unitycatalog)
and follow the chosen release's build instructions. From the checkout root,
after building the release, start the server and query it in separate terminals:

```bash
bin/start-uc-server --port 8081
bin/uc catalog list --server http://localhost:8081
```

The local source tree's build artifacts and `etc/` configuration are separate
from Homebrew's. Inspect them before switching between installations.
If the source checkout's `bin/uc` fails with `NoClassDefFoundError` for
`org/apache/commons/cli/ParseException`, use the installed Homebrew CLI or build
the checkout's matching release. In the reference example, select Homebrew
explicitly with `make list-uc UC_DIR="$(brew --prefix unitycatalog)"`.

The UC 0.8.0 CLI's default table formatter can fail on wide Spark table schemas.
Request JSON and select the fields needed for a compact list instead:

```bash
UC="$(brew --prefix unitycatalog)/bin/uc"
result=$("$UC" table list --server http://localhost:8081 \
  --catalog unityxt --schema bronze --output json) &&
  printf '%s\n' "$result" | jq -r '.[] | [.name, .table_type, .data_source_format] | @tsv'
```

## PostgreSQL instead of H2

Use [`postgresql-local-server`](../postgresql-local-server/SKILL.md) if needed,
then [`postgresql-db-user-setup`](../postgresql-db-user-setup/SKILL.md) to
provision the database, login, schema, and privileges. For example, use
database `ucdb`, user `ucdba`, and schema `ucdba`. Point a separate UC working
directory's `etc/conf/hibernate.properties` to that database:

```properties
hibernate.connection.driver_class=org.postgresql.Driver
hibernate.connection.url=jdbc:postgresql://localhost:5432/ucdb?currentSchema=ucdba
hibernate.connection.user=ucdba
```

The UC distribution includes the PostgreSQL JDBC driver. When authentication is
required, supply the password through a supported secret mechanism; current UC
releases support `UC_HIBERNATE_CONNECTION_PASSWORD`. For a custom Homebrew
service file, do not assume the invoking shell's environment is inherited.
Alternatively, place `hibernate.connection.password` in a private local
Hibernate file (`chmod 600`), never in a tracked file or plist. UC may warn that
file-based passwords are deprecated. PostgreSQL's `.pgpass` works for `psql`,
not for UC's JDBC connection. A local `trust` rule does not validate passwords.

For UC releases with schema migration support, check the release's upgrade
documentation. Where supported, run `bin/start-uc-server --check-schema` from
the PostgreSQL working directory to inspect readiness without upgrading. On an
empty new schema, the installed release may require
`bin/start-uc-server --upgrade-schema` from the PostgreSQL working directory
before starting the server. An existing database needs a verified backup and a
compatible upgrade plan first. Switching connection settings does not migrate
H2 catalog contents; H2 and PostgreSQL are separate metadata stores, so a newly
initialized PostgreSQL catalog starts empty.

Verify the server's target and port, then list catalogs using
`bin/uc catalog list --server http://localhost:8081`. The reference Spark
example also needs the same endpoint in its Spark and SDP configurations.
An incompatible existing schema may fail `--check-schema`; do not run an
upgrade or delete it as a shortcut. Preserve it and follow the release's
documented migration and backup process, or use a separate empty test schema.

Check listener addresses and authentication before using this setup on a shared
or untrusted network. A development server may listen on all interfaces with
authorization disabled; local PostgreSQL `trust` authentication likewise does
not verify passwords. Restrict exposure or enable appropriate authentication.

## References

* [Unity Catalog server deployment](https://github.com/unitycatalog/unitycatalog/blob/main/docs/server/deployment.md)
* [Unity Catalog server upgrades](https://github.com/unitycatalog/unitycatalog/blob/main/docs/server/upgrades.md)
* [`spark-sdp-auto-cdc-scd2`](../spark-sdp-auto-cdc-scd2/SKILL.md)
