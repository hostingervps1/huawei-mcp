module.exports = {
  apps: [
    {
      name: "win-mcp",
      script: "python",
      args: "win_mcp_server.py",
      cwd: "D:\\Desktop",
      interpreter: "none",
    },
    {
      name: "vps-tunnel",
      script: "start-reverse-tunnel.sh",
      cwd: "C:\\Users\\shdj3",
      interpreter: "bash",
    },
  ],
};
