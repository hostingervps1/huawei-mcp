#!/bin/bash
# 华为本机 MCP 连接区一键恢复脚本
# 用法: bash restore.sh
# 前提: Git, Python 3.12+, Node.js(pm2), pip install fastmcp paramiko flask 已装好

set -e
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="$HOME"
DESKTOP="D:/Desktop"

echo "=== 华为老六 MCP 连接区恢复 ==="

# 1. SSH 配置
echo "[1/5] SSH 配置..."
mkdir -p "$HOME_DIR/.ssh"
cp "$REPO_DIR/ssh_config" "$HOME_DIR/.ssh/config"
# SSH密钥需要手动放（安全原因不入仓库）
if [ ! -f "$HOME_DIR/.ssh/id_ed25519" ]; then
    echo "  ⚠ 请手动放置 ~/.ssh/id_ed25519 密钥文件"
fi

# 2. MCP 服务器
echo "[2/5] MCP 服务器..."
cp "$REPO_DIR/win_mcp_server.py" "$DESKTOP/win_mcp_server.py"

# 3. 反向隧道
echo "[3/5] 反向隧道..."
cp "$REPO_DIR/start-reverse-tunnel.sh" "$HOME_DIR/start-reverse-tunnel.sh"

# 4. Claude Code 配置
echo "[4/5] Claude Code 配置..."
mkdir -p "$HOME_DIR/.claude"
cp "$REPO_DIR/claude_settings.json" "$HOME_DIR/.claude/settings.json"

# 5. PM2 启动
echo "[5/5] PM2 进程..."
pm2 kill 2>/dev/null || true
cd "$REPO_DIR"
pm2 start ecosystem.config.js
pm2 save
pm2 startup 2>/dev/null || echo "  手动执行 pm2 startup 完成开机自启"

# 6. PowerShell VPS 快捷命令
PS_DIR="$HOME_DIR/Documents/PowerShell"
mkdir -p "$PS_DIR"
cat > "$PS_DIR/Microsoft.PowerShell_profile.ps1" << 'PSEOF'
function VPS { ssh vast @args }
Set-Alias -Name vps -Value VPS
PSEOF

echo ""
echo "=== 恢复完成 ==="
echo "验证: ssh vast / pm2 list / curl http://localhost:9901/mcp"
