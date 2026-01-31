# =============================================
# Maimai Bot Dockerfile
# 多阶段构建：前端构建 + Python 运行环境
# =============================================
# 
# 使用方法:
#   cd docker
#   docker-compose up -d --build
#
# 注意: 此 Dockerfile 需要在项目根目录构建
# =============================================

# ===== Stage 1: 构建 Vue 前端 =====
FROM node:20-alpine AS frontend-builder

WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build


# ===== Stage 2: Python 运行环境 =====
FROM python:3.11-slim-bookworm

LABEL maintainer="KawaiiMira"
LABEL description="Maimai DX Bot"

WORKDIR /app

# 环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# 安装系统依赖
# libzbar0: pyzbar 二维码识别
# 其他: playwright 浏览器依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libzbar0 \
    libglib2.0-0 \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    libatspi2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 安装 Playwright 浏览器 (仅 Chromium)
RUN playwright install chromium

# 复制应用代码
COPY maimai_bot/ ./maimai_bot/
COPY config.example.yaml ./

# 从前端构建阶段复制静态文件
COPY --from=frontend-builder /app/maimai_bot/web/static ./maimai_bot/web/static/

# 创建数据目录
RUN mkdir -p /app/data

# 暴露端口
EXPOSE 8080

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/api/status')" || exit 1

# 启动命令
CMD ["python", "-m", "maimai_bot.main"]
