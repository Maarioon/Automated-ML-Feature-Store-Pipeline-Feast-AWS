# Automated Machine Learning Feature Store Pipeline (Feast + AWS)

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

```bash
pip install -r requirements-dev.txt && python -m pytest
```

## How to prove it works

- `pytest` covers no-future-leak, TTL expiry, multiple entities and missing features.

## Layout

```
src dirs   features
other       feature_repo
tests/      unit tests
```

## License

MIT
