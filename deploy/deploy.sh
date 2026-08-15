#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
CONTAINER_NAME="wise-agent"
IMAGE_NAME="wise-agent:latest"

echo "=========================================="
echo " Wise Agent - 一键部署脚本"
echo "=========================================="

if [ "$EUID" -ne 0 ]; then
    echo "[错误] 请使用 root 用户或 sudo 运行此脚本"
    exit 1
fi

echo "[1/5] 检查项目文件..."
if [ ! -f "$PROJECT_DIR/Dockerfile" ]; then
    echo "[错误] 未找到 Dockerfile，请确认项目目录正确"
    exit 1
fi
if [ ! -f "$PROJECT_DIR/wise-rules.yaml" ]; then
    echo "[警告] 未找到 wise-rules.yaml，将使用默认配置"
fi

echo "[2/5] 构建 Docker 镜像..."
cd "$PROJECT_DIR"
docker build -t "$IMAGE_NAME" .
echo "  镜像构建完成"

echo "[3/5] 停止旧容器（如有）..."
docker stop "$CONTAINER_NAME" 2>/dev/null || true
docker rm "$CONTAINER_NAME" 2>/dev/null || true

echo "[4/5] 启动新容器..."

API_KEY="${WISE_API_KEY:-}"
if [ -z "$API_KEY" ]; then
    echo "[警告] 未设置 WISE_API_KEY 环境变量"
    echo "  容器将启动，但需要配置 API Key 后才能使用真实 LLM"
    echo "  设置方法: export WISE_API_KEY='your-key' 后重新运行此脚本"
    docker run -d \
        --name "$CONTAINER_NAME" \
        --restart unless-stopped \
        -p 127.0.0.1:7860:7860 \
        "$IMAGE_NAME"
else
    docker run -d \
        --name "$CONTAINER_NAME" \
        --restart unless-stopped \
        -p 127.0.0.1:7860:7860 \
        -e WISE_API_KEY="$API_KEY" \
        "$IMAGE_NAME"
fi
echo "  容器启动完成"

echo "[5/5] 配置 Nginx..."
cp "$SCRIPT_DIR/nginx.conf" /etc/nginx/sites-available/wise-agent
ln -sf /etc/nginx/sites-available/wise-agent /etc/nginx/sites-enabled/wise-agent
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx
echo "  Nginx 配置完成"

echo ""
echo "=========================================="
echo " 部署完成！"
echo "=========================================="
echo ""

PUBLIC_IP=$(curl -s http://100.100.100.200/latest/meta-data/eipv4 2>/dev/null || \
            curl -s http://100.100.100.200/latest/meta-data/public-ipv4 2>/dev/null || \
            echo "<你的公网IP>")

echo "访问地址: http://$PUBLIC_IP"
echo ""
echo "常用命令："
echo "  查看日志:   docker logs -f $CONTAINER_NAME"
echo "  重启容器:   docker restart $CONTAINER_NAME"
echo "  停止容器:   docker stop $CONTAINER_NAME"
echo "  查看状态:   docker ps"
echo ""
