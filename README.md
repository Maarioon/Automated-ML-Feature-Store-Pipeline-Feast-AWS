# Automated Machine Learning Feature Store Pipeline (Feast + AWS)

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

Feast feature definitions with an Athena offline store and Redis online store, plus a tested point-in-time join that prevents training-data leakage.

![Architecture](docs/architecture.svg)

## Problem

A credit-scoring team needs low-latency online features and historically correct training sets, with no information from the future leaking into training rows.

## Architecture

- The offline store (S3/Athena) holds historical feature values with event timestamps; the online store (ElastiCache Redis) holds the latest values for sub-10ms serving.
- `feast materialize` copies recent features offline -> online; PySpark jobs compute aggregates such as average transaction amount.
- Training sets use a point-in-time join: each label row receives the latest feature value at or before its event time (and within a TTL), never a later one.

| Component | Role |
|---|---|
| `features/pit.py` | Point-in-time join with TTL |
| `feature_repo/definitions.py` | Feast entity, source and feature view |
| `feature_repo/feature_store.yaml` | Athena offline + Redis online configuration |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| Data leakage | Join selects only feature rows with timestamp <= label time |
| Stale features | TTL: values older than the allowed age become null instead of misleading |
| Serving latency | Online store is Redis; materialization keeps it current |

## Getting started

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/Automated-ML-Feature-Store-Pipeline-Feast-AWS.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers no-future-leak, TTL expiry, multiple entities and missing features.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `feature_repo/definitions.py` | Python module |
| `feature_repo/feature_store.yaml` | YAML configuration |
| `features/pit.py` | Point-in-time correct join: latest feature at or before the label timestamp, within a TTL. |
| `requirements-dev.txt` | Python dependencies |
| `tests/test_core.py` | Unit tests (3 test functions) |

## License

MIT
