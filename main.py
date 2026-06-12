import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

import config
from redis_client import get_redis, close_redis
from lua_scripts import SEC_KILL_LUA, RATE_LIMIT_LUA
from models import init_db, save_order, get_order_count, Order, SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    r = await get_redis()
    await r.set(config.SECKILL_PRODUCT_STOCK_KEY, config.TOTAL_STOCK)
    await r.delete(config.SECKILL_ORDER_SET_KEY)
    print(f"[启动] 库存已预热: {config.TOTAL_STOCK} 件")
    yield
    await close_redis()


app = FastAPI(title="高并发秒杀系统", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()


@app.get("/api/stock")
async def get_stock():
    r = await get_redis()
    stock = await r.get(config.SECKILL_PRODUCT_STOCK_KEY)
    return {"stock": int(stock) if stock else 0, "total": config.TOTAL_STOCK}


@app.get("/api/order/count")
async def get_order_count_api():
    return {"count": get_order_count()}


@app.post("/api/reset")
async def reset():
    """重置秒杀：恢复库存，清空订单"""
    r = await get_redis()
    await r.set(config.SECKILL_PRODUCT_STOCK_KEY, config.TOTAL_STOCK)
    await r.delete(config.SECKILL_ORDER_SET_KEY)

    db = SessionLocal()
    try:
        db.query(Order).delete()
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

    return {"success": True, "stock": config.TOTAL_STOCK, "msg": "秒杀已重置"}


@app.post("/api/seckill")
async def seckill(request: Request):
    try:
        body = await request.json()
        user_id = body.get("user_id", "").strip()
    except Exception:
        raise HTTPException(status_code=400, detail="请求格式错误")
    if not user_id:
        raise HTTPException(status_code=400, detail="缺少 user_id")

    r = await get_redis()

    # 限流检查
    client_ip = request.client.host
    rate_key = f"{config.SECKILL_RATE_LIMIT_KEY}:{client_ip}"
    allowed = await r.eval(
        RATE_LIMIT_LUA, 1, rate_key,
        str(config.RATE_LIMIT_RPS), "1",
    )
    if not allowed:
        raise HTTPException(status_code=429, detail="请求太频繁，请稍后再试")

    # 秒杀 Lua 脚本
    order_id = str(uuid.uuid4())
    result = await r.eval(
        SEC_KILL_LUA, 2,
        config.SECKILL_PRODUCT_STOCK_KEY,
        config.SECKILL_ORDER_SET_KEY,
        user_id, order_id,
    )

    if result == -1:
        return JSONResponse(status_code=200, content={
            "success": False, "code": -1, "msg": "库存不足，已售罄"
        })
    elif result == -2:
        return JSONResponse(status_code=200, content={
            "success": False, "code": -2, "msg": "您已抢购过，每人限购1件"
        })
    else:
        save_order(order_id, user_id)
        return {
            "success": True, "code": 0,
            "msg": "恭喜，抢购成功！",
            "order_id": order_id,
            "remaining_stock": result,
        }


@app.get("/api/health")
async def health():
    r = await get_redis()
    await r.ping()
    return {"status": "ok", "redis": "connected"}
