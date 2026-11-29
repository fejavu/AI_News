# 架构概览（现行）

```
DeepSeek Search API
        │  full ~30min / hot ~5min
        ▼
┌──────────────────────────────────────────┐
│  backend/（FastAPI + APScheduler）         │
│  search 查询包 → 过滤 → 去重 → bge 聚类     │
│  → events / news_items（MariaDB）          │
│  → 小模型标题摘要                          │
│  REST：/api/events、/api/news、/api/health │
└──────────────────────────────────────────┘
        │
        ▼
frontend/harmonyos（ApiClient → 事件页）
（android / wechat-miniprogram 占位）
```

## 后端模块

| 路径 | 职责 |
|------|------|
| `backend/main.py` | 应用入口、生命周期、启动调度 |
| `app/config.py` | 环境变量唯一入口 |
| `app/search/` | 查询词、Search 客户端、嵌入、聚类、流水线、小模型 |
| `app/api/routes.py` | 公开读接口 + 管理触发 |
| `app/services/` | 事件/新闻/来源服务 |
| `app/search/scheduler.py` | APScheduler：全量 / 热点 |
| `app/pipeline/` | `dedup` / `classifier`（Search 复用） |

## 数据表（核心）

- `news_items`：单篇报道  
- `events`：聚合事件（含 `industry`、`category`、`report_count`、向量相关字段）  
- `sources` / `crawl_logs`：遗留来源与轮次日志  

## 边界

- **唯一新闻真相**：自建库 + REST。  
- 鸿蒙侧已删除 `AGCClient.ets` 与 `@hw-agconnect/cloud` 依赖。  
- 密钥只存在本机/云主机 `.env`，仓库仅有 `.env.example`。

更细的后端收尾任务见 `docs/plans/deepseek-backend-plan.md`。
