import os

# Redis
REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# Flash sale
SECKILL_PRODUCT_STOCK_KEY = "seckill:product:stock"
SECKILL_ORDER_SET_KEY = "seckill:orders"
SECKILL_RATE_LIMIT_KEY = "seckill:ratelimit"

# Stock
TOTAL_STOCK = 100

# Rate limit: max requests per second per IP (调大以适应虚拟用户)
RATE_LIMIT_RPS = 500

# Database
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "seckill.db")
