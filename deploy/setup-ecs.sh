#!/bin/bash
set -e

echo "=========================================="
echo " Wise Agent - ECS 初始化脚本"
echo " 适用于 Ubuntu 22.04 / 24.04"
echo "=========================================="

if [ "$EUID" -ne 0 ]; then
    echo "[错误] 请使用 root 用户或 sudo 运行此脚本"
    exit 1
fi

echo "[1/5] 更新系统包..."
apt-get update -y
apt-get upgrade -y

echo "[2/5] 安装 Docker..."
if command -v docker &> /dev/null; then
    echo "  Docker 已安装，跳过"
else
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
    echo "  Docker 安装完成"
fi

echo "[3/5] 安装 Docker Compose..."
if command -v docker compose &> /dev/null; then
    echo "  Docker Compose 已安装，跳过"
else
    apt-get install -y docker-compose-plugin
    echo "  Docker Compose 安装完成"
fi

echo "[4/5] 安装 Nginx..."
if command -v nginx &> /dev/null; then
    echo "  Nginx 已安装，跳过"
else
    apt-get install -y nginx
    systemctl enable nginx
    systemctl start nginx
    echo "  Nginx 安装完成"
fi

echo "[5/5] 配置防火墙..."
if command -v ufw &> /dev/null; then
    ufw allow 22/tcp
    ufw allow 80/tcp
    ufw allow 443/tcp
    ufw --force enable
    echo "  防火墙配置完成"
else
    echo "  未检测到 ufw，跳过（请确保安全组已配置）"
fi

echo ""
echo "=========================================="
echo " 初始化完成！"
echo "=========================================="
echo ""
echo "下一步："
echo "  1. 将项目代码上传到服务器"
echo "  2. 运行 deploy.sh 部署应用"
echo ""
echo "安全组提醒："
echo "  请确保阿里云安全组已开放以下端口："
echo "  - 22  (SSH)"
echo "  - 80  (HTTP)"
echo "  - 443 (HTTPS, 可选)"
echo ""
