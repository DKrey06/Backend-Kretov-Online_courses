import os
import redis
import time

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
STREAM_NAME = "enrollments"

def listen():
    r = redis.from_url(REDIS_URL, decode_responses=True)
    print(f"[notifier] Подписан на stream {STREAM_NAME}", flush=True)
    last_id = "0-0"

    while True:
        try:
            messages = r.xread({STREAM_NAME: last_id}, block=1000, count=10)
            if messages:
                for stream, entries in messages:
                    for msg_id, data in entries:
                        print(f"[notifier] Получено событие: {data}", flush=True)
                        last_id = msg_id
        except Exception as e:
            print(f"[notifier] Ошибка чтения: {e}", flush=True)
            time.sleep(1)

if __name__ == "__main__":
    time.sleep(3)
    listen()