# 华为老六 MCP 连接区

系统重装后一键恢复本机 MCP 基础设施。

## 目录结构
```
huawei-mcp/
├── local/                  # 本机侧文件
│   ├── win_mcp_server.py   # MCP 服务器 (40+ 工具, FastMCP, 端口 9901)
│   ├── ecosystem.config.js # PM2 进程管理
│   ├── restore.sh          # 一键恢复脚本
│   ├── ssh_config          # SSH 免密配置
│   ├── bashrc              # bash 配置
│   ├── start-reverse-tunnel.sh  # VPS 反向隧道 (9901/2222)
│   └── claude_settings.json    # Claude Code MCP 配置
├── vps/                    # VPS 侧
│   └── deploy-vps.sh       # VPS 部署脚本
├── scripts/                # 工具脚本 (eye.py, brain.py 等)
└── README.md
```

## 恢复步骤
```bash
# 从 GitHub 克隆（推荐）
git clone git@github.com:hostingervps1/huawei-mcp.git
cd huawei-mcp
bash local/restore.sh

# 备用：从 Gitea 克隆
git clone https://gitea.srv1403503.hstgr.cloud/tianwang/huawei-mcp.git
cd huawei-mcp
bash local/restore.sh
```

## 注意
- SSH 密钥 (`~/.ssh/id_ed25519`, `~/.ssh/id_ed25519_2`) 不入仓库，需手动恢复
- Python 依赖: `pip install fastmcp paramiko flask playwright`
- VPS 侧恢复用: `bash vps/deploy-vps.sh`
