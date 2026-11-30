# AI 快报（AI News）

面向 **人工智能 / 半导体 / 具身智能** 的垂直资讯平台。

后端用 **DeepSeek Search API** 定时聚合全网政策、技术突破、产品发布、投资融资；去重后用向量聚类成「事件」写入 MariaDB；小模型生成事件标题与摘要。前端优先 **华为鸿蒙元服务**，后续安卓、微信小程序与网页。

## 仓库结构

```
AI_News/
├── backend/                      # FastAPI + APScheduler + MariaDB/MySQL
├── frontend/
│   ├── harmonyos/                # 鸿蒙元服务（ArkTS）
│   ├── android/                  # 占位
│   └── wechat-miniprogram/       # 占位
├── docs/
│   ├── product/                  # 产品约定（现行）
│   ├── architecture/             # 架构
│   ├── api/                      # API 概览
│   ├── deployment/               # 本地与上云
│   ├── plans/                    # 执行计划（含 DeepSeek Harness）
│   └── cleanup-notes.md          # 开源清理记录
├── LICENSE                       # MIT © 2026 jab
├── CONTRIBUTING.md
└── README.md
```

## 技术选型（已确认）

| 层 | 选择 |
|----|------|
| 采集 | DeepSeek Search API（`POST /v1/tools/search`）；全量每 3 小时（72 查询，约 30 分钟），热点默认关闭 |
| 库 | MariaDB / MySQL 兼容（库名默认 `ai_express`） |
| 聚类 | `BAAI/bge-small-zh-v1.5`（fastembed，512 维）+ Qdrant 存事件质心 + URL/SimHash 去重 |
| 标题摘要 | OpenAI 兼容小模型（`SMALL_MODEL_*`，默认 `deepseek-chat`）；未配置则 `title_pending` |
| 标签 | 行业 `ai` / `semiconductor` / `embodied`（及 `other`）× 类型 `policy` / `tech` / `product` / `invest` |
| 前端 | 鸿蒙优先读 `/api/events`；推送与账号后置 |

旧 AGC CloudDB 与站点爬虫代码已从仓库移除；采集只走 DeepSeek Search。

## 快速开始（本地后端）

1. 准备 MariaDB/MySQL，创建库 `ai_express`，监听本机即可。
2. 复制环境变量模板并填写占位项（**勿提交真实 `.env`**）：

```bash
cd backend
cp .env.example .env
# 编辑 MYSQL_*、DEEPSEEK_API_KEY、SMALL_MODEL_*、ADMIN_TOKEN
python -m pip install -r requirements.txt
python -m scripts.init_db
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

3. 打开 `http://127.0.0.1:8000/docs`；健康检查 `GET /api/health`；事件 `GET /api/events?date=YYYY-MM-DD`。

**注意**：启动 uvicorn 会打开调度器，可能调用 Search（计费）；调度器启动时不会立刻跑全量，全量默认每 3 小时一次。仅测读接口时测完即停。管理触发：`POST /api/admin/search/{full|hot}`（需 `X-Admin-Token`；热点默认关闭，`hot` 会返回 400）。首次聚类需安装 `fastembed` 并准备 `bge-small-zh-v1.5` 缓存（见 `docs/deployment/local-and-cloud.md`）。

更完整的本地 / 云部署见 [docs/deployment/local-and-cloud.md](docs/deployment/local-and-cloud.md)。

## 文档入口

- [产品约定](docs/product/overview.md)
- [架构](docs/architecture/overview.md)
- [API 概览](docs/api/overview.md)
- [DeepSeek 后端收尾计划](docs/plans/deepseek-backend-plan.md)
- [清理说明](docs/cleanup-notes.md)

## 许可证

[MIT](LICENSE) © 2026 jab
