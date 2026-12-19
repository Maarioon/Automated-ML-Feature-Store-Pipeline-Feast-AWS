# Automated Machine Learning Feature Store Pipeline (Feast + AWS): step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Verify it works](#verify-it-works)
8. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
9. [Make it your own](#make-it-your-own)
10. [Troubleshooting](#troubleshooting)
11. [Clean up](#clean-up)
12. [Further reading](#further-reading)

## What you are building

Feast feature definitions with an Athena offline store and Redis online store, plus a tested point-in-time join that prevents training-data leakage.

**The problem it solves.** A credit-scoring team needs low-latency online features and historically correct training sets, with no information from the future leaking into training rows.

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Beginner-friendly |
| Time to reproduce | 1 to 2 hours |
| What you need | Git, Python 3.11+ |
| Cloud cost | Nothing. Everything runs locally. |

**How much has been verified.** The unit tests pass (3 tests on the last run). Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

## Get the code

```bash
git clone https://github.com/Maarioon/Automated-ML-Feature-Store-Pipeline-Feast-AWS.git
cd Automated-ML-Feature-Store-Pipeline-Feast-AWS
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `feature_repo/definitions.py` | Python module |
| `feature_repo/feature_store.yaml` | YAML configuration |
| `features/__init__.py` | Package marker |
| `features/pit.py` | Point-in-time correct join: latest feature at or before the label timestamp, within a TTL. |
| `requirements-dev.txt` | Python dependencies |
| `tests/__init__.py` | Package marker |
| `tests/test_core.py` | Unit tests (3 test functions) |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install -r requirements-dev.txt
```
`requirements-dev.txt` lists exactly what is needed:

```text
pytest>=8
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
What you should see: every test line ending in `PASSED`, and a final summary like:

```text
3 passed, 1 warning in 0.04s
```
## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. The offline store (S3/Athena) holds historical feature values with event timestamps;...

**What and why.** The offline store (S3/Athena) holds historical feature values with event timestamps; the online store (ElastiCache Redis) holds the latest values for sub-10ms serving.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 2. feast materialize copies recent features offline -> online; PySpark jobs compute...

**What and why.** `feast materialize` copies recent features offline -> online; PySpark jobs compute aggregates such as average transaction amount.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 3. Training sets use a point-in-time join: each label row receives the latest feature...

**What and why.** Training sets use a point-in-time join: each label row receives the latest feature value at or before its event time (and within a TTL), never a later one.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 4. Supporting files that wire the pieces together

**What and why.** Supporting files that wire the pieces together

**Files for this step:** `feature_repo/definitions.py`, `features/pit.py`

<details>
<summary><code>feature_repo/definitions.py</code> (17 lines) &mdash; click to read the full file</summary>

```python
from datetime import timedelta

from feast import Entity, FeatureView, Field, FileSource
from feast.types import Float32, Int64

user = Entity(name="user_id", join_keys=["user_id"])

user_stats_source = FileSource(path="s3://ml-features/user_stats.parquet", timestamp_field="datetime")

user_stats_fv = FeatureView(
    name="user_stats",
    entities=[user],
    ttl=timedelta(days=2),
    schema=[Field(name="avg_transaction_amount", dtype=Float32), Field(name="failed_login_count", dtype=Int64)],
    online=True,
    source=user_stats_source,
)
```

</details>

`features/pit.py` explained: Point-in-time correct join: latest feature at or before the label timestamp, within a TTL.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `join` | def | `(labels: list[dict], features: list[dict], ttl: int | None=None) -> list[dict]` | labels: {entity, ts, ...}; features: {entity, ts, <feature columns>}. |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `join` (line 7): labels: {entity, ts, ...}; features: {entity, ts, <feature columns>}.
  - **Takes** `labels` (`list[dict]`), `features` (`list[dict]`), `ttl` (`int | None`)
  - **Decides on** `match is not None and ttl is not None and (lab['ts'] - match['ts'] > ttl)`
  - **Calls** `bisect_right`
  - **Returns** `out`

<details>
<summary><code>features/pit.py</code> (21 lines) &mdash; click to read the full file</summary>

```python
"""Point-in-time correct join: latest feature at or before the label timestamp, within a TTL."""
from __future__ import annotations

import bisect


def join(labels: list[dict], features: list[dict], ttl: int | None = None) -> list[dict]:
    """labels: {entity, ts, ...}; features: {entity, ts, <feature columns>}."""
    by_entity: dict[str, list[dict]] = {}
    for f in sorted(features, key=lambda f: f["ts"]):
        by_entity.setdefault(f["entity"], []).append(f)
    cols = sorted({c for f in features for c in f if c not in ("entity", "ts")})
    out = []
    for lab in labels:
        rows = by_entity.get(lab["entity"], [])
        i = bisect.bisect_right([r["ts"] for r in rows], lab["ts"]) - 1
        match = rows[i] if i >= 0 else None
        if match is not None and ttl is not None and lab["ts"] - match["ts"] > ttl:
            match = None
        out.append({**lab, **{c: (match[c] if match else None) for c in cols}})
    return out
```

</details>

**Checkpoint 4.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

### Environment variables this project reads

Set these in the same terminal before running the commands that need them. Never commit real values.

| Variable | Used in |
|---|---|
| `REDIS_ENDPOINT` | `feature_repo/feature_store.yaml` |

Windows PowerShell:

```powershell
$env:REDIS_ENDPOINT = "your-value-here"
```
macOS / Linux:

```bash
export REDIS_ENDPOINT="your-value-here"
```
## Verify it works

The tests are the executable specification of the behaviour. Run them all, then one file or one test while you work:

```bash
python -m pytest -v
python -m pytest tests/ -k <word-in-test-name> -v
```
| Test file | Test | What it proves |
|---|---|---|
| `tests/test_core.py` | `test_never_uses_future_values` | Never uses future values. |
| `tests/test_core.py` | `test_label_before_any_feature_is_null_and_entities_are_isolated` | Label before any feature is null and entities are isolated. |
| `tests/test_core.py` | `test_ttl_expires_stale_values` | Ttl expires stale values. |

To see that a test genuinely protects behaviour, break the code on purpose (for example change a threshold constant), run the tests, watch the matching test fail with a clear message, then undo the change.

**Further checks suggested by the project:**

- `pytest` covers no-future-leak, TTL expiry, multiple entities and missing features.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:


Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (18 lines) &mdash; click to read the full file</summary>

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements-dev.txt
      - run: python -m pytest -q
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Swap the inputs.** Replace sample data and config values with your own sources, keeping the data shapes the tests expect.
4. **Change one behaviour at a time.** Write or edit a test first, watch it fail, change the code until it passes.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

### Design decisions you should understand before changing anything

| Challenge | Approach |
|---|---|
| Data leakage | Join selects only feature rows with timestamp <= label time |
| Stale features | TTL: values older than the allowed age become null instead of misleading |
| Serving latency | Online store is Redis; materialization keeps it current |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |
| Spark job fails at startup | Missing connector JAR or Java | Install JDK 17 and pass the matching `--packages` for your Spark version |

## Clean up

Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [Spark Structured Streaming guide](https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html)
- [Feast documentation](https://docs.feast.dev/)
- [pytest documentation](https://docs.pytest.org/)
- [AWS documentation](https://docs.aws.amazon.com/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

