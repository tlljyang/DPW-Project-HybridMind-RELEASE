#!/bin/bash
# Build and start script for HybridMind Docker deployment
# Usage: sudo bash build.sh [--proxy]
#   --proxy: use socks5://127.0.0.1:7890 proxy for building

set -e

echo "=== HybridMind Docker Build Script ==="

if [ "$EUID" -ne 0 ]; then
  echo "Please run with sudo: sudo bash build.sh"
  exit 1
fi

cd "$(dirname "$0")"

PROXY_FLAG=""
if [ "$1" = "--proxy" ]; then
  HOST_IP=$(ip route | grep default | awk '{print $3}' | head -1)
  PROXY_URL="socks5://${HOST_IP}:7890"
  echo "Using proxy: ${PROXY_URL}"
  export HTTP_PROXY="$PROXY_URL"
  export HTTPS_PROXY="$PROXY_URL"
  export ALL_PROXY="$PROXY_URL"
  export http_proxy="$PROXY_URL"
  export https_proxy="$PROXY_URL"
  export all_proxy="$PROXY_URL"
  PROXY_FLAG="--build-arg HTTP_PROXY=$PROXY_URL --build-arg HTTPS_PROXY=$PROXY_URL --build-arg ALL_PROXY=$PROXY_URL"
fi

echo "[1/3] Building Docker images..."
eval docker-compose build $PROXY_FLAG --no-cache 2>&1 || {
  echo "Build failed, retrying without proxy..."
  unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
  docker-compose build --no-cache
}

echo "[2/3] Starting services..."
docker-compose up -d

echo "[3/3] Waiting for services to be ready..."
echo "Checking health..."
for i in $(seq 1 30); do
  if curl -s http://localhost:20000 > /dev/null 2>&1; then
    echo "Frontend is ready!"
    break
  fi
  echo "  Waiting... ($i/30)"
  sleep 2
done

echo ""
echo "=== Build Complete ==="
echo "Access: http://localhost:20000"
echo ""
echo "Commands:"
echo "  sudo docker-compose logs -f         # View logs"
echo "  sudo docker-compose down             # Stop"
echo "  sudo docker-compose restart          # Restart"
echo "  sudo bash build.sh --proxy           # Rebuild with proxy"
