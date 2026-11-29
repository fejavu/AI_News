# 开源清理说明（2026-11-29）

目标：把 `AI_News` 清成可开源 GitHub、可上云部署的干净树。对齐已确认决策与 DeepSeek 计划，**未**重跑 Search、**未**做 Harness 大改、**未**长时间挂服务、**未** `git init` / push。

## 删除（第一轮：开源卫生）

| 项 | 原因 |
|----|------|
| 整个 `archive/`（CloudDB 云函数、trae 包、旧 zip） | 非现行实现；部分含密钥风险 |
| `backend/__pycache__`、各包 `__pycache__`、`.pytest_cache`、`logs/`、`.acl-diagnose/` | 缓存与诊断残留 |
| `backend/AI快报-后端技术设计文档-v1.0.docx`、`scripts/gen_tech_design.py`、`scripts/_recluster.py` | 过时二进制 / 一次性脚本 |
| `docs/product/ai-kuaibao-prd-v1.0.html` | 旧 PRD，勿当规格 |
| `docs/architecture/backend-architecture.md`、`launch-readiness-review-2026-09.md` | 旧爬虫/AGC 叙事 |
| 鸿蒙 `build/`、`oh_modules/`、`.hvigor/`、`.idea/`、`.trae/`、`.workbuddy/`、旧 HTML 清单 | 构建与本地 IDE |
| `local.properties`、`signing-config.json5`、`agconnect-services.json` | 本地/AGC 密钥 |

本机 **`backend/.env` 保留未删**（仍被 `.gitignore` 忽略）。MariaDB 数据目录本就不在仓库内。

## 删除（第二轮：jab 确认删 AGCClient + 旧爬虫，2026-11-29 17:38）

| 路径 | 说明 |
|------|------|
| `frontend/harmonyos/entry/src/main/ets/data/AGCClient.ets` | CloudDB 客户端，已删（非 deprecated） |
| `frontend/harmonyos` 对 `@hw-agconnect/cloud` 的依赖 | `oh-package.json5` / lock 已清空依赖 |
| `backend/app/crawler/` 整包 | `base/government/company/investor/research/scheduler` |
| `backend/app/pipeline/extractor.py` | 旧正文提取 |
| `backend/app/pipeline/summarizer.py` | 旧 LLM 摘要 |
| `backend/app/pipeline/summary_worker.py` | 旧摘要后台 worker |
| `backend/app/services/source_service.py` | 旧 86 源服务 |
| `backend/scripts/import_sources.py` | Excel 导入旧来源 |
| `backend/data/sources/` | 旧来源 Excel/JSON（快照仍在 `docs/product/`） |
| API `GET /api/sources`、`POST /api/admin/crawl/*`、`GET /api/admin/stats` | 仅服务旧爬虫 |
| 配置 `LEGACY_CRAWL_*`、`PLAYWRIGHT_*`、`CRAWL_*`、`LLM_*`、`SOURCES_*` | 已从 `config.py` / `.env.example` / compose 去掉 |

**保留（Search 仍用）：** `app/pipeline/dedup.py`、`classifier.py`；`app/search/*`；`CrawlLog` / `Source` ORM 表定义（兼容已有库，Search 写 `crawl_logs`）。

**替换：** 调度迁至 `backend/app/search/scheduler.py`（仅 full/hot Search）。

## 新增 / 重写

| 项 | 说明 |
|----|------|
| 根 `README.md` | 开源入口 |
| `.gitignore` / `LICENSE` / `CONTRIBUTING.md` | LICENSE 已定为 MIT（© 2026 jab） |
| `docs/product|architecture|api|deployment/*` | 现行约定 |
| `backend/.env.example`、`requirements.txt` | Search + Small Model + fastembed |
| `docker-compose.yml`、`deploy.sh`、`Dockerfile` | 无旧爬虫/无硬编码 IP |

## 结构现状

```
AI_News/
  backend/          # Search-only
  frontend/{harmonyos,android,wechat-miniprogram}/
  docs/
  README.md, LICENSE, CONTRIBUTING.md, .gitignore
```

## 仍待 jab 拍板

1. ~~LICENSE~~ → **MIT（© 2026 jab）**  
2. ~~决策/标题进公开 docs~~ → **不要拷入仓库 docs/**（仍仅在 Project store）  
3. ~~AGCClient / 旧爬虫~~ → **已删除**  
4. 本地已 `git init` + 初始 commit；**推 GitHub / 建 remote 由 jab 自行完成**

## 开源前自检

- [ ] 无 `.env`、签名、`agconnect-services.json` 入仓  
- [ ] jab 选定 LICENSE  
- [ ] 可选：轮换曾暴露密钥  
