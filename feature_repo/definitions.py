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
