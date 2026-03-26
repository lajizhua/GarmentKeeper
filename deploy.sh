#!/bin/bash

# ============================================
# GarmentKeeper 快速部署脚本
# 支持: Ubuntu 20.04+, Debian 10+, CentOS 8+
# ============================================

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否为root用户
check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "请使用 root 用户运行此脚本，或使用 sudo"
        exit 1
    fi
}

# 检测系统类型
detect_os() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        VER=$VERSION_ID
    else
        log_error "无法检测操作系统类型"
        exit 1
    fi
    log_info "检测到操作系统: $OS $VER"
}

# 安装Docker
install_docker() {
    if command -v docker &> /dev/null; then
        log_info "Docker 已安装"
        docker --version
        return
    fi

    log_info "正在安装 Docker..."

    # 安装依赖
    if command -v apt-get &> /dev/null; then
        apt-get update
        apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release

        # 添加Docker GPG密钥
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

        # 添加Docker仓库
        echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

        apt-get update
        apt-get install -y docker-ce docker-ce-cli containerd.io
    elif command -v yum &> /dev/null; then
        yum install -y yum-utils
        yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
        yum install -y docker-ce docker-ce-cli containerd.io
    else
        log_error "不支持的包管理器"
        exit 1
    fi

    # 启动Docker服务
    systemctl start docker
    systemctl enable docker

    log_info "Docker 安装完成"
}

# 安装Docker Compose
install_docker_compose() {
    if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
        log_info "Docker Compose 已安装"
        return
    fi

    log_info "正在安装 Docker Compose..."

    # 使用Docker Compose V2 (作为Docker插件)
    DOCKER_CONFIG=${DOCKER_CONFIG:-$HOME/.docker}
    mkdir -p $DOCKER_CONFIG/cli-plugins
    curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o $DOCKER_CONFIG/cli-plugins/docker-compose
    chmod +x $DOCKER_CONFIG/cli-plugins/docker-compose

    log_info "Docker Compose 安装完成"
}

# 创建环境配置文件
setup_env() {
    if [ -f .env ]; then
        log_warn ".env 文件已存在，跳过创建"
        return
    fi

    log_info "创建环境配置文件..."

    # 生成随机密钥
    SECRET_KEY=$(openssl rand -hex 32)
    JWT_SECRET_KEY=$(openssl rand -hex 32)
    MYSQL_ROOT_PASSWORD=$(openssl rand -base64 16 | tr -dc 'a-zA-Z0-9' | head -c 16)

    cat > .env << EOF
# 自动生成的配置文件 - $(date)

# 数据库配置
MYSQL_ROOT_PASSWORD=$MYSQL_ROOT_PASSWORD

# 安全密钥
SECRET_KEY=$SECRET_KEY
JWT_SECRET_KEY=$JWT_SECRET_KEY

# AI配置 (阿里云通义千问) - 请填写您的API Key
AI_ENABLED=true
AI_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions
AI_API_KEY=
AI_MODEL=qwen-vl-plus

# 天气配置 (和风天气) - 请填写您的API Key
WEATHER_API_KEY=
WEATHER_API_URL=https://devapi.qweather.com/v7/weather/now
WEATHER_GEO_URL=https://geoapi.qweather.com/v2/city/lookup
EOF

    log_info ".env 文件已创建"
    log_warn "请编辑 .env 文件，填写 AI_API_KEY 和 WEATHER_API_KEY"
}

# 构建并启动服务
start_services() {
    log_info "正在构建并启动服务..."

    # 使用docker compose (V2) 或 docker-compose (V1)
    if docker compose version &> /dev/null; then
        docker compose up -d --build
    else
        docker-compose up -d --build
    fi

    log_info "服务启动完成"
}

# 检查服务状态
check_status() {
    log_info "检查服务状态..."

    if docker compose version &> /dev/null; then
        docker compose ps
    else
        docker-compose ps
    fi

    echo ""
    log_info "等待服务就绪..."
    sleep 10

    # 检查健康状态
    if curl -s http://localhost/api/auth/health | grep -q "healthy"; then
        log_info "后端服务正常运行"
    else
        log_warn "后端服务可能还在启动中，请稍后检查"
    fi

    if curl -s http://localhost | grep -q "html"; then
        log_info "前端服务正常运行"
    else
        log_warn "前端服务可能还在启动中，请稍后检查"
    fi
}

# 显示访问信息
show_info() {
    echo ""
    echo "============================================"
    echo -e "${GREEN}GarmentKeeper 部署完成！${NC}"
    echo "============================================"
    echo ""
    echo "访问地址: http://$(hostname -I | awk '{print $1}')"
    echo ""
    echo "默认管理员账号:"
    echo "  用户名: admin"
    echo "  密码: admin123"
    echo ""
    echo "重要提示:"
    echo "  1. 请立即修改管理员密码"
    echo "  2. 编辑 .env 文件配置 AI 和天气 API"
    echo "  3. 生产环境建议配置 HTTPS"
    echo ""
    echo "常用命令:"
    echo "  查看日志: docker compose logs -f"
    echo "  重启服务: docker compose restart"
    echo "  停止服务: docker compose down"
    echo "  更新服务: git pull && docker compose up -d --build"
    echo ""
}

# 主函数
main() {
    echo "============================================"
    echo "GarmentKeeper 快速部署脚本"
    echo "============================================"
    echo ""

    check_root
    detect_os
    install_docker
    install_docker_compose
    setup_env
    start_services
    check_status
    show_info
}

# 运行主函数
main "$@"
