# 本地运行与上云部署

## 环境变量（仅占位名）

复制 `backend/.env.example` → `backend/.env`。关键变量：

| 变量 | 用途 |
|------|------|
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DB` | 数据库 |
| `DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL` | Search API |
| `SEARCH_COUNT` / `SEARCH_CONCURRENCY` / `SEARCH_MIN_RERANK` / `SEARCH_LOOKBACK_DAYS` | Search 行为 |
| `LEGACY_CRAWL_ENABLED` | 默认 `0` |
| `SMALL_MODEL_API_KEY` / `SMALL_MODEL_BASE_URL` / `SMALL_MODEL_NAME` | 标题摘要（暂用 `deepseek-chat`） |
| `SEARCH_FULL_INTERVAL_HOURS` / `SEARCH_HOT_ENABLED` | 全量间隔（默认 3h）；热点默认关 |
| `QDRANT_ENABLED` / `QDRANT_URL` / `QDRANT_API_KEY` | 事件质心向量库 |
| `FASTEMBED_CACHE_PATH` / `HF_ENDPOINT` | bge 模型缓存目录（留空用 `%TEMP%`，会被清理）；HuggingFace 镜像（直连常被 429） |
| `ADMIN_TOKEN` | 管理接口 |
| `CORS_ORIGINS` | 浏览器跨域白名单（生产勿用 `*`） |

**禁止**把真实密钥、生产 IP、私钥写进仓库或文档。

## 本地（开发机）

前置：本机 MariaDB/MySQL，库 `ai_express`。

```bash
cd backend
cp .env.example .env   # 然后编辑
python -m pip install -r requirements.txt
python -m scripts.init_db
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

验证：

```bash
curl -s http://127.0.0.1:8000/api/health
curl -s "http://127.0.0.1:8000/api/events?date=2026-11-27&page=1&page_size=5"
```

测完读接口请停止进程，避免调度自动打 Search。

首次运行前聚类需要 `bge-small-zh-v1.5`（`requirements.txt` 里的 fastembed 会带上 onnxruntime）。若本机直连 HuggingFace 被 429 限流，在 `.env` 设 `HF_ENDPOINT=https://hf-mirror.com` 先下载一次，再用 `FASTEMBED_CACHE_PATH` 指到固定目录，之后离线加载（代码检测到本地缓存会 `local_files_only=True`）。
Qdrant 可选：本机不起也能跑（聚类回退 `events.centroid`）；要验证向量库请 `pip install qdrant-client` 后起服务并执行 `python -m scripts.migrate_centroids_to_qdrant`。

可选 Docker（仓库内 `backend/docker-compose.yml`）：

```bash
cd backend
docker compose up -d
```

会起 MySQL + Redis + Qdrant + API；密码仍来自 `.env`。本机演示可不长期挂着，用完 `docker compose stop`。  
存量质心导入见 `docs/deployment/qdrant-migration.md`。

## 上云（通用步骤）

1. 选用任意云主机或容器平台（2 核 2G 起建议）。  
2. 安装 Docker 或直接用 Python 3.11+。  
3. 上传/克隆本仓库（**不要**上传本机 `.env`；在服务器新建）。  
4. 配置防火墙：仅暴露 `8000`（或反向代理 443）；数据库不要对公网开放。  
5. `cd backend && docker compose up -d`（或 systemd + uvicorn）。  
6. 用 Nginx/Caddy 反代 HTTPS，设置 `CORS_ORIGINS` 为前端域名。  
7. 管理接口仅内网或强 `ADMIN_TOKEN`。  

具体云厂商控制台操作因账号而异，本文不绑定单一公网 IP。

## 鸿蒙联调

- 模拟器常见后端地址：`http://10.0.2.2:8000`  
- 真机：电脑局域网 IP + `:8000`  
- 修改 `frontend/harmonyos/entry/src/main/ets/data/ApiClient.ets` 中的 `API_BASE_URL`  
- 本地签名与 `agconnect-services.json` 自行向 AGC 下载，**不要提交**
