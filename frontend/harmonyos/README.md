# 鸿蒙元服务前端

现行第一客户端。主页 / 详情读后端事件 API：

- `GET /api/events`
- `GET /api/events/{id}`

卡片展示行业 + 事件类型双标签；详情列出来源。推送与华为账号后置。

## 本地配置（勿提交）

若上架 AppGallery Connect，自行从控制台下载后放到对应位置（已在 `.gitignore`）：

- `entry/agconnect-services.json`（可用 `entry/agconnect-services.json.example` 对照）
- `signing-config.json5`
- `local.properties`

修改 `entry/src/main/ets/data/ApiClient.ets` 中的 `API_BASE_URL`：

- 模拟器：`http://10.0.2.2:8000`
- 真机：`http://<开发机局域网IP>:8000`

依赖：`ohpm install`（生成 `oh_modules/`，不入库）。已移除 `@hw-agconnect/cloud` 与 `AGCClient.ets`。
