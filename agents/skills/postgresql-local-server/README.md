# `postgresql-local-server`

Public AI agent skill to install, initialize, configure, and troubleshoot a local **PostgreSQL** server (`brew` on macOS, `dnf` + `systemd` on Fedora/RHEL, `apt` + `systemd` on Ubuntu/Debian), `~/.pgpass`, optional Nginx TCP stream proxying, and Spark JDBC connectivity.

Derived from [`data-engineering-helpers/ks-cheat-sheets/db/postgresql`](https://github.com/data-engineering-helpers/ks-cheat-sheets/tree/main/db/postgresql).

## Install

```bash
npx skills add ai-helpers/ai-skills-curated postgresql-local-server --global
```
