"""
高并发秒杀压测脚本
模拟大量用户同时抢购，测试系统并发能力
"""
import asyncio
import time
import httpx
import sys

# 配置
BASE_URL = "http://127.0.0.1:8000"
CONCURRENT_USERS = 200
REQUESTS_PER_USER = 3
TIMEOUT = 10


async def seckill_user(client: httpx.AsyncClient, user_id: str):
    """单个用户的秒杀行为"""
    results = []
    for i in range(REQUESTS_PER_USER):
        try:
            resp = await client.post(
                f"{BASE_URL}/api/seckill",
                json={"user_id": f"{user_id}_{i}"},
                timeout=TIMEOUT,
            )
            data = resp.json()
            results.append({
                "user_req": f"{user_id}_{i}",
                "status": resp.status_code,
                "success": data.get("success"),
                "msg": data.get("msg"),
                "code": data.get("code"),
            })
        except Exception as e:
            results.append({
                "user_req": f"{user_id}_{i}",
                "error": str(e),
            })
    return results


async def main():
    print("=" * 60)
    print("  High-Concurrency Flash Sale Stress Test")
    print("=" * 60)
    print(f"  Target: {BASE_URL}")
    print(f"  Concurrent Users: {CONCURRENT_USERS}")
    print(f"  Requests Per User: {REQUESTS_PER_USER}")
    print(f"  Total Requests: {CONCURRENT_USERS * REQUESTS_PER_USER}")
    print("-" * 60)

    async with httpx.AsyncClient() as client:
        stock_resp = await client.get(f"{BASE_URL}/api/stock")
        initial_stock = stock_resp.json()["stock"]
        print(f"  Initial Stock: {initial_stock}")

    print("\n  Starting stress test...\n")

    start_time = time.time()

    async with httpx.AsyncClient(
        limits=httpx.Limits(max_connections=500, max_keepalive_connections=200)
    ) as client:
        tasks = []
        for i in range(CONCURRENT_USERS):
            tasks.append(seckill_user(client, f"test_user_{i:04d}"))
        all_results = await asyncio.gather(*tasks)

    elapsed = time.time() - start_time

    # 统计
    total_requests = 0
    success_count = 0
    sold_out_count = 0
    duplicate_count = 0
    rate_limited_count = 0
    error_count = 0

    for user_results in all_results:
        for r in user_results:
            total_requests += 1
            if "error" in r:
                error_count += 1
            elif r.get("success"):
                success_count += 1
            elif r.get("code") == -1:
                sold_out_count += 1
            elif r.get("code") == -2:
                duplicate_count += 1
            elif r.get("status") == 429:
                rate_limited_count += 1
            else:
                error_count += 1

    async with httpx.AsyncClient() as client:
        stock_resp = await client.get(f"{BASE_URL}/api/stock")
        final_stock = stock_resp.json()["stock"]
        order_resp = await client.get(f"{BASE_URL}/api/order/count")
        total_orders = order_resp.json()["count"]

    print("=" * 60)
    print("  Stress Test Results")
    print("=" * 60)
    print(f"  Elapsed:        {elapsed:.2f}s")
    print(f"  Total Requests: {total_requests}")
    print(f"  Avg QPS:        {total_requests / elapsed:.1f}")
    print()
    print(f"  [OK] Success:   {success_count}")
    print(f"  [--] Sold Out:  {sold_out_count}")
    print(f"  [>>] Duplicate: {duplicate_count}")
    print(f"  [!!] RateLimit: {rate_limited_count}")
    print(f"  [XX] Errors:    {error_count}")
    print()
    print(f"  Init Stock:  {initial_stock}")
    print(f"  Final Stock: {final_stock}")
    print(f"  DB Orders:   {total_orders}")
    print()
    deduction = initial_stock - final_stock
    print(f"  Stock Deducted = {initial_stock} - {final_stock} = {deduction}")
    print(f"  Orders In DB   = {total_orders}")
    if deduction == total_orders:
        print("  [PASS] Inventory consistency check PASSED! No oversell!")
    else:
        print(f"  [FAIL] Inventory mismatch! Deduction={deduction}, Orders={total_orders}")
    print("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        CONCURRENT_USERS = int(sys.argv[1])
    if len(sys.argv) > 2:
        REQUESTS_PER_USER = int(sys.argv[2])
    asyncio.run(main())
