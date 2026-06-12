# 🔥 高并发秒杀系统

基于 **FastAPI + Redis + SQLAlchemy** 构建的高并发秒杀实战系统，支持原子库存扣减、用户限购、IP 限流，附带压测脚本，杜绝超卖。

## 🚀 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI (异步) |
| 缓存 & 原子操作 | Redis + Lua 脚本 |
| 数据库 | SQLAlchemy ORM (SQLite / PostgreSQL) |
| 前端 | 原生 HTML/CSS/JS (暗色渐变 UI) |
| 压测 | httpx + asyncio 并发测试脚本 |

## ✨ 核心特性

- **原子库存扣减** — Lua 脚本在 Redis 内原子执行，杜绝超卖
- **用户限购** — 同一用户只能抢购一次（Redis Set 判重）
- **IP 限流** — 滑动窗口计数器，每个 IP 可配置最大 QPS
- **库存预热** — 启动时自动将库存加载到 Redis
- **秒杀重置** — 一键恢复库存、清空订单
- **数据库可切换** — 一行环境变量从 SQLite 切换到 PostgreSQL
- **连接池复用** — Redis 连接池 + SQLAlchemy 连接池，支撑高并发
- **异步全链路** — FastAPI 全异步 + `redis.asyncio` + `httpx` 压测

## 📁 项目结构

```
高并发秒杀网页/
├── main.py              # FastAPI 主应用 & 秒杀接口
├── config.py            # 配置（Redis、库存、限流阈值）
├── models.py            # SQLAlchemy ORM 模型 & 数据库操作
├── redis_client.py      # Redis 异步连接池管理
├── lua_scripts.py       # Redis Lua 脚本（扣库存 & 限流）
├── test_concurrency.py  # 高并发压测脚本
├── static/
│   └── index.html       # 前端秒杀页面
└── redis/               # Windows Redis 可执行文件
```

## 🔧 快速开始

### 环境要求

- Python 3.9+
- Redis 服务运行中（Windows 可直接使用 `redis/redis-server.exe`）

### 安装依赖

```bash
# 启动 Redis
.\redis\redis-server.exe

# 安装 Python 依赖
pip install fastapi uvicorn redis sqlalchemy httpx
```

### 启动服务

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

启动后访问: **http://127.0.0.1:8000**

## 📡 API 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/` | 秒杀页面 |
| `GET` | `/api/stock` | 查询当前库存 |
| `GET` | `/api/order/count` | 查询已下单数量 |
| `POST` | `/api/seckill` | 执行秒杀 (`{"user_id": "xxx"}`) |
| `POST` | `/api/reset` | 重置秒杀（恢复库存 & 清空订单） |
| `GET` | `/api/health` | 健康检查 |

### 秒杀接口响应码

| code | 含义 |
|---|---|
| `0` | 抢购成功 |
| `-1` | 库存不足，已售罄 |
| `-2` | 该用户已抢购过 |
| `429` | 触发限流（请求太频繁） |

## 🧪 压测

```bash
# 默认: 200 并发用户，每人 3 次请求
python test_concurrency.py

# 自定义并发数
python test_concurrency.py 500

# 自定义并发数 & 每人请求数
python test_concurrency.py 500 5
```

压测完成后自动校验 **库存扣减数 == 数据库订单数**，确保无超卖。

## ⚙️ 配置说明

所有配置集中在 `config.py`，可通过环境变量覆盖：

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `REDIS_HOST` | `127.0.0.1` | Redis 地址 |
| `REDIS_PORT` | `6379` | Redis 端口 |
| `TOTAL_STOCK` | `100` | 秒杀总库存 |
| `RATE_LIMIT_RPS` | `500` | 每 IP 每秒最大请求数 |
| `DATABASE_URL` | PostgreSQL | 数据库连接串（模型层） |

## 🗄️ 数据库切换

默认使用 PostgreSQL，切换到 SQLite 只需设置环境变量：

```bash
# 切换 SQLite
set DATABASE_URL=sqlite:///seckill.db
uvicorn main:app --host 0.0.0.0 --port 8000
```

## 🎯 架构设计

```
请求 → FastAPI → 限流检查(Lua) → 秒杀逻辑(Lua) → 异步落库
                     ↓                    ↓
                  Redis                Redis
               (计数器/滑动窗口)    (库存/去重Set)
```

- **Redis Lua** 保证库存扣减 + 去重查询的原子性
- **异步落库** 不与 Redis 操作耦合，秒杀成功后异步写入 DB
- **连接池** Redis 50 连接 + SQLAlchemy 20~60 连接池

## 🖥️ 前端预览

暗色渐变 UI，支持：
- 实时库存显示（WebSocket 轮询）
- 输入用户 ID 参与秒杀
- 抢购结果即时反馈

## 📄 License

MIT
