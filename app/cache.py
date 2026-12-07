import json
from uuid import UUID
from redis import Redis
from redis.exceptions import RedisError
from app.core.config import settings

_client = None
if settings.redis_url:
    try:
        _client = Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
        _client.ping()
    except RedisError:
        _client = None

def get_cached_product(product_id: UUID):
    if not _client:
        return None
    try:
        value = _client.get(f"product:{product_id}")
        return json.loads(value) if value else None
    except (RedisError, ValueError):
        return None

def cache_product(product_id: UUID, payload: dict):
    if not _client:
        return
    try:
        _client.setex(f"product:{product_id}", settings.cache_ttl_seconds, json.dumps(payload, default=str))
    except RedisError:
        pass

def invalidate_product(product_id: UUID):
    if not _client:
        return
    try:
        _client.delete(f"product:{product_id}")
    except RedisError:
        pass
