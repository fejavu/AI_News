#!/usr/bin/env bash
# AI 快报后端一键部署（Linux + Docker）
# 用法：
#   1. 将仓库 backend/ 放到服务器，例如 /opt/ai-news/backend
#   2. cd 到该目录
#   3. cp .env.example .env 并填写 MYSQL_PASSWORD / ADMIN_TOKEN / CORS_ORIGINS / DEEPSEEK_API_KEY 等
#   4. chmod +x deploy.sh && ./deploy.sh
set -e

echo "=========================================="
echo "  AI 快报后端部署"
echo "=========================================="

if ! command -v docker &> /dev/null; then
    echo "[1/5] 安装 Docker..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
else
    echo "[1/5] Docker: $(docker --version)"
fi

if ! docker compose version &> /dev/null; then
    echo "[1/5] 安装 docker compose 插件..."
    apt-get update && apt-get install -y docker-compose-plugin
fi
echo "      docker compose: $(docker compose version --short)"

if [ ! -f .env ]; then
    echo "[2/5] 未找到 .env，已从模板复制。请编辑后重跑："
    cp .env.example .env
    echo "         MYSQL_PASSWORD / ADMIN_TOKEN / CORS_ORIGINS / DEEPSEEK_API_KEY / SMALL_MODEL_*"
    echo "      编辑: nano .env"
    exit 1
fi
echo "[2/5] .env 已存在"

echo "[3/5] 检查必填项..."
MISSING=0
for key in MYSQL_PASSWORD ADMIN_TOKEN CORS_ORIGINS; do
    val=$(grep -E "^${key}=" .env | cut -d'=' -f2-)
    if [ -z "$val" ]; then
        echo "      ✗ ${key} 未设置"
        MISSING=1
    fi
done
if [ "$MISSING" = "1" ]; then
    echo "请补全 .env 后重跑"
    exit 1
fi
echo "      必填项齐全"

echo "[4/5] 构建并启动..."
docker compose pull || true
docker compose up -d --build

echo "[5/5] 等待健康检查..."
sleep 5
if curl -fsS "http://127.0.0.1:8000/api/health" >/dev/null; then
    echo "部署成功：http://127.0.0.1:8000/docs"
else
    echo "服务已启动，但健康检查未通过；请查看：docker compose logs -f app"
    exit 1
fi
