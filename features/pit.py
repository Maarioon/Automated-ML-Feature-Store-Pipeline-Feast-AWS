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
