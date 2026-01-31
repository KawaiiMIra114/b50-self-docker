# Maimai Bot Docker 部署指南

## 📋 前提条件

- Docker 已安装
- Docker Compose 已安装
- Git 已安装

---

## 🚀 快速部署

### 方案 A：完整克隆（推荐）

```bash
# 1. 克隆主项目（包含所有代码）
git clone https://github.com/KawaiiMIra114/maimai-bot.git
cd maimai-bot/docker

# 2. 创建配置文件
cp ../config.example.yaml config.yaml

# 3. 编辑配置
nano config.yaml
```

**config.yaml 最小配置：**

```yaml
onebot:
  url: "ws://你的OneBot地址:6700"
  access_token: ""

database:
  path: "data/maimai.db"

web:
  enabled: true
  host: "0.0.0.0"
  port: 8080
```

```bash
# 4. 构建并启动
docker-compose up -d --build

# 5. 查看日志确认启动
docker-compose logs -f
```

---

### 方案 B：仅 Docker 配置（你当前的情况）

如果你只克隆了 `b50-self-docker`，需要额外克隆主项目：

```bash
# 当前目录: /home/milk/b50-self-docker

# 1. 返回上级目录，克隆主项目
cd ..
git clone https://github.com/KawaiiMIra114/maimai-bot.git

# 2. 将 docker 配置复制到主项目
cp -r b50-self-docker/* maimai-bot/docker/

# 3. 进入 docker 目录
cd maimai-bot/docker

# 4. 创建配置文件
cp ../config.example.yaml config.yaml

# 5. 编辑配置
nano config.yaml

# 6. 构建并启动
docker-compose up -d --build
```

---

## 📁 目录结构

```
maimai-bot/                    # 主项目（必须有）
├── maimai_bot/                # Python 源码
├── web/                       # Vue 前端源码
├── config.example.yaml        # 配置模板
├── requirements.txt           # Python 依赖
└── docker/                    # Docker 配置
    ├── Dockerfile             # 镜像构建
    ├── docker-compose.yml     # 容器编排
    ├── README.md              # 本文档
    ├── config.yaml            # 你的配置（需创建）
    ├── data/                  # 数据库（自动创建）
    └── covers/                # 封面缓存（自动创建）
```

---

## 🔧 常用命令

```bash
# 查看容器状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 重启
docker-compose restart

# 停止
docker-compose down

# 更新代码并重建
cd ..
git pull
cd docker
docker-compose up -d --build

# 进入容器调试
docker exec -it maimai-bot bash
```

---

## 🌐 端口说明

| 端口 | 用途 |
|------|------|
| 8080 | Web 管理面板 |

---

## ⚠️ 常见问题

### 1. 构建失败：找不到文件

确保 `docker-compose.yml` 的 `context` 指向主项目根目录：

```yaml
build:
  context: ..           # 必须指向 maimai-bot 根目录
  dockerfile: docker/Dockerfile
```

### 2. OneBot 连接失败

如果 OneBot 也在 Docker 中运行，需要使用相同网络：

```yaml
# docker-compose.yml
networks:
  default:
    external:
      name: onebot_default  # OneBot 容器的网络名
```

或使用 host 网络：

```yaml
services:
  maimai-bot:
    network_mode: host
```

### 3. 权限问题

```bash
# 确保 data 目录可写
mkdir -p data covers
chmod 777 data covers
```

---

## 📞 联系方式

有问题请提交 Issue 或联系作者。
