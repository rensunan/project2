# Lua脚本：原子扣减库存，防止超卖
SEC_KILL_LUA = """
local stock_key = KEYS[1]
local order_set_key = KEYS[2]
local user_id = ARGV[1]
local order_id = ARGV[2]

-- 检查库存
local stock = redis.call('GET', stock_key)
if not stock or tonumber(stock) <= 0 then
    return -1  -- 库存不足
end

-- 检查是否重复抢购（同一用户只能抢一次）
local already = redis.call('SISMEMBER', order_set_key, user_id)
if already == 1 then
    return -2  -- 重复抢购
end

-- 原子扣减库存
local new_stock = redis.call('DECR', stock_key)

-- 记录用户已抢购
redis.call('SADD', order_set_key, user_id)

return new_stock  -- 返回剩余库存 >=0 即成功
"""

# Lua脚本：限流计数器（滑动窗口简化版）
RATE_LIMIT_LUA = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window = tonumber(ARGV[2])

local current = redis.call('INCR', key)
if current == 1 then
    redis.call('EXPIRE', key, window)
end

if current > limit then
    return 0  -- 超限
end
return 1  -- 通过
"""
