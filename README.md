# 华为老六 MCP 连接区

系统重装后一键恢复本机 MCP 基础设施。

## 包含内容
- `win_mcp_server.py` — 本机 MCP 服务器 (40+ 工具, FastMCP, 端口 9901)
- `start-reverse-tunnel.sh` — VPS 反向隧道 (9901/2222)
- `ssh_config` — SSH 免密配置
- `claude_settings.json` — Claude Code MCP 配置
- `ecosystem.config.js` — PM2 进程管理
- `restore.sh` — 一键恢复脚本

## 恢复步骤
```bash
git clone https://gitea.srv1403503.hstgr.cloud/tianwang/huawei-mcp.git
cd huawei-mcp
bash restore.sh
```

## 注意
- SSH 密钥 (`~/.ssh/id_ed25519`) 不入仓库，需手动恢复
- Python 依赖: `pip install fastmcp paramiko flask playwright`
- VPS 侧恢复用: `bash /root/mcp-gateway/deploy-vps.sh`
