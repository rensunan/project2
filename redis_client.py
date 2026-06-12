import redis.asyncio as redis
import config

_pool = None

async def get_redis():
    global _pool
    if _pool is None:
        _pool = redis.ConnectionPool(
            host=config.REDIS_HOST,
            port=config.REDIS_PORT,
            db=config.REDIS_DB,
            max_connections=50,
            decode_responses=True,
        )
    return redis.Redis(connection_pool=_pool)

async def close_redis():
    global _pool
    if _pool:
        await _pool.disconnect()
        _pool = None
