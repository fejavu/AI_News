# 本地运行与上云部署

## 环境变量（仅占位名）

复制 `backend/.env.example` → `backend/.env`。关键变量：

| 变量 | 用途 |
|------|------|
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DB` | 数据库 |
| `DEEPSEEK_API_KEY` / `DEEPSEEK_BASE_URL` | Search API |
| `SEARCH_COUNT` / `SEARCH_CONCURRENCY` / `SEARCH_MIN_RERANK` / `SEARCH_LOOKBACK_DAYS` | Search 行为 |
| `LEGACY_CRAWL_ENABLED` | 默认 `0` |
| `SMALL_MODEL_API_KEY` / `SMALL_MODEL_BASE_URL` / `SMALL_MODEL_NAME` | 标题摘要 |
| `ADMIN_TOKEN` | 管理接口 |
| `CORS_ORIGINS` | 浏览器跨域白名单（生产勿用 `*`） |
| `LLM_*` | 旧爬虫摘要链路（遗留，可留空） |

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

可选 Docker（仓库内 `backend/docker-compose.yml`）：

```bash
cd backend
docker compose up -d
```

会起 MySQL + Redis + API；密码仍来自 `.env`。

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
