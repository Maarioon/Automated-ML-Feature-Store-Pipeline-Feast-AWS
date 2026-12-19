# Hands-on walkthrough: a feature store that never leaks the future into your training data

A **feature store** keeps the numbers a model learns from (for example "average transaction amount of this user") in one place, so training and live prediction use the same definitions. The hardest correctness problem is **point-in-time correctness**: when you build a training row for an event at time T, you may only use feature values that were known at or before T. Using a later value leaks the future, makes offline results look great, and then production disappoints. This project shows that join as tested Python (`features/pit.py`) and defines the real store with **Feast** on AWS (`feature_repo/`).

Time: about 75 minutes. Python 3.11+ for the join. Feast, S3, Athena and Redis are needed only for the real store.

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/Automated-ML-Feature-Store-Pipeline-Feast-AWS.git
cd Automated-ML-Feature-Store-Pipeline-Feast-AWS
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. The point-in-time join (`features/pit.py`)

`join(labels, features, ttl=None)` takes label rows (`entity`, `ts`, ...) and feature rows (`entity`, `ts`, feature columns). For each label it finds, using binary search, the **latest feature row for the same entity at or before the label's timestamp**; if `ttl` is given and that row is older than the TTL, it is treated as stale and replaced by `None`. Real run with features for `u1` at ts 100 and 200 and `u2` at ts 50:

```text
label u1 @150  -> avg_amt 10.0, fails 0      uses the ts-100 row, NOT the ts-200 row (that is the future)
label u1 @250  -> avg_amt 20.0, fails 3      uses the ts-200 row
label u1 @99   -> avg_amt None               no feature existed yet
label u2 @500  -> avg_amt 5.0, fails 1       the ts-50 row (450 old)
label u3 @10   -> avg_amt None               unknown entity
```

Now with `ttl=100`:

```text
label u2 @500  -> avg_amt None               the ts-50 value is 450 old: too stale to trust
(the others are unchanged, since their matches are fewer than 100 old)
```

Missing values stay `None` rather than being filled with zero: let the model or an explicit imputer decide, and watch the share of `None` as a data quality signal. The famous naive alternative, joining on entity alone and taking the latest value, would have given the `@150` label the value 20.0 from the future.

## Step 3. The Feast definitions (`feature_repo/definitions.py`)

```python
user = Entity(name="user_id", join_keys=["user_id"])
user_stats_source = FileSource(path="s3://ml-features/user_stats.parquet", timestamp_field="datetime")
user_stats_fv = FeatureView(name="user_stats", entities=[user], ttl=timedelta(days=2),
    schema=[Field(name="avg_transaction_amount", dtype=Float32), Field(name="failed_login_count", dtype=Int64)],
    online=True, source=user_stats_source)
```

- The **entity** is the thing features describe (`user_id`).
- The **feature view** names the features and their types, points at the source Parquet file, uses `datetime` as the event timestamp, and sets a **2 day TTL**, the same idea as `ttl` in `join`.
- `online=True` means the latest values are also loaded into the online store for low-latency serving.

## Step 4. Store configuration (`feature_repo/feature_store.yaml`)

Project `credit_scoring`; **registry** (the catalogue of definitions) in S3; **offline store** Athena (database `features`, workgroup `feast`, staging in S3), used to build training sets with point-in-time joins at scale; **online store** Redis with TLS, endpoint from the `REDIS_ENDPOINT` environment variable. Note two honest details: the bucket `ml-features` and Redis endpoint are placeholders you must replace with ones you own (S3 bucket names are global), and the file does not create any of that infrastructure.

## Step 5. Run Feast (lab)

```powershell
pip install "feast[aws,redis]"
$env:REDIS_ENDPOINT = "<your redis host>"
cd feature_repo
feast apply                                   # registers entity and feature view
feast materialize-incremental (Get-Date).ToUniversalTime().ToString("s")   # loads latest values to Redis
```

Then fetch for training and serving:

```python
from feast import FeatureStore
store = FeatureStore(repo_path="feature_repo")
# offline: point-in-time join against an entity dataframe with event_timestamp
train = store.get_historical_features(entity_df=labels_df, features=["user_stats:avg_transaction_amount", "user_stats:failed_login_count"]).to_df()
# online: low latency
online = store.get_online_features(features=["user_stats:failed_login_count"], entity_rows=[{"user_id": 1}]).to_dict()
```

For a quick local experiment without AWS, switch the YAML to Feast's `local` provider with a SQLite online store and a local Parquet file.

## Step 6. Automate it

Run `feast materialize-incremental` on a schedule (Airflow, EventBridge plus a container) so the online store never goes stale beyond the TTL, and run a test in CI that compares `get_historical_features` with `join` on a small fixture to keep your understanding honest.

## Exercises

1. Add a test where two feature rows share the same timestamp and decide which should win.
2. Make `join` also return `feature_age = label.ts - match.ts`.
3. Add a second feature view `account_stats` and join both.
4. Add a check that fails when more than 20 % of joined rows have `None` features.
5. Replace the S3 and Redis placeholders with real resources via Terraform.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Offline AUC far better than online | Future leakage in training data | Use point-in-time joins (this project) |
| Online features all `None` | Not materialised, or TTL passed | Run materialize; check TTL vs schedule |
| `NoSuchBucket` | Placeholder bucket name | Use your own bucket |
| Redis TLS errors | `ssl=true` against a non-TLS endpoint | Match the endpoint's TLS setting |
