# Maimai Bot Docker 部署

##  一键部署

```bash
# 1. 克隆仓库
git clone https://github.com/KawaiiMIra114/b50-self-docker.git
cd b50-self-docker

# 2. 创建配置文件
cp config.example.yaml config.yaml

# 3. 编辑配置 (必须修改 OneBot 地址)
nano config.yaml

# 4. 构建并启动
docker-compose up -d --build

# 5. 查看日志
docker-compose logs -f
```

---

## ⚙️ 配置说明

编辑 `config.yaml`：

```yaml
onebot:
  url: "ws://你的OneBot地址:6700"  # ← 必须修改
  access_token: ""                 # 如有 Token 填这里

database:
  path: "data/maimai.db"

web:
  enabled: true
  host: "0.0.0.0"
  port: 8080
```

---

## 📁 目录结构

```
b50-self-docker/
├── Dockerfile              # Docker 镜像
├── docker-compose.yml      # 容器编排
├── config.example.yaml     # 配置模板
├── requirements.txt        # Python 依赖
├── maimai_bot/             # 机器人源码
├── web/                    # 前端源码
├── config.yaml             # 你的配置 (需创建)
├── data/                   # 数据库 (自动)
└── covers/                 # 封面缓存 (自动)
```

---

## 🔧 常用命令

```bash
docker-compose logs -f      # 查看日志
docker-compose restart      # 重启
docker-compose down         # 停止
docker-compose up -d --build  # 重新构建
```

---

## 🌐 访问

- Web 面板: `http://服务器IP:8080`
