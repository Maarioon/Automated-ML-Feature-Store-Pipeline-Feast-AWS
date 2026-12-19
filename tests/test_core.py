from features.pit import join

F = [{"entity": "u1", "ts": 100, "avg_amt": 10.0}, {"entity": "u1", "ts": 200, "avg_amt": 20.0}, {"entity": "u2", "ts": 150, "avg_amt": 5.0}]


def test_never_uses_future_values():
    out = join([{"entity": "u1", "ts": 150, "label": 0}, {"entity": "u1", "ts": 250, "label": 1}], F)
    assert [o["avg_amt"] for o in out] == [10.0, 20.0]


def test_label_before_any_feature_is_null_and_entities_are_isolated():
    out = join([{"entity": "u1", "ts": 50}, {"entity": "u2", "ts": 160}, {"entity": "u3", "ts": 999}], F)
    assert [o["avg_amt"] for o in out] == [None, 5.0, None]


def test_ttl_expires_stale_values():
    out = join([{"entity": "u1", "ts": 1000}], F, ttl=100)
    assert out[0]["avg_amt"] is None
    assert join([{"entity": "u1", "ts": 250}], F, ttl=100)[0]["avg_amt"] == 20.0
