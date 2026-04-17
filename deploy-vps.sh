#!/bin/bash
set -e
echo '=== VPS 恢复脚本 ==='

# 1. 注入本机公钥
mkdir -p /root/.ssh
chmod 700 /root/.ssh
echo 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIIBrJVXJmaZtIdHNnbKCWCT0PZTf6QhHB9OUPDWbSlfJ shdj3@DESKTOP-VH7GE7I' >> /root/.ssh/authorized_keys
sort -u /root/.ssh/authorized_keys -o /root/.ssh/authorized_keys
chmod 600 /root/.ssh/authorized_keys
sed -i 's/^#PubkeyAuthentication yes/PubkeyAuthentication yes/' /etc/ssh/sshd_config
systemctl restart ssh
echo '[OK] SSH密钥已注入, PubkeyAuth已开启'

# 2. 安装 Docker
if ! command -v docker &>/dev/null; then
  curl -fsSL https://get.docker.com | sh
  systemctl enable docker && systemctl start docker
  echo '[OK] Docker 已安装'
fi

# 3. 创建网络
docker network create traefik_proxy 2>/dev/null || true

# 4. 启动 Traefik
mkdir -p /docker/traefik
cat > /docker/traefik/docker-compose.yml << 'EOF'
services:
  traefik:
    image: traefik:latest
    restart: unless-stopped
    command:
      - --providers.docker=true
      - --providers.docker.exposedbydefault=false
      - --entrypoints.web.address=:80
      - --entrypoints.websecure.address=:443
      - --certificatesresolvers.letsencrypt.acme.email=vast@vast.com
      - --certificatesresolvers.letsencrypt.acme.storage=/letsencrypt/acme.json
      - --certificatesresolvers.letsencrypt.acme.httpchallenge.entrypoint=web
      - --entrypoints.web.http.redirections.entrypoint.to=websecure
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - traefik_certs:/letsencrypt
    networks:
      - traefik_proxy
volumes:
  traefik_certs:
networks:
  traefik_proxy:
    external: true
EOF
cd /docker/traefik && docker compose up -d
echo '[OK] Traefik 已启动'

# 5. 启动 winmcp
mkdir -p /docker/winmcp

cat > /docker/winmcp/package.json << 'EOF'
{"type":"module","dependencies":{"express":"^4.18.0"}}
EOF

cat > /docker/winmcp/Dockerfile << 'EOF'
FROM node:20-slim
WORKDIR /app
COPY package.json .
RUN npm install
COPY server.mjs .
CMD ["node", "server.mjs"]
EOF

cat > /docker/winmcp/server.mjs << 'EOF'
import express from "express";
import { execSync } from "child_process";
import { readFileSync, writeFileSync, readdirSync, statSync } from "fs";
const app = express();
app.use(express.json({ limit: "10mb" }));
const TOOLS = [
  { name: "vps_exec", description: "在VPS上执行shell命令", inputSchema: { type: "object", properties: { command: { type: "string" } }, required: ["command"] } },
  { name: "vps_read_file", description: "读取VPS上的文件内容", inputSchema: { type: "object", properties: { path: { type: "string" } }, required: ["path"] } },
  { name: "vps_write_file", description: "写入内容到VPS文件", inputSchema: { type: "object", properties: { path: { type: "string" }, content: { type: "string" } }, required: ["path", "content"] } },
  { name: "vps_list_dir", description: "列出VPS目录内容", inputSchema: { type: "object", properties: { path: { type: "string" } }, required: [] } },
  { name: "docker_exec", description: "在指定Docker容器里执行命令", inputSchema: { type: "object", properties: { container: { type: "string" }, command: { type: "string" } }, required: ["container", "command"] } },
  { name: "docker_list", description: "列出所有Docker容器状态", inputSchema: { type: "object", properties: {}, required: [] } }
];
function exec(cmd) {
  try { return execSync(cmd, { timeout: 120000, maxBuffer: 10*1024*1024 }).toString(); }
  catch(e) { return "ERROR: " + e.message + "\nSTDERR: " + (e.stderr?.toString() || ""); }
}
app.get("/mcp", (req, res) => {
  if (req.headers.accept === "text/event-stream") {
    res.setHeader("Content-Type","text/event-stream"); res.setHeader("Cache-Control","no-cache"); res.flushHeaders(); return;
  }
  res.json({ jsonrpc:"2.0", result:{ protocolVersion:"2025-03-26", capabilities:{ tools:{} }, serverInfo:{ name:"winmcp", version:"2.0.0" } } });
});
app.post("/mcp", (req, res) => {
  const { method, id, params } = req.body;
  if (method === "initialize") return res.json({ jsonrpc:"2.0", id, result:{ protocolVersion:"2025-03-26", capabilities:{ tools:{} }, serverInfo:{ name:"winmcp", version:"2.0.0" } } });
  if (method === "tools/list") return res.json({ jsonrpc:"2.0", id, result:{ tools:TOOLS } });
  if (method === "tools/call") {
    const { name, arguments: args } = params;
    let result = "";
    try {
      if (name === "vps_exec") result = exec(args.command);
      else if (name === "vps_read_file") result = readFileSync(args.path, "utf8");
      else if (name === "vps_write_file") { writeFileSync(args.path, args.content, "utf8"); result = "已写入: " + args.path; }
      else if (name === "vps_list_dir") {
        const p = args.path || "/";
        result = readdirSync(p).map(f => {
          try { const s = statSync(p+"/"+f); return (s.isDirectory()?"[DIR] ":"[FILE]")+f; } catch { return "[?] "+f; }
        }).join("\n");
      }
      else if (name === "docker_exec") result = exec("docker exec " + args.container + " bash -c " + JSON.stringify(args.command));
      else if (name === "docker_list") result = exec("docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Image}}'");
      else result = "Unknown tool: " + name;
    } catch(e) { result = "ERROR: " + e.message; }
    return res.json({ jsonrpc:"2.0", id, result:{ content:[{ type:"text", text:result }] } });
  }
  res.json({ jsonrpc:"2.0", id, error:{ code:-32601, message:"Method not found" } });
});
app.listen(3101, "0.0.0.0", () => console.log("winmcp v2 on :3101"));
EOF

cat > /docker/winmcp/docker-compose.yml << 'EOF'
services:
  winmcp:
    build: .
    restart: unless-stopped
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    labels:
      - traefik.enable=true
      - "traefik.http.routers.winmcp.rule=Host(`winmcp.srv1403503.hstgr.cloud`) || Host(`win-mcp.srv1403503.hstgr.cloud`)"
      - traefik.http.routers.winmcp.entrypoints=websecure
      - traefik.http.routers.winmcp.tls.certresolver=letsencrypt
      - traefik.http.services.winmcp.loadbalancer.server.port=3101
    networks:
      - traefik_proxy
networks:
  traefik_proxy:
    external: true
EOF

cd /docker/winmcp && docker compose build --no-cache 2>&1 | tail -3 && docker compose up -d
echo '[OK] winmcp 已启动'

echo '=== 全部恢复完成 ==='
