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

启动即注册 Search 调度（全量 ~30min / 热点 ~5min）。调试读接口请及时停进程。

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
├── scripts/             # init_db / alert
├── tests/
├── data/init.sql
├── .env.example
└── requirements.txt
```

旧站点爬虫、Playwright、来源 Excel 导入已移除。详见仓库 `docs/cleanup-notes.md`。
