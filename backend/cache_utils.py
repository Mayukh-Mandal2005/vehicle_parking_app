import json
import redis

redis_client = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True) # decode_responses=True for string responses

def cache_get_json(key: str):
    '''Get python object from JSON stored in Redis, or None if not found'''
    raw = redis_client.get(key)
    if raw is None:
        return None
    return json.loads(raw)

def cache_set_json(key: str, value, expire_seconds: int = 120):
    '''Store python object as JSON in Redis with expiration time'''
    redis_client.setex(key, expire_seconds, json.dumps(value))
    
def cache_delete(key: str):
    '''Delete a cache key if it exists'''
    redis_client.delete(key)