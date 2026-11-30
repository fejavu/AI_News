# Qdrant 向量库（事件质心）

jab 确认：独立向量库用 Qdrant，与 MariaDB 同在 `backend/docker-compose.yml`。  
维度 **512**，对齐 `BAAI/bge-small-zh-v1.5`。聚类读写优先走 Qdrant；连不上时回退 `events.centroid`（JSON）。

## Compose

```bash
cd backend
docker compose up -d mysql redis qdrant   # 本机演示可不加 app
# 用完可停，勿强行长期挂着
docker compose stop qdrant
```

默认端口：`127.0.0.1:6333`（HTTP）、`6334`（gRPC）。

## 环境变量

见 `backend/.env.example`：`QDRANT_ENABLED`、`QDRANT_URL`、`QDRANT_API_KEY`、`QDRANT_TIMEOUT`。  
容器内 app 默认 `QDRANT_URL=http://qdrant:6333`。

## 从 MariaDB 导入存量质心

Qdrant 空库、MariaDB 已有 `events.centroid` 时：

```bash
cd backend
python -m scripts.migrate_centroids_to_qdrant
```

要求：Qdrant 已起、`.env` 可连库。不调用 Search。维数不是 512 的行会跳过。

## 说明

- Collection 名：`event_centroids`（代码自动建）。
- 新事件 / 并入事件时会 upsert；MariaDB 仍镜像写一份便于回退与再导入。
- 本机未起 Qdrant 时服务仍可跑，聚类退回内存扫描 `centroid` JSON。
