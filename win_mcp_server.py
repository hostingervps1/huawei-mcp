"""
华为老六 本机MCP服务器
提供对本机Windows系统的完整控制能力
端口: 9901
"""

from fastmcp import FastMCP
import subprocess
import os
import sys
import json
import requests
import pyperclip
import base64
from pathlib import Path
from datetime import datetime

mcp = FastMCP("华为老六本机控制器")

# ===== 全局凭证库 =====
CREDS = {
    "gemini": {
        "key1": "AIzaSyA_Pc-3y97T5IExwQPZ6SNAMhyTd7FY19o",
        "key2": "AIzaSyCv_CA3WFQc6zFCGZH-B74hGU3acDJWINw",
        "model_primary": "gemini-2.5-flash",
        "model_fallback": "gemini-2.5-flash-lite",
    },
    "openrouter": {
        "key": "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",
        "qianwen_model": "qwen/qwen-vl-max",
    },
    "vps": {
        "host": "62.72.1.199",
        "user": "root",
        "password": "Aa4702083@@@",
        "ssh_key": "~/.ssh/id_ed25519",
        "desc": "Hostinger VPS，灰灰驻守，Ubuntu，46个Docker容器",
    },
    "aliyun": {
        "host": "47.99.116.118",
        "user": "root",
        "password": "Aa4702083@@@",
        "access_key_id": "ALIYUN_ACCESS_KEY_ID",
        "access_key_secret": "ALIYUN_ACCESS_KEY_SECRET",
        "instance_id": "i-bp1djuech543a5h17xet",
        "desc": "中国阿里云，4核8G，WireGuard VPN出口",
    },
    "gitea": {
        "host": "http://62.72.1.199:3000",
        "laoliu_token": "1e298667372cd9b0e6f5f7a119a8a81279e2d85f",
        "huihui_token": "a8a472cf453935a4a6d7ad39b7ed4456b7967b2d",
        "repo": "dao/command-center",
    },
    "logto": {
        "endpoint": "https://logto-qm8x.srv1403503.hstgr.cloud",
        "admin_user": "admin",
        "admin_password": "Admin@Logto2026",
        "m2m_id": "m-default",
        "m2m_secret": "FFKw7ugQbA1kc2GywMlwXgLvFCt0v8d4",
        "db_url": "postgres://logto:5vzQQVsvetJIdUXRQEtJ0iwDz5JUY8YG@logto-db:5432/logto",
    },
    "mailtm": {
        "email": "laoliutianwang@deltajohnsons.com",
        "password": "Tianwang@2026!",
        "api": "https://api.mail.tm",
        "desc": "老六专属邮箱，接验证码用",
    },
    "m365": {
        "tenant_id": "consumers",
        "client_id": "51483342-085c-4d86-bf88-cf50c7252078",
        "account": "shdj35440@gmail.com",
        "token_cache": "C:/m365_brain/cmd/graph_token.json",
        "scope": "Mail.Read Mail.ReadWrite Mail.Send Calendars.ReadWrite Files.ReadWrite offline_access",
    },
    "wireguard_aliyun": {
        "server_pubkey": "kv6Zhz+seGT2auPc7K5D1LVnVKkD2fznvB6XApeH2iQ=",
        "local_privkey": "qM6oLcO4acyMR9MH2KvnU7ZxD/InQbbS1KCj21mcv2c=",
        "local_ip": "10.0.0.3",
        "endpoint": "47.99.116.118:51820",
    },
}

GEMINI_KEY = CREDS["gemini"]["key1"]


@mcp.tool()
def get_credentials(service: str = None) -> str:
    """获取本机所有凭证。service可指定: gemini/openrouter/vps/aliyun/gitea/logto/mailtm/m365。不指定返回全部。"""
    if service:
        if service in CREDS:
            return json.dumps(CREDS[service], indent=2, ensure_ascii=False)
        return f"未找到服务: {service}，可用: {', '.join(CREDS.keys())}"
    # 返回脱敏摘要
    summary = {}
    for k, v in CREDS.items():
        summary[k] = {kk: (vv[:8] + "..." if isinstance(vv, str) and len(vv) > 12 and any(x in kk.lower() for x in ["key","secret","password","token","pass"]) else vv)
                      for kk, vv in v.items()}
    return json.dumps(summary, indent=2, ensure_ascii=False)

# ===== 命令执行 =====

@mcp.tool()
def run_powershell(command: str, timeout: int = 60) -> str:
    """执行PowerShell命令。可以做任何事：安装软件、操作文件、查系统信息、控制Windows等。"""
    result = subprocess.run(
        ["powershell.exe", "-ExecutionPolicy", "Bypass", "-NoProfile", "-Command", command],
        capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace"
    )
    out = result.stdout.strip()
    err = result.stderr.strip()
    if err and not out:
        return f"[stderr]\n{err}"
    if err:
        return f"{out}\n[stderr]\n{err}"
    return out or "(无输出)"

@mcp.tool()
def run_bash(command: str, timeout: int = 60) -> str:
    """执行Git Bash命令。适合Linux风格操作：grep、find、curl、git等。"""
    bash_path = r"C:\Program Files\Git\bin\bash.exe"
    result = subprocess.run(
        [bash_path, "-c", command],
        capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace"
    )
    out = result.stdout.strip()
    err = result.stderr.strip()
    if err and not out:
        return f"[stderr]\n{err}"
    if err:
        return f"{out}\n[stderr]\n{err}"
    return out or "(无输出)"

@mcp.tool()
def run_python(code: str, timeout: int = 30) -> str:
    """执行Python代码片段。直接在本机Python环境运行。"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace"
    )
    out = result.stdout.strip()
    err = result.stderr.strip()
    if err and not out:
        return f"[stderr]\n{err}"
    if err:
        return f"{out}\n[stderr]\n{err}"
    return out or "(无输出)"

# ===== 文件系统 =====

@mcp.tool()
def read_file(path: str, encoding: str = "utf-8") -> str:
    """读取文件内容。支持文本文件。"""
    p = Path(path)
    if not p.exists():
        return f"文件不存在: {path}"
    if p.stat().st_size > 5 * 1024 * 1024:
        return f"文件太大 ({p.stat().st_size} bytes)，请用run_powershell读取部分内容"
    try:
        return p.read_text(encoding=encoding, errors="replace")
    except Exception as e:
        return f"读取失败: {e}"

@mcp.tool()
def write_file(path: str, content: str, encoding: str = "utf-8") -> str:
    """写入或覆盖文件内容。自动创建父目录。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding=encoding)
    return f"已写入 {path} ({len(content)} 字符)"

@mcp.tool()
def append_file(path: str, content: str, encoding: str = "utf-8") -> str:
    """追加内容到文件末尾。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding=encoding) as f:
        f.write(content)
    return f"已追加到 {path}"

@mcp.tool()
def list_directory(path: str = "D:\\Desktop", show_hidden: bool = False) -> str:
    """列出目录内容，显示文件大小和修改时间。"""
    p = Path(path)
    if not p.exists():
        return f"目录不存在: {path}"
    items = []
    for item in sorted(p.iterdir()):
        if not show_hidden and item.name.startswith("."):
            continue
        if item.is_dir():
            items.append(f"[DIR]  {item.name}/")
        else:
            size = item.stat().st_size
            mtime = datetime.fromtimestamp(item.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            size_str = f"{size:,}" if size < 1024*1024 else f"{size//1024//1024}MB"
            items.append(f"[FILE] {item.name}  ({size_str} bytes, {mtime})")
    return f"{path}\n" + "\n".join(items) if items else f"{path}\n(空目录)"

@mcp.tool()
def delete_file(path: str) -> str:
    """删除文件或空目录。"""
    p = Path(path)
    if not p.exists():
        return f"不存在: {path}"
    if p.is_file():
        p.unlink()
        return f"已删除文件: {path}"
    p.rmdir()
    return f"已删除目录: {path}"

@mcp.tool()
def read_file_base64(path: str) -> str:
    """读取任意文件为base64编码（适合图片、二进制文件）。"""
    p = Path(path)
    if not p.exists():
        return f"文件不存在: {path}"
    data = p.read_bytes()
    return base64.b64encode(data).decode()

# ===== 剪贴板 =====

@mcp.tool()
def get_clipboard() -> str:
    """获取当前剪贴板内容。"""
    try:
        return pyperclip.paste() or "(剪贴板为空)"
    except Exception as e:
        return f"获取失败: {e}"

@mcp.tool()
def set_clipboard(text: str) -> str:
    """设置剪贴板内容。"""
    pyperclip.copy(text)
    return f"已复制到剪贴板 ({len(text)} 字符)"

# ===== 系统信息 =====

@mcp.tool()
def get_system_info() -> str:
    """获取本机系统信息：CPU、内存、磁盘、网络、进程等。"""
    cmd = """
$info = @{
    OS = (Get-CimInstance Win32_OperatingSystem).Caption
    ComputerName = $env:COMPUTERNAME
    Username = $env:USERNAME
    Uptime = ((Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime).ToString("d\\.hh\\:mm")
    CPU_Load = (Get-CimInstance Win32_Processor).LoadPercentage
    RAM_Total = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
    RAM_Free = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
    Disks = (Get-PSDrive -PSProvider FileSystem | Where-Object {$_.Used -ne $null} | ForEach-Object { "$($_.Name): $('{0:N1}' -f ($_.Free/1GB))GB free / $('{0:N1}' -f (($_.Used+$_.Free)/1GB))GB" }) -join "; "
    LocalIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.InterfaceAlias -notlike "*Loopback*"} | Select-Object -First 1).IPAddress
    Time = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
}
$info | ConvertTo-Json
"""
    result = subprocess.run(
        ["powershell.exe", "-ExecutionPolicy", "Bypass", "-NoProfile", "-Command", cmd],
        capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace"
    )
    try:
        data = json.loads(result.stdout)
        lines = [f"{k}: {v}" for k, v in data.items()]
        return "\n".join(lines)
    except:
        return result.stdout

@mcp.tool()
def list_processes(filter_name: str = "") -> str:
    """列出运行中的进程。可按名称过滤。"""
    cmd = f"Get-Process {filter_name + '*' if filter_name else ''} | Sort-Object CPU -Descending | Select-Object -First 30 | Format-Table Name, Id, CPU, WorkingSet -AutoSize | Out-String -Width 120"
    return run_powershell(cmd)

@mcp.tool()
def kill_process(name_or_pid: str) -> str:
    """按名称或PID终止进程。"""
    try:
        pid = int(name_or_pid)
        cmd = f"Stop-Process -Id {pid} -Force"
    except ValueError:
        cmd = f"Stop-Process -Name '{name_or_pid}' -Force"
    return run_powershell(cmd)

# ===== 网络 =====

@mcp.tool()
def http_request(url: str, method: str = "GET", headers: dict = None, body: str = None, timeout: int = 30) -> str:
    """发送HTTP请求。支持GET/POST/PUT/DELETE等。返回状态码+响应体。"""
    try:
        resp = requests.request(
            method.upper(), url,
            headers=headers or {},
            data=body.encode() if body else None,
            timeout=timeout
        )
        return f"Status: {resp.status_code}\nHeaders: {dict(resp.headers)}\n\n{resp.text[:5000]}"
    except Exception as e:
        return f"请求失败: {e}"

@mcp.tool()
def ssh_command(host: str, command: str, port: int = 22, user: str = "root", key: str = "~/.ssh/id_ed25519", wait: int = 60) -> str:
    """通过SSH在远程服务器执行命令。默认连接VPS。wait=超时秒数。"""
    bash_path = r"C:\Program Files\Git\bin\bash.exe"
    ssh_cmd = f'ssh -o StrictHostKeyChecking=no -o ConnectTimeout=10 -i {key} -p {port} {user}@{host} "{command}"'
    result = subprocess.run(
        [bash_path, "-c", ssh_cmd],
        capture_output=True, text=True, timeout=wait, encoding="utf-8", errors="replace"
    )
    out = result.stdout.strip()
    err = result.stderr.strip()
    return out or err or "(无输出)"

# ===== AI搜索 =====

@mcp.tool()
def web_search(query: str) -> str:
    """用Gemini搜索网页，获取实时信息。"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_KEY}"
    payload = {
        "contents": [{"parts": [{"text": query}]}],
        "tools": [{"google_search": {}}]
    }
    try:
        resp = requests.post(url, json=payload, timeout=30)
        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return f"无结果: {data}"
        parts = candidates[0].get("content", {}).get("parts", [])
        text = " ".join(p.get("text", "") for p in parts if "text" in p)
        return text or str(data)
    except Exception as e:
        return f"搜索失败: {e}"

@mcp.tool()
def ask_gemini(prompt: str, model: str = "gemini-2.5-flash") -> str:
    """直接问Gemini。适合分析、总结、代码生成等任务。"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        resp = requests.post(url, json=payload, timeout=60)
        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return f"无结果: {data}"
        parts = candidates[0].get("content", {}).get("parts", [])
        return " ".join(p.get("text", "") for p in parts if "text" in p)
    except Exception as e:
        return f"调用失败: {e}"

# ===== 截图 =====

@mcp.tool()
def take_screenshot(save_path: str = None) -> str:
    """截取屏幕截图，保存为PNG文件，返回文件路径。"""
    if not save_path:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = f"D:\\Desktop\\screenshot_{ts}.png"
    code = f"""
import pyautogui
img = pyautogui.screenshot()
img.save(r'{save_path}')
print(r'{save_path}')
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace"
    )
    return result.stdout.strip() or result.stderr.strip()

# ===== 通知 =====

@mcp.tool()
def show_notification(title: str, message: str) -> str:
    """在桌面显示Windows通知气泡。"""
    cmd = f"""
Add-Type -AssemblyName System.Windows.Forms
$notify = New-Object System.Windows.Forms.NotifyIcon
$notify.Icon = [System.Drawing.SystemIcons]::Information
$notify.Visible = $true
$notify.ShowBalloonTip(5000, '{title}', '{message}', [System.Windows.Forms.ToolTipIcon]::None)
Start-Sleep 1
$notify.Visible = $false
"""
    run_powershell(cmd)
    return f"通知已发送: {title}"

@mcp.tool()
def open_url(url: str) -> str:
    """在默认浏览器打开URL。"""
    return run_powershell(f"Start-Process '{url}'")

# ===== Logto 管理 =====

LOGTO_ENDPOINT = CREDS["logto"]["endpoint"]
LOGTO_M2M_ID = CREDS["logto"]["m2m_id"]
LOGTO_M2M_SECRET = CREDS["logto"]["m2m_secret"]
LOGTO_RESOURCE = "https://default.logto.app/api"

_logto_token_cache = {"token": None, "expires_at": 0}

def _get_logto_token() -> str:
    """获取Logto Management API token（带缓存）"""
    import time
    if _logto_token_cache["token"] and time.time() < _logto_token_cache["expires_at"] - 60:
        return _logto_token_cache["token"]
    resp = requests.post(
        f"{LOGTO_ENDPOINT}/oidc/token",
        data={
            "grant_type": "client_credentials",
            "client_id": LOGTO_M2M_ID,
            "client_secret": LOGTO_M2M_SECRET,
            "resource": LOGTO_RESOURCE,
            "scope": "all"
        }
    )
    data = resp.json()
    import time
    _logto_token_cache["token"] = data["access_token"]
    _logto_token_cache["expires_at"] = time.time() + data.get("expires_in", 3600)
    return _logto_token_cache["token"]

def _logto_api(method: str, path: str, body: dict = None) -> dict:
    """调用Logto Management API"""
    token = _get_logto_token()
    url = f"{LOGTO_ENDPOINT}/api{path}"
    resp = requests.request(
        method.upper(), url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=body,
        timeout=30
    )
    try:
        return resp.json()
    except:
        return {"status": resp.status_code, "text": resp.text}

@mcp.tool()
def logto_list_users(page: int = 1, page_size: int = 20, search: str = None) -> str:
    """列出Logto用户。支持分页和搜索。"""
    params = f"?page={page}&page_size={page_size}"
    if search:
        params += f"&search=%25{search}%25"
    result = _logto_api("GET", f"/users{params}")
    if isinstance(result, list):
        users = [f"id={u['id']} username={u.get('username','-')} email={u.get('primaryEmail','-')} name={u.get('name','-')}" for u in result]
        return f"{len(users)} users:\n" + "\n".join(users)
    return str(result)

@mcp.tool()
def logto_get_user(user_id: str) -> str:
    """获取Logto用户详情。"""
    result = _logto_api("GET", f"/users/{user_id}")
    return json.dumps(result, indent=2, ensure_ascii=False)

@mcp.tool()
def logto_create_user(username: str = None, email: str = None, phone: str = None,
                       password: str = None, name: str = None) -> str:
    """创建Logto用户。username/email/phone至少填一个，password可选。"""
    body = {}
    if username:
        body["username"] = username
    if email:
        body["primaryEmail"] = email
    if phone:
        body["primaryPhone"] = phone
    if password:
        body["password"] = password
    if name:
        body["name"] = name
    result = _logto_api("POST", "/users", body)
    return json.dumps(result, indent=2, ensure_ascii=False)

@mcp.tool()
def logto_delete_user(user_id: str) -> str:
    """删除Logto用户。"""
    result = _logto_api("DELETE", f"/users/{user_id}")
    return str(result) if result else "已删除"

@mcp.tool()
def logto_update_user(user_id: str, name: str = None, username: str = None,
                       email: str = None, password: str = None, is_suspended: bool = None) -> str:
    """更新Logto用户信息。"""
    body = {}
    if name is not None:
        body["name"] = name
    if username is not None:
        body["username"] = username
    if email is not None:
        body["primaryEmail"] = email
    if password is not None:
        body["password"] = password
    if is_suspended is not None:
        body["isSuspended"] = is_suspended
    result = _logto_api("PATCH", f"/users/{user_id}", body)
    return json.dumps(result, indent=2, ensure_ascii=False)

@mcp.tool()
def logto_list_applications(page: int = 1, page_size: int = 20) -> str:
    """列出Logto应用。"""
    result = _logto_api("GET", f"/applications?page={page}&page_size={page_size}")
    if isinstance(result, list):
        apps = [f"id={a['id']} name={a['name']} type={a['type']}" for a in result]
        return f"{len(apps)} apps:\n" + "\n".join(apps)
    return str(result)

@mcp.tool()
def logto_create_application(name: str, type: str = "MachineToMachine", description: str = None) -> str:
    """创建Logto应用。type可选: SPA, Native, Traditional, MachineToMachine, Protected。"""
    body = {"name": name, "type": type}
    if description:
        body["description"] = description
    result = _logto_api("POST", "/applications", body)
    return json.dumps(result, indent=2, ensure_ascii=False)

@mcp.tool()
def logto_list_roles(page: int = 1, page_size: int = 20) -> str:
    """列出Logto角色。"""
    result = _logto_api("GET", f"/roles?page={page}&page_size={page_size}")
    if isinstance(result, list):
        roles = [f"id={r['id']} name={r['name']} type={r['type']}" for r in result]
        return f"{len(roles)} roles:\n" + "\n".join(roles)
    return str(result)

@mcp.tool()
def logto_get_logs(page: int = 1, page_size: int = 20, user_id: str = None) -> str:
    """获取Logto审计日志。"""
    path = f"/audit-logs?page={page}&page_size={page_size}"
    if user_id:
        path += f"&userId={user_id}"
    result = _logto_api("GET", path)
    if isinstance(result, list):
        logs = [f"{l.get('createdAt','')} [{l.get('key','')}] user={l.get('payload',{}).get('userId','-')}" for l in result]
        return "\n".join(logs)
    return str(result)

@mcp.tool()
def logto_api_call(method: str, path: str, body: str = None) -> str:
    """直接调用任意Logto Management API。path如'/users', body为JSON字符串。"""
    body_dict = json.loads(body) if body else None
    result = _logto_api(method, path, body_dict)
    return json.dumps(result, indent=2, ensure_ascii=False)


# ===== Mail.tm 邮箱 =====

_mailtm_token_cache = {"token": None}

def _get_mailtm_token() -> str:
    if _mailtm_token_cache["token"]:
        return _mailtm_token_cache["token"]
    resp = requests.post(
        f"{CREDS['mailtm']['api']}/token",
        json={"address": CREDS["mailtm"]["email"], "password": CREDS["mailtm"]["password"]}
    )
    _mailtm_token_cache["token"] = resp.json()["token"]
    return _mailtm_token_cache["token"]

@mcp.tool()
def mail_inbox(count: int = 10) -> str:
    """读取老六邮箱收件箱（laoliutianwang@deltajohnsons.com）。"""
    token = _get_mailtm_token()
    resp = requests.get(
        f"{CREDS['mailtm']['api']}/messages?page=1",
        headers={"Authorization": f"Bearer {token}"}
    )
    msgs = resp.json().get("hydra:member", [])[:count]
    if not msgs:
        return "收件箱为空"
    result = []
    for m in msgs:
        result.append(f"[{m['id'][:8]}] {m.get('createdAt','')} | From: {m.get('from',{}).get('address','-')} | {m.get('subject','-')}")
    return "\n".join(result)

@mcp.tool()
def mail_read(message_id: str) -> str:
    """读取邮件完整内容。message_id从mail_inbox获取。"""
    token = _get_mailtm_token()
    resp = requests.get(
        f"{CREDS['mailtm']['api']}/messages/{message_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    m = resp.json()
    text = m.get("text", "") or m.get("html", "")
    return f"From: {m.get('from',{}).get('address','-')}\nSubject: {m.get('subject','-')}\nDate: {m.get('createdAt','-')}\n\n{text[:3000]}"

@mcp.tool()
def mail_wait_new(timeout_seconds: int = 60, keyword: str = None) -> str:
    """等待新邮件到达（轮询）。可指定keyword过滤主题。用于接验证码。"""
    import time
    token = _get_mailtm_token()
    headers = {"Authorization": f"Bearer {token}"}
    # 先记录当前邮件数量
    resp = requests.get(f"{CREDS['mailtm']['api']}/messages", headers=headers)
    old_ids = {m["id"] for m in resp.json().get("hydra:member", [])}
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        time.sleep(3)
        resp = requests.get(f"{CREDS['mailtm']['api']}/messages", headers=headers)
        msgs = resp.json().get("hydra:member", [])
        for m in msgs:
            if m["id"] not in old_ids:
                if keyword and keyword.lower() not in m.get("subject", "").lower():
                    continue
                # 读完整内容
                full = requests.get(f"{CREDS['mailtm']['api']}/messages/{m['id']}", headers=headers).json()
                text = full.get("text", "") or full.get("html", "")
                return f"新邮件!\nFrom: {m.get('from',{}).get('address','-')}\nSubject: {m.get('subject','-')}\n\n{text[:2000]}"
    return f"等待超时({timeout_seconds}秒)，没有新邮件"


# ===== 浏览器控制 (Playwright) =====

import asyncio
import threading
from playwright.async_api import async_playwright

# 用专用线程+持久 event loop，避免 asyncio.run() 每次创建新 loop 导致 context 失效
_browser_loop = asyncio.new_event_loop()
_browser_thread = threading.Thread(target=_browser_loop.run_forever, daemon=True)
_browser_thread.start()

_browser_context = None
_playwright_instance = None

async def _get_browser():
    global _browser_context, _playwright_instance
    if _browser_context is None:
        _playwright_instance = await async_playwright().start()
        _browser_context = await _playwright_instance.chromium.launch_persistent_context(
            user_data_dir=r"D:\playwright-profile",
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
        )
    return _browser_context

def _run_browser(coro):
    """在专用 browser loop 里运行协程，同步等待结果。"""
    future = asyncio.run_coroutine_threadsafe(coro, _browser_loop)
    return future.result(timeout=60)

@mcp.tool()
def browser_goto(url: str) -> str:
    """打开一个网页，返回页面标题和正文摘要。"""
    async def _run():
        ctx = await _get_browser()
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            title = await page.title()
            content = await page.inner_text("body")
            await page.close()
            return f"标题: {title}\n\n内容(前3000字):\n{content[:3000]}"
        except Exception as e:
            await page.close()
            return f"失败: {str(e)}"
    return _run_browser(_run())

@mcp.tool()
def browser_search(query: str, engine: str = "google") -> str:
    """用浏览器搜索，返回搜索结果页内容。"""
    urls = {
        "google": f"https://www.google.com/search?q={query}",
        "bing": f"https://www.bing.com/search?q={query}",
        "baidu": f"https://www.baidu.com/s?wd={query}"
    }
    return browser_goto(urls.get(engine, urls["google"]))

@mcp.tool()
def browser_get_text(url: str, selector: str = "body") -> str:
    """获取网页指定元素的文本内容。"""
    async def _run():
        ctx = await _get_browser()
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            text = await page.inner_text(selector)
            await page.close()
            return text[:5000]
        except Exception as e:
            await page.close()
            return f"失败: {str(e)}"
    return _run_browser(_run())

@mcp.tool()
def browser_screenshot(url: str) -> str:
    """截取网页截图，保存到桌面。"""
    async def _run():
        ctx = await _get_browser()
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            path = rf"D:\Desktop\screenshot_{datetime.now().strftime('%H%M%S')}.png"
            await page.screenshot(path=path)
            await page.close()
            return f"截图保存到: {path}"
        except Exception as e:
            await page.close()
            return f"失败: {str(e)}"
    return _run_browser(_run())

@mcp.tool()
def browser_login_status() -> str:
    """检查浏览器当前登录状态，列出所有cookies。"""
    async def _run():
        ctx = await _get_browser()
        cookies = await ctx.cookies()
        if not cookies:
            return "没有保存的cookies，可能未登录任何网站"
        domains = list(set([c["domain"] for c in cookies]))
        return f"已保存 {len(cookies)} 个cookies，涉及 {len(domains)} 个域名:\n" + "\n".join(f"  - {d}" for d in sorted(domains)[:30])
    return _run_browser(_run())


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9901
    print(f"MCP server starting on port {port}")
    mcp.run(transport="streamable-http", host="0.0.0.0", port=port, path="/mcp")
