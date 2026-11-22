# finance-coach — AI Personal Finance Coach Skill

## What this skill does

Helps you install, configure, operate, and extend [ai-finance-coach](https://github.com/mmornati/ai-finance-coach), an open-source, privacy-first personal finance application developed by Marco Mornati.

It enables AI assistants (such as Google AntiGravity, Claude Code, Cursor, Copilot, or Ollama-based local agents) to interact securely with personal finance data using:
- **Strict Privacy Safeguards**: Local encrypted SQLCipher database, automatic PII redaction, and egress policy control.
- **Model-Independent LLM Backends**: Support for Google AntiGravity (`agy`), Claude Code, Anthropic API, Ollama, and OpenAI-compatible endpoints.
- **Model Context Protocol (MCP)**: Embedded MCP server (`coach mcp serve`) exposing read-only analytical tools so agents never touch raw banking tables directly.
- **Automated Workflows**: PSD2 bank synchronization (via Enable Banking), transaction categorization, cashflow forecasting, subscription auditing, and health checks.

---

## When to use it

- You are setting up or configuring `ai-finance-coach` on your machine.
- You want to connect an AI assistant (AntiGravity, Claude Desktop, Cursor, etc.) to your financial coach via MCP.
- You are troubleshooting configuration issues, bank synchronization, or the local web UI (`coach ui`).
- You are developing or extending `ai-finance-coach` (adding new backends, crafting new analytical tools, improving transaction categorization heuristics, or writing unit tests).
- You want to submit bug fixes or feature Pull Requests upstream to `mmornati/ai-finance-coach`.

---

## Quick start (for humans)

### 1. Install or Update the Skill

You can install this skill into your personal agents configuration directory (`~/.agents/skills/`):

```bash
# Clone or copy into your local skills directory
mkdir -p ~/.agents/skills/finance-coach
cp -r agents/skills/finance-coach/* ~/.agents/skills/finance-coach/
```

### 2. Install and Setup `ai-finance-coach`

```bash
# Install ai-finance-coach via uv tool
uv tool install ai-finance-coach

# Run initial onboarding / configuration wizard
coach setup
```

### 3. Connect to your AI Assistant via MCP

#### Google AntiGravity (`agy` CLI / Desktop)
```bash
agy mcp add finance-coach $(which coach) mcp serve
```

#### Claude Desktop or Cursor (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "finance-coach": {
      "command": "coach",
      "args": ["mcp serve"]
    }
  }
}
```

### 4. Verify System Health

```bash
coach doctor
```

---

## What's inside

- **[`SKILL.md`](SKILL.md)** — Detailed guidance for AI agents covering:
  - Architecture and data flow.
  - LLM backend options and `config.toml` structure.
  - Complete inventory of MCP analytical tools (`net_worth`, `cashflow`, `recurring`, `anomalies`, `forecast`, `budget_status`, etc.).
  - CLI usage patterns (`coach sync`, `coach classify run`, `coach coach ask`, `coach ui`).
  - Unit testing and upstream PR contribution workflows.

---

## MCP Server Tools Overview

The embedded MCP server provides safe, high-level analytical endpoints:

| Endpoint | Description |
| :--- | :--- |
| `coverage` | Returns active accounts and synchronization coverage periods |
| `net_worth` | Aggregates balances across liquid, savings, and investment accounts |
| `cashflow` | Computes income vs expenses and net monthly burn / savings |
| `recurring` | Identifies regular fixed charges and subscriptions |
| `subscription_audit` | Analyzes active subscriptions, price trends, and cancellation options |
| `anomalies` | Highlights unusual spending spikes compared to baseline history |
| `forecast` | Projects cash trajectory to the end of the month |
| `budget_status` | Summarizes budget targets vs actual spending by category |
| `transactions_search` | Filtered transaction search with PII redaction |

---

## Related resources

- [ai-finance-coach on GitHub](https://github.com/mmornati/ai-finance-coach) — Upstream repository by Marco Mornati.
- [Enable Banking](https://enablebanking.com) — Open Banking / PSD2 API provider used for bank synchronization.
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io) — Specification for connecting LLMs to external tools and data sources.
- [Curated AI Skills Repository](https://github.com/ai-helpers/ai-skills-curated) — Public repository of curated skills for AI agents.
