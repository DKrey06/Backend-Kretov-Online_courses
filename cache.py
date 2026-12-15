import os
import json
import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

CACHE_KEY_STATS = "courses_stats"
CACHE_TTL = 60  #секунд

def get_cache(key: str):
    try:
        data = redis_client.get(key)
        if data:
            return json.loads(data)
    except Exception as e:
        print(f"[cache] Ошибка чтения: {e}")
    return None

def set_cache(key: str, value, ttl: int = CACHE_TTL):
    try:
        redis_client.setex(key, ttl, json.dumps(value))
    except Exception as e:
        print(f"[cache] Ошибка записи: {e}")

def invalidate_cache():
    try:
        redis_client.delete(CACHE_KEY_STATS)
        print("[cache] Кэш статистики сброшен")
    except Exception as e:
        print(f"[cache] Ошибка сброса: {e}")