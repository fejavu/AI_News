# API 概览

统一响应：`{ "code": 0, "message": "success", "data": ... }`。  
OpenAPI：启动后端后访问 `/docs`。

## 公开

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查（含库连通） |
| GET | `/api/events` | 按日事件列表（分页） |
| GET | `/api/events/{id}` | 事件详情（含 `articles`） |
| GET | `/api/news` | 文章列表（兼容） |
| GET | `/api/news/dates` | 有数据的日期 |
| GET | `/api/news/latest` | 最新文章 |
| GET | `/api/news/{id}` | 文章详情 |

### 事件列表常用参数

- `date`：`YYYY-MM-DD`  
- `page` / `page_size`  
- 返回：`total`、`page`、`page_size`、`has_more`、`items[]`  
- 条目：`title`、`summary`、`industry`、`category`、`latest_published_at`、`report_count`

## 管理（需头 `X-Admin-Token`）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/admin/search/full` | 触发一轮全量 Search |
| POST | `/api/admin/search/hot` | 触发热点跟进（热点默认关闭，会返回 400） |

未配置 `ADMIN_TOKEN` 时管理接口不可用。Search 触发会消耗配额。
