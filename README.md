# Maimai Bot Docker 部署

## 快速开始

```bash
# 1. 克隆仓库
git clone <你的仓库地址>
cd maimai-bot/docker

# 2. 配置
cp ../config.example.yaml config.yaml
# 编辑 config.yaml，配置以下内容：
# - onebot.url: 你的 OneBot WebSocket 地址
# - onebot.access_token: 访问令牌(可选)

# 3. 构建并启动
docker-compose up -d --build

# 4. 查看日志
docker-compose logs -f
```

## 目录结构

```
docker/
├── Dockerfile          # 镜像构建文件
├── docker-compose.yml  # 容器编排配置
├── config.yaml         # 你的配置文件 (需创建)
├── data/               # 数据库 (自动创建)
└── covers/             # 封面缓存 (自动创建)
```

## 常用命令

```bash
# 重启
docker-compose restart

# 停止
docker-compose down

# 更新代码后重新构建
git pull
docker-compose up -d --build

# 进入容器
docker exec -it maimai-bot bash

# 查看容器状态
docker-compose ps
```

## 端口说明

| 端口 | 用途 |
|------|------|
| 8080 | Web 管理面板 |

## 配置说明

config.yaml 最小配置：

```yaml
onebot:
  url: "ws://your-onebot-host:6700"  # OneBot WebSocket 地址
  access_token: ""                   # 可选

database:
  path: "data/maimai.db"

web:
  enabled: true
  host: "0.0.0.0"
  port: 8080
```

## 网络配置

如果 OneBot 运行在同一服务器的另一个 Docker 容器中，需要使用相同的网络：

```yaml
# docker-compose.yml
networks:
  default:
    external:
      name: onebot_network  # OneBot 容器的网络名
```
