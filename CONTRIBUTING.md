# 贡献说明

## 现行规格

以仓库内已确认决策为准，不要沿用旧 AGC CloudDB / 站点爬虫 PRD：

- 产品与采集约定：见 `docs/product/overview.md`
- 后端收尾计划：`docs/plans/deepseek-backend-plan.md`
- 架构：`docs/architecture/overview.md`
- API：`docs/api/overview.md`

## 开发顺序

1. 后端 Search 采集 + 事件 API（优先）
2. 鸿蒙元服务读事件
3. 安卓 / 微信小程序 / 网页

## 本地后端

见根 `README.md` 与 `docs/deployment/local-and-cloud.md`。  
**不要提交** `.env`、签名文件、`agconnect-services.json`、MariaDB 数据目录、真实密钥。

## Pull Request

- 小步改动；说明是否触及 Search 调度（避免误烧配额）
- 新增环境变量时同步 `backend/.env.example`
- 不要在文档里粘贴真实 IP、密钥或本机绝对路径
