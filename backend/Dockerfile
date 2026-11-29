# AI 快报后端镜像。默认不装 Playwright 浏览器。
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# 默认 PyPI；构建环境若需镜像可自行改成国内源
RUN pip install --upgrade pip && pip install -r requirements.txt

# ===== 可选：启用 Playwright 渲染 =====
# 仅当 PLAYWRIGHT_ENABLED=1 且来源 requires_render=1 时需要。
# 默认注释掉以减小镜像体积；需要时取消下面两行注释：
# RUN playwright install chromium --with-deps
# ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

# 拷贝应用代码
COPY . .

EXPOSE 8000

# 启动：先建表，再跑 uvicorn（调度器随应用 lifespan 启动）
CMD ["sh", "-c", "python -m scripts.init_db && uvicorn main:app --host 0.0.0.0 --port 8000"]
