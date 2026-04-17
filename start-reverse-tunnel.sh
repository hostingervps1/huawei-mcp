#!/bin/bash
# 反向隧道：让VPS可以连回本机
# VPS上 9901 → 本机 9901 (win-mcp)
# VPS上 2222 → 本机 22 (SSH)

echo "[$(date)] 启动VPS反向隧道..."

ssh -N \
  -o ServerAliveInterval=60 \
  -o ServerAliveCountMax=3 \
  -o ExitOnForwardFailure=yes \
  -R 9901:localhost:9901 \
  -R 2222:localhost:22 \
  vast

echo "[$(date)] 反向隧道断开，30秒后重连..."
sleep 30
exec $0
