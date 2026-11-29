# DeepSeek Harness 执行计划：后端收尾

面向：DeepSeek Harness / 可执行代理  
仓库根：`d:\Jiaxing\AI_News`（重组后）  
编写日期：2026-11-29（北京时间）  
审阅人：jab（审阅通过后再交给 Harness）

---

## 1. 目标

把 **唯一后端** `backend/` 收成可稳定运行的服务：

1. 事件标题 / 摘要质量可用（无思考链泄漏、无半截摘要）
2. 调度器可按设计跑全量（约 72 查询 / 30 分钟）与热点（约 5 分钟），且写得进 `crawl_logs`
3. 读 API 健康：`/api/health`、`/api/events`、`/api/events/{id}`
4. 不破坏 `.env`、不破坏 MariaDB `ai_express` 里已有数据

**本计划不包含**鸿蒙 / 安卓 / 小程序功能开发（文件夹占位已存在即可）。

---

## 2. 当前状态（以 2026-11-27 核对为准）

| 项 | 状态 |
|----|------|
| 数据库 | MariaDB 11.4.8 便携版，`127.0.0.1:3306`，库 `ai_express` |
| 报道 | `news_items` = **272** |
| 事件 | `events` = **207**（bge 聚类后；曾短暂为 254） |
| 多来源事件 | 约 35 个 `report_count > 1` |
| 向量 | `BAAI/bge-small-zh-v1.5` via `fastembed`（512 维） |
| 标题摘要 | 小模型已跑过 207 条；**质量有问题**（思考过程写进标题、摘要句中截断） |
| 全量 72 查询 | **未完整跑完**（中途停过）；`crawl_logs` 当时为 0 |
| 读 API | 已验证可用；验证后 uvicorn 已关，避免调度打 Search |
| 旧爬虫 | `legacy_crawl_enabled` 默认关；CloudDB 云函数已进 `archive/` |

密钥：`backend/.env` 内 `DEEPSEEK_API_KEY`、`SMALL_MODEL_*`、`DB_*`。**禁止打印密钥。**

---

## 3. 重组后目录（只认这些）

```
AI_News/
├── backend/                      # ← 你的工作区
│   ├── main.py
│   ├── app/
│   │   ├── api/routes.py         # /api/events, /api/health, admin search
│   │   ├── search/               # queries, client, embedder, cluster, pipeline, small_model
│   │   ├── services/event_service.py
│   │   ├── models.py / schemas.py / config.py / database.py
│   │   └── crawler/              # 含 scheduler；旧站点爬虫默认不跑
│   ├── scripts/
│   ├── tests/
│   └── .env                      # 勿提交、勿打印
├── frontend/
│   ├── harmonyos/                # 已有 ArkTS；本计划不改功能
│   ├── android/                  # 占位
│   └── wechat-miniprogram/       # 占位
├── docs/plans/deepseek-backend-plan.md
└── archive/                      # 隔离区，勿当现行实现
```

旧名对照：`ai-express-backend` → `backend`；`ai-express` → `frontend/harmonyos`；`cloudfunctions` → `archive/legacy-clouddb/`。

---

## 4. 有序任务（按顺序做）

### T0 — 环境自检（不调 Search）

1. 确认 MariaDB 在 `127.0.0.1:3306` 可连；必要时用便携目录  
   `C:\Users\JABBL\AppData\Local\mariadb-11.4.8\mariadb-11.4.8-winx64\bin\mysqld.exe` + 同目录 `my.ini`
2. `cd backend`，确认 `.env` 存在且含 DB / DeepSeek / Small Model 配置
3. `python -c "from app.config import settings; print(bool(settings.deepseek_api_key))"` —— 只打印 bool
4. 可选：起 uvicorn 只测 `GET /api/health` 与带日期的 `GET /api/events`，测完立刻停进程

**验收**：库连通；配置可读；读 API 200 / `code=0`。

---

### T1 — 标题 / 摘要质量修复（优先，可先不调 Search）

问题：推理模型把思考链写进 `title`，或 `summary` 半截。

1. 修 `app/search/small_model.py`：
   - 严格只取最终「标题：」「摘要：」两行；剥离 `<think>` / 推理段
   - 拒绝过短摘要、标题含「我们需要」「只输出」等 meta 话术
   - 失败时保留原权威标题并标 `title_pending`（或项目现有等价字段），不要写坏数据
2. 写/补纯函数测试（`tests/`），覆盖：正常两行、带思考链、空 content 仅 reasoning、截断摘要
3. **回填**：对已有 207 事件中质量差的重新生成标题摘要  
   - 先统计坏样本比例（规则检测即可）  
   - 批量调用小模型；**不要**为此重跑 Search  
   - 抽样 10～20 条人工可读检查

**验收**：抽检无思考链泄漏；摘要完整 2～3 句；坏样本比例明显下降。

---

### T2 — 调度与 crawl_logs

1. 读 `app/crawler/scheduler.py`：确认全量约 30 分钟、热点约 5 分钟；启动时是否立即触发（建议可配置「启动不立刻全量」，避免误烧配额）
2. 保证一轮开始 / 结束都写入 `crawl_logs`（成功、失败、中断都有记录）
3. `POST /api/admin/search/{mode}`（若存在）保留人工触发；文档写清 `full` / `hot` 差别
4. 并发、重试、最低 `rerank` / `authority` 阈值与 `app/config.py` 一致；改配置要有注释

**验收**：受控跑一轮（见 T3）后 `crawl_logs` 有完整起止记录。

---

### T3 — 补完一次受控全量（仅 jab 明确同意后）

上次 72 查询未跑完。在 jab 确认配额与时间窗口后：

1. 只跑 **一轮** `full`（不要并行多个脚本）
2. 监控：查询完成数、新增 `news_items`、新/并事件数、错误
3. 跑完核对：`crawl_logs` 一条完整；事件仍挂报道；读 API 仍正常
4. 若配额紧张：可先「仅补未完成 query_key」而不是盲目从头 72

**验收**：日志显示查询包基本完成或明确记录缺口；数据可解释；无密钥泄漏。

---

### T4 — API 健康与回归

1. `GET /api/health` → 200，`code=0`
2. `GET /api/events?date=<有数据的日期>&page=1&page_size=5` → `total/page/page_size/has_more` 齐全
3. `GET /api/events/{id}` 选一个 `report_count>1` → `articles` 长度与 `report_count` 一致
4. 跑 `pytest`（至少 `tests/test_search_rules.py`、`tests/test_api.py`）

**验收**：上述全绿；无 Search 误触发（测试应 mock 或不起 scheduler）。

---

### T5 — 文档同步（轻量）

1. 更新 `backend/README.md`：路径已是 `backend/`，启动注意调度会打 Search
2. 若改了配置项，同步 `.env.example`（不要写真实密钥）

---

## 5. 验收清单（总）

- [ ] 目录按第三节；`archive/` 未被重新当作数据源
- [ ] `.env` 与 MariaDB 数据完好
- [ ] 标题摘要抽检合格
- [ ] `crawl_logs` 对受控轮次有起止
- [ ] 读 API 三项通过
- [ ] 无密钥打印到日志 / 文档 / 对话
- [ ] 未改鸿蒙 / 安卓 / 小程序业务代码（除非修明显路径字符串且 jab 要求）

---

## 6. 明确不要做

1. **不要**实现鸿蒙 / 安卓 / 微信小程序新功能  
2. **不要**恢复 `archive/legacy-clouddb` 或旧 HTML 爬虫为生产采集  
3. **不要**在未获 jab 同意时连续多轮全量 Search（计费敏感）  
4. **不要**删除或重置 `ai_express` 库；不要改 MariaDB 数据目录  
5. **不要**把真实 API Key 写进 markdown、测试夹具或 commit  
6. **不要**为了「干净」大规模无关重构；改动围绕 T1–T4  
7. **不要**在长时间挂着 uvicorn 后离开（调度会自动打 Search）——调试读 API 后关掉

---

## 7. 建议命令备忘

```powershell
# 仅读接口验证（测完 Ctrl+C）
cd d:\Jiaxing\AI_News\backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000

# 单测
python -m pytest tests -q

# 受控全量：优先用项目已有 admin 接口或 scripts；确认 jab 同意后再跑
# 例如：POST /api/admin/search/full   （以代码实际路径为准）
```

MariaDB 便携启动（若 3306 未监听）：

```powershell
cd C:\Users\JABBL\AppData\Local\mariadb-11.4.8\mariadb-11.4.8-winx64
.\bin\mysqld.exe --defaults-file=.\my.ini
```

---

## 8. 回传格式（做完后给 jab）

1. 改了哪些文件（路径列表）  
2. 标题坏样本：修复前 / 后数量或比例  
3. 若跑了 Search：查询数、新增 news/events、`crawl_logs` 摘要  
4. API 抽检结果（日期、`total`、一个多来源 id）  
5. 未做项与风险
