---
name: finance-coach
description: >-
  Manage, configure, and develop for the ai-finance-coach open-source personal finance application and its MCP server. Covers configuring LLM backends (Google AntiGravity, Claude, Ollama), connecting the MCP server to AI assistants, batch transaction categorization, querying financial analytics via privacy-preserving tools, diagnosing local setup, and developing upstream improvements.
---

# Finance Coach Skill

This skill guides AI assistants on operating, configuring, and extending [ai-finance-coach](https://github.com/mmornati/ai-finance-coach), an open-source, privacy-first personal finance platform.

---

## 1. Architecture & Core Concepts

`ai-finance-coach` is structured around strict data privacy and local execution:

- **PSD2 / Open Banking Ingestion**: Connects to banks via the Enable Banking API using secure local certificates and private keys.
- **Encrypted Local Storage**: Uses SQLCipher (or SQLite) where encryption keys reside securely in the host OS Keychain / Secret Service.
- **Privacy & Egress Engine**: Egress filtering and automatic anonymization/redaction of PII (names, raw IBANs) before passing data to language models.
- **Hybrid Categorization**:
  1. Deterministic heuristic rules.
  2. Local vector / 3-gram k-NN similarity matcher.
  3. LLM backend fallback with strict JSON Schema output validation.
- **Model-Independent Agent Runner**: Multi-turn financial tool execution via `ToolSession`. The model never inspects raw database rows directly; instead, it calls structured, read-only analytical tools.
- **Standard MCP Server**: Exposes financial tools (`coach mcp serve`) conforming to the Model Context Protocol (MCP) for native use in agentic environments.
- **Local Web UI**: FastAPI backend serving an embedded modern React/Vite dashboard (`coach ui`).

---

## 2. LLM Backends

`ai-finance-coach` supports multiple modular backends configured in `config.toml`:

| Backend | Identifier | Typical Classification Model | Typical Coach Model | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Google AntiGravity** | `antigravity` | `gemini-3.8-flash-medium` | `gemini-3.8-flash-high` | Headless execution via `agy` CLI |
| **Claude Code** | `claude-code` | `claude-3-7-sonnet` | `claude-3-7-sonnet` | Headless execution via `claude` CLI |
| **Anthropic API** | `anthropic-api` | `claude-3-5-haiku-latest` | `claude-3-7-sonnet-latest` | Direct API key access |
| **Ollama** | `ollama` | `llama3.2` | `llama3.3` | 100% local, offline inference |
| **OpenAI-Compatible** | `openai-compatible` | Custom | Custom | Any compatible gateway |

### AntiGravity Configuration Example (`config.toml`)

```toml
[llm]
backend = "antigravity"
llm_antigravity_cli_path = "agy" # or custom binary path
llm_antigravity_model = "gemini-3.8-flash-medium"

[coach]
backend = "antigravity"
coach_antigravity_model = "gemini-3.8-flash-high"
```

---

## 3. Native MCP Server Integration

`ai-finance-coach` provides an embedded MCP server exposing high-level, read-only analytical tools.

### Registering the MCP Server

```bash
# In AntiGravity CLI / Desktop
agy mcp add finance-coach $(which coach) mcp serve

# In Claude Desktop / Claude Code / Cursor (JSON configuration)
{
  "mcpServers": {
    "finance-coach": {
      "command": "coach",
      "args": ["mcp serve"]
    }
  }
}
```

### Available MCP Analytical Tools

| Tool | Purpose | Typical Use Case |
| :--- | :--- | :--- |
| `coverage` | Reports tracked accounts and date ranges | Verifying synched bank range before analysis |
| `net_worth` | Aggregates liquid, savings, and investment balances | Overall wealth and liquidity checks |
| `cashflow` | Computes monthly income, expenses, and net savings | Budget balance over specified periods |
| `recurring` | Detects recurring fixed charges and subscriptions | Identifying utility bills, streaming services |
| `subscription_audit` | Evaluates active subscriptions & cancellations | Unused service audits and cost cutting |
| `anomalies` | Detects transaction spikes or unusual spending | Finding sudden outliers compared to historical baselines |
| `forecast` | Projects cashflow and end-of-month trajectory | Preventing mid-month overdrafts |
| `budget_status` | Compares spending against category targets | Tracking discretionary spending limits |
| `transactions_search` | Filters transactions by criteria without leaking PII | Investigating a specific vendor or date range |

---

## 4. Key CLI Workflows

### 1. Ingestion & Synchronization
Synchronizes latest transactions from connected bank accounts:
```bash
coach sync
```

### 2. Transaction Classification
Runs classification on uncategorized transactions using the configured backend:
```bash
# Dry-run or limited batch
coach classify run --limit 10

# Full classification run
coach classify run
```

### 3. Conversational Coach Agent
Interactively asks a financial question via the CLI runner:
```bash
coach coach ask "What is my current liquid balance across all accounts?"
coach coach ask "Did my utility expenses increase over the last quarter?"
```

### 4. Diagnostics & Health Check
Verifies system health, database accessibility, frontend assets, and CLI backends:
```bash
coach doctor
```

### 5. Web Interface
Launches the local FastAPI and web dashboard:
```bash
coach ui

# Generate a direct login link:
coach ui --login-link
```

---

## 5. Development & Contribution Guide

When extending `ai-finance-coach` or developing new features:

### Setting Up Development Environment

```bash
git clone https://github.com/<your-fork>/ai-finance-coach.git
cd ai-finance-coach

# Install dependencies and sync virtualenv
uv sync

# Install local binary in editable mode
uv tool install --editable . --force
```

### Running Tests

```bash
# Run the complete test suite in parallel
uv run pytest -n auto

# Test a specific backend or component
uv run pytest tests/test_llm_backends.py
uv run pytest tests/test_agent_runner.py
```

### Building the Web Frontend

```bash
cd web
pnpm install
pnpm build
# Generates production static assets into src/coach/api/static/
```

### Contributing PRs Upstream

1. Keep contributions modular and privacy-focused.
2. Ensure no raw personal data or unredacted account details are exposed to models.
3. Validate all changes with `coach doctor` and `pytest -n auto`.
4. Submit PRs against `mmornati/ai-finance-coach` on branch `main`.
