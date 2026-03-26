# GarmentKeeper 部署指南

## 快速部署（推荐）

在 Linux 服务器上执行以下命令即可完成部署：

```bash
# 1. 克隆项目
git clone https://github.com/your-repo/GarmentKeeper.git
cd GarmentKeeper

# 2. 运行部署脚本
sudo bash deploy.sh
```

部署脚本会自动：
- 检测并安装 Docker 和 Docker Compose
- 创建环境配置文件
- 构建并启动所有服务
- 检查服务健康状态

## 手动部署

### 1. 环境要求

- 操作系统: Ubuntu 20.04+, Debian 10+, CentOS 8+
- Docker 20.10+
- Docker Compose 2.0+
- 内存: 2GB+
- 硬盘: 10GB+

### 2. 安装 Docker

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com | sh
sudo systemctl enable docker
sudo systemctl start docker

# 将当前用户添加到docker组（可选）
sudo usermod -aG docker $USER
```

### 3. 配置环境变量

```bash
# 复制配置模板
cp .env.example .env

# 编辑配置文件
nano .env
```

配置项说明：

| 变量 | 说明 | 示例 |
|------|------|------|
| MYSQL_ROOT_PASSWORD | MySQL root密码 | StrongPassword123 |
| SECRET_KEY | Flask密钥 | 随机字符串 |
| JWT_SECRET_KEY | JWT密钥 | 随机字符串 |
| AI_API_KEY | 通义千问API密钥 | sk-xxx |
| WEATHER_API_KEY | 和风天气API密钥 | xxx |

### 4. 启动服务

```bash
# 构建并启动
docker compose up -d --build

# 查看状态
docker compose ps

# 查看日志
docker compose logs -f
```

### 5. 访问应用

- 前端地址: http://your-server-ip
- 默认管理员: admin / admin123

## 常用命令

```bash
# 查看所有容器状态
docker compose ps

# 查看实时日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f backend
docker compose logs -f frontend

# 重启所有服务
docker compose restart

# 重启特定服务
docker compose restart backend

# 停止所有服务
docker compose down

# 停止并删除数据卷（危险！会删除数据）
docker compose down -v

# 重新构建并启动
docker compose up -d --build

# 进入容器调试
docker compose exec backend bash
docker compose exec mysql mysql -uroot -p
```

## 更新部署

```bash
# 拉取最新代码
git pull

# 重新构建并启动
docker compose up -d --build
```

## 数据备份

### 备份数据库

```bash
# 备份MySQL数据
docker compose exec mysql mysqldump -uroot -p garment_keeper > backup_$(date +%Y%m%d).sql

# 或直接在容器外执行
docker exec garment_mysql mysqldump -uroot -p$MYSQL_ROOT_PASSWORD garment_keeper > backup.sql
```

### 备份上传文件

```bash
# 复制上传目录
docker cp garment_backend:/app/uploads ./uploads_backup
```

### 恢复数据

```bash
# 恢复数据库
docker exec -i garment_mysql mysql -uroot -p$MYSQL_ROOT_PASSWORD garment_keeper < backup.sql

# 恢复上传文件
docker cp ./uploads_backup/. garment_backend:/app/uploads/
```

## HTTPS 配置

### 使用 Let's Encrypt（推荐）

1. 安装 Certbot:
```bash
apt install certbot
```

2. 获取证书:
```bash
certbot certonly --standalone -d your-domain.com
```

3. 将证书复制到ssl目录:
```bash
mkdir -p ssl
cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ssl/
cp /etc/letsencrypt/live/your-domain.com/privkey.pem ssl/
```

4. 修改前端nginx配置启用HTTPS，重启服务

### 自签名证书（测试用）

```bash
mkdir -p ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout ssl/privkey.pem \
    -out ssl/fullchain.pem \
    -subj "/CN=localhost"
```

## 故障排查

### 服务无法启动

```bash
# 检查日志
docker compose logs backend
docker compose logs mysql

# 检查端口占用
netstat -tlnp | grep -E '80|443|3306|5000'
```

### 数据库连接失败

```bash
# 检查MySQL是否正常
docker compose exec mysql mysql -uroot -p -e "SELECT 1"

# 检查网络连接
docker compose exec backend ping mysql
```

### 前端无法访问后端

```bash
# 检查后端健康状态
curl http://localhost:5000/api/auth/health

# 检查nginx配置
docker compose exec frontend nginx -t
```

## 系统架构

```
                    ┌─────────────┐
                    │   Client    │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   Nginx     │ :80/:443
                    │  (frontend) │
                    └──────┬──────┘
                           │
              ┌────────────┴────────────┐
              │                         │
       ┌──────▼──────┐          ┌──────▼──────┐
       │   Static    │          │   /api/*    │
       │   Files     │          │   Proxy     │
       └─────────────┘          └──────┬──────┘
                                       │
                                ┌──────▼──────┐
                                │   Flask     │ :5000
                                │  (backend)  │
                                └──────┬──────┘
                                       │
                                ┌──────▼──────┐
                                │   MySQL     │ :3306
                                └─────────────┘
```

## 资源占用

| 服务 | 内存 | CPU |
|------|------|-----|
| MySQL | 300-500MB | 低 |
| Backend | 100-200MB | 低 |
| Frontend (Nginx) | 10-20MB | 极低 |
| **总计** | ~500-700MB | 低 |

## 支持

如有问题，请提交 Issue 或联系开发者。
