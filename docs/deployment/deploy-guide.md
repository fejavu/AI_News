# 部署指南（简版）

完整说明见 [local-and-cloud.md](./local-and-cloud.md)。

## 推荐路径

1. **开发**：本机 MariaDB + `uvicorn`  
2. **预发/生产**：`backend/docker-compose.yml`（MySQL + API）+ 反向代理 HTTPS  

## 检查清单

- [ ] 服务器上单独创建 `.env`，未从开发机原样拷贝进 Git  
- [ ] `MYSQL_PASSWORD`、`ADMIN_TOKEN`、`DEEPSEEK_API_KEY` 已轮换为强随机值  
- [ ] 数据库端口未对公网开放  
- [ ] `CORS_ORIGINS` 已改为真实前端来源  
- [ ] 已知调度会周期性调用 Search（成本）  
- [ ] 鸿蒙包内无提交 `signing-config.json5` / `agconnect-services.json`

## 废弃说明

旧文档中的固定公网 IP、`ai-express-backend.zip` 上传路径已作废。请以本仓库 `backend/` 目录为准。
