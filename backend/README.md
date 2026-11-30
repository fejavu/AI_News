# AI 快报后端（`backend/`）

FastAPI：DeepSeek Search 采集 → 去重/聚类 → 事件 API。

## 运行

```bash
cp .env.example .env
python -m pip install -r requirements.txt
python -m scripts.init_db
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

- Swagger：`/docs`
- 健康：`GET /api/health`
- 事件：`GET /api/events?date=YYYY-MM-DD`

启动即注册 Search 调度：全量每 3 小时（72 查询，约 30 分钟）、热点默认关闭；**启动时不会立刻跑全量**。事件质心写入 Qdrant（`QDRANT_*`，连不上回退 `events.centroid`）；聚类需要 `bge-small-zh-v1.5`，缓存目录用 `FASTEMBED_CACHE_PATH` 固定，下载镜像可配 `HF_ENDPOINT`。调试读接口请及时停进程。

## 常用脚本

```bash
python -m scripts.init_db                  # 建表/补列
python -m scripts.migrate_centroids_to_qdrant  # 存量质心导入 Qdrant（不调用 Search）
python scripts/backfill_titles.py --dry-run    # 检查不合格标题/摘要（只调小模型）
python scripts/backfill_titles.py              # 直接批量回填标题/摘要
python -m pytest tests -q                  # 纯函数 + API 测试（需 MySQL）
```

## 目录

```
backend/
├── main.py
├── app/
│   ├── api/routes.py
│   ├── search/          # 查询、客户端、聚类、流水线、调度
│   ├── pipeline/        # dedup / classifier（Search 复用）
│   ├── services/
│   ├── config.py
│   ├── models.py
│   └── schemas.py
├── scripts/             # init_db / alert / migrate_centroids_to_qdrant / backfill_titles
├── tests/
├── pytest.ini
├── data/init.sql
├── .env.example
└── requirements.txt
```

旧站点爬虫、Playwright、来源 Excel 导入已移除。详见仓库 `docs/cleanup-notes.md`。
