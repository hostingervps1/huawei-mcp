#!/usr/bin/env python3
"""
Table Agent — 最强真人表格操作
= eye.py 核心 + 人类化鼠标/键盘 + 表格专用动作集 + 操作验证

用法：
  python table_agent.py do "打开Google Sheets填入数据XXX"
  python table_agent.py do "在当前Excel表格第3行填写销售数据"
"""

import pyautogui
import pyperclip
import base64
import json
import math
import random
import time
import sys
import os
import re
import requests
from io import BytesIO
from PIL import Image

# ─────────────────────────── 配置 ───────────────────────────
GEMINI_KEYS = [
    "AIzaSyA_Pc-3y97T5IExwQPZ6SNAMhyTd7FY19o",
    "AIzaSyCv_CA3WFQc6zFCGZH-B74hGU3acDJWINw",
]
GEMINI_VISION_MODEL = "gemini-2.5-flash"
OPENROUTER_KEY = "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"
QWEN_MODEL = "qwen/qwen-vl-max"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

SCREENSHOT_DIR = "D:/Desktop/screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0  # 自己控制延迟，不让 pyautogui 加默认停顿


# ─────────────────────────── 人类化鼠标 ───────────────────────────

def _bezier(p0, p1, p2, t):
    """二次贝塞尔曲线插值"""
    x = (1-t)**2 * p0[0] + 2*(1-t)*t * p1[0] + t**2 * p2[0]
    y = (1-t)**2 * p0[1] + 2*(1-t)*t * p1[1] + t**2 * p2[1]
    return int(x), int(y)


def human_move(x, y, duration=None):
    """人类化鼠标移动：贝塞尔曲线 + 随机控制点 + 随机速度"""
    cx, cy = pyautogui.position()
    dist = math.hypot(x - cx, y - cy)

    if dist < 5:
        pyautogui.moveTo(x, y)
        return

    if duration is None:
        # 距离越远越慢，加随机抖动
        duration = random.uniform(0.3, 0.7) + dist * 0.0005

    # 随机控制点（偏移量与距离成比例）
    offset = dist * random.uniform(0.1, 0.3)
    ctrl_x = (cx + x) / 2 + random.uniform(-offset, offset)
    ctrl_y = (cy + y) / 2 + random.uniform(-offset, offset)

    steps = max(20, int(dist / 5))
    for i in range(steps + 1):
        t = i / steps
        # 加 ease-in-out
        t_eased = t * t * (3 - 2 * t)
        px, py = _bezier((cx, cy), (ctrl_x, ctrl_y), (x, y), t_eased)
        pyautogui.moveTo(px, py, _pause=False)
        time.sleep(duration / steps)


def human_click(x, y, button='left', double=False):
    """人类化点击：移动 → 随机停顿 → 点击"""
    human_move(x, y)
    time.sleep(random.uniform(0.05, 0.15))  # 悬停一下

    if double:
        pyautogui.doubleClick(x, y, _pause=False)
    else:
        pyautogui.click(x, y, button=button, _pause=False)

    time.sleep(random.uniform(0.08, 0.2))  # 点完停顿


def human_type(text, is_chinese=False):
    """人类化输入：随机打字间隔，偶尔停顿（模拟思考）"""
    if is_chinese:
        # 中文走剪贴板
        pyperclip.copy(text)
        time.sleep(0.1)
        pyautogui.hotkey('ctrl', 'v', _pause=False)
        time.sleep(random.uniform(0.1, 0.25))
        return

    for i, char in enumerate(text):
        pyautogui.typewrite(char, interval=0, _pause=False)
        # 随机打字间隔
        delay = random.uniform(0.04, 0.14)
        # 偶尔有思考停顿（长文本中）
        if len(text) > 10 and random.random() < 0.05:
            delay += random.uniform(0.3, 0.8)
        time.sleep(delay)


def human_hotkey(*keys):
    """人类化快捷键"""
    time.sleep(random.uniform(0.05, 0.1))
    pyautogui.hotkey(*keys, _pause=False)
    time.sleep(random.uniform(0.08, 0.18))


# ─────────────────────────── System Prompt ───────────────────────────

TABLE_SYSTEM_PROMPT = """你是一个专业的 Windows 浏览器表格操作 Agent。你能看到屏幕截图，像真人一样操作鼠标键盘。

你专门处理在线表格（Google Sheets、Excel Online、飞书表格、钉钉文档等）。

你的动作集（返回 JSON，一次只返回一个）：

【鼠标】
- {"action": "click", "x": 100, "y": 200}                    左键点击
- {"action": "double_click", "x": 100, "y": 200}             双击（进入编辑模式）
- {"action": "right_click", "x": 100, "y": 200}              右键菜单
- {"action": "scroll", "x": 500, "y": 400, "amount": -3}     在坐标处滚动

【键盘输入】
- {"action": "type", "text": "hello 123"}                     输入英文/数字
- {"action": "type_cn", "text": "中文内容"}                   输入中文
- {"action": "press", "key": "enter"}                         按单键（enter/tab/escape/f2/delete/backspace）
- {"action": "hotkey", "keys": ["ctrl", "c"]}                 快捷键

【表格专用】
- {"action": "cell_enter"}                                    确认当前单元格（Enter 下移）
- {"action": "cell_tab"}                                      Tab 跳右侧单元格
- {"action": "cell_clear"}                                    清空当前单元格内容（Delete键）
- {"action": "cell_edit"}                                     进入单元格编辑模式（F2）
- {"action": "cell_confirm"}                                   Ctrl+Enter 确认不移动
- {"action": "nav", "direction": "up|down|left|right"}        方向键移动

【流程控制】
- {"action": "wait", "seconds": 1.5}                          等待
- {"action": "done", "message": "完成说明"}                   任务完成
- {"action": "failed", "reason": "失败原因"}                  任务失败

表格操作铁律：
1. 点击单元格前先确认单元格坐标，精确到像素
2. 双击或F2才能编辑已有内容，单击只是选中
3. 输入完成后用 Tab（右移）或 Enter（下移）或 Ctrl+Enter（不移动）确认
4. 输入中文前确保输入法是中文模式，不确定就用 type_cn
5. 输入前先用 cell_clear 清空，避免追加在旧内容后面
6. 屏幕截图已缩放，坐标以截图中的像素为准
7. 看到加载动画时 wait，不要急着操作

只返回 JSON，不要任何额外文字。"""


# ─────────────────────────── 视觉 API ───────────────────────────

def _ask_gemini(b64_image, task, history=None, key_idx=0):
    key = GEMINI_KEYS[key_idx % len(GEMINI_KEYS)]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_VISION_MODEL}:generateContent?key={key}"

    hist_text = ""
    if history:
        for h in history[-8:]:
            role = "AI" if h["role"] == "assistant" else "User"
            c = h["content"] if isinstance(h["content"], str) else str(h["content"])[:300]
            hist_text += f"{role}: {c}\n"

    prompt = f"{TABLE_SYSTEM_PROMPT}\n\n{hist_text}\n任务：{task}\n\n分析当前屏幕，返回下一步操作的JSON："

    payload = {
        "contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/png", "data": b64_image}}
        ]}],
        "generationConfig": {"temperature": 0.05, "maxOutputTokens": 300}
    }
    try:
        resp = requests.post(url, json=payload, timeout=60)
        if resp.status_code == 200:
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif resp.status_code in (429, 503) and key_idx + 1 < len(GEMINI_KEYS):
            return _ask_gemini(b64_image, task, history, key_idx + 1)
        print(f"Gemini {resp.status_code}, fallback to Qwen...")
        return _ask_qwen(b64_image, task, history)
    except Exception as e:
        print(f"Gemini error: {e}, fallback to Qwen...")
        return _ask_qwen(b64_image, task, history)


def _ask_qwen(b64_image, task, history=None):
    messages = [{"role": "system", "content": TABLE_SYSTEM_PROMPT}]
    if history:
        messages.extend(history[-8:])
    messages.append({"role": "user", "content": [
        {"type": "text", "text": f"任务：{task}\n分析截图，返回下一步JSON："},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_image}"}}
    ]})
    payload = {"model": QWEN_MODEL, "messages": messages, "temperature": 0.05, "max_tokens": 300}
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://tianwang.local",
        "X-Title": "Table Agent"
    }
    resp = requests.post(OPENROUTER_URL, json=payload, headers=headers, timeout=60)
    if resp.status_code == 200:
        return resp.json()["choices"][0]["message"]["content"]
    return f'{{"action": "failed", "reason": "API {resp.status_code}"}}'


# ─────────────────────────── 截图 ───────────────────────────

def screenshot():
    img = pyautogui.screenshot()
    ts = time.strftime("%Y%m%d_%H%M%S")
    path = f"{SCREENSHOT_DIR}/table_{ts}.png"
    img.save(path)
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return b64, path


# ─────────────────────────── JSON 解析 ───────────────────────────

def parse_action(raw):
    try:
        # 去掉 markdown 代码块
        if "```" in raw:
            raw = raw.split("```")[1].replace("json", "").strip()
        raw = raw.strip()
        # 找第一个 {
        start = raw.find("{")
        if start < 0:
            return None
        raw = raw[start:]
        # 找最后一个匹配的 }
        end = raw.rfind("}")
        if end < 0:
            return None
        raw = raw[:end+1]

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # 修复常见格式问题
            fixed = re.sub(r'("x"\s*:\s*\d+)\s*,\s*(\d+)', r'\1, "y": \2', raw)
            opens = fixed.count('{') - fixed.count('}')
            if opens > 0:
                fixed += '}' * opens
            return json.loads(fixed)
    except Exception as e:
        print(f"  [parse error] {e} | raw: {raw[:100]}")
        return None


# ─────────────────────────── 动作执行 ───────────────────────────

def execute(data):
    """执行一个动作，返回 (status, message)
    status: True=继续, "DONE"=完成, "FAILED"=失败
    """
    act = data.get("action", "")

    if act == "click":
        human_click(data["x"], data["y"])
        return True, f"click ({data['x']}, {data['y']})"

    elif act == "double_click":
        human_click(data["x"], data["y"], double=True)
        return True, f"double_click ({data['x']}, {data['y']})"

    elif act == "right_click":
        human_click(data["x"], data["y"], button='right')
        return True, f"right_click ({data['x']}, {data['y']})"

    elif act == "scroll":
        x = data.get("x", None)
        y = data.get("y", None)
        amount = data.get("amount", -3)
        if x and y:
            pyautogui.moveTo(x, y, _pause=False)
            time.sleep(0.1)
        pyautogui.scroll(amount, _pause=False)
        time.sleep(random.uniform(0.2, 0.4))
        return True, f"scroll {amount}"

    elif act == "type":
        human_type(data["text"], is_chinese=False)
        return True, f"type: {data['text'][:50]}"

    elif act == "type_cn":
        human_type(data["text"], is_chinese=True)
        return True, f"type_cn: {data['text'][:50]}"

    elif act == "press":
        key = data.get("key", "enter")
        time.sleep(random.uniform(0.05, 0.12))
        pyautogui.press(key, _pause=False)
        time.sleep(random.uniform(0.1, 0.2))
        return True, f"press {key}"

    elif act == "hotkey":
        keys = data.get("keys", [])
        if isinstance(keys, str):
            keys = keys.split("+")
        human_hotkey(*keys)
        return True, f"hotkey {'+'.join(keys)}"

    # ── 表格专用 ──
    elif act == "cell_enter":
        human_hotkey("enter")
        return True, "cell_enter (Enter)"

    elif act == "cell_tab":
        human_hotkey("tab")
        return True, "cell_tab (Tab)"

    elif act == "cell_clear":
        time.sleep(random.uniform(0.05, 0.1))
        pyautogui.press("delete", _pause=False)
        time.sleep(random.uniform(0.1, 0.2))
        return True, "cell_clear (Delete)"

    elif act == "cell_edit":
        time.sleep(random.uniform(0.05, 0.1))
        pyautogui.press("f2", _pause=False)
        time.sleep(random.uniform(0.15, 0.3))
        return True, "cell_edit (F2)"

    elif act == "cell_confirm":
        human_hotkey("ctrl", "enter")
        return True, "cell_confirm (Ctrl+Enter)"

    elif act == "nav":
        direction = data.get("direction", "down")
        key_map = {"up": "up", "down": "down", "left": "left", "right": "right"}
        k = key_map.get(direction, "down")
        pyautogui.press(k, _pause=False)
        time.sleep(random.uniform(0.08, 0.18))
        return True, f"nav {direction}"

    elif act == "wait":
        secs = data.get("seconds", 1.5)
        time.sleep(secs)
        return True, f"wait {secs}s"

    elif act == "done":
        return "DONE", data.get("message", "完成")

    elif act == "failed":
        return "FAILED", data.get("reason", "未知失败")

    else:
        return False, f"unknown action: {act}"


# ─────────────────────────── 主循环 ───────────────────────────

def run(task, max_steps=50):
    print(f"\n{'='*60}")
    print(f"  Table Agent 启动")
    print(f"  任务: {task}")
    print(f"{'='*60}\n")

    history = []
    consecutive_fails = 0

    for step in range(max_steps):
        print(f"── Step {step+1} ──")

        # 截图
        b64, path = screenshot()
        print(f"  截图: {path}")

        # 问模型
        raw = _ask_gemini(b64, task, history)
        print(f"  模型: {raw[:150]}")

        # 解析
        data = parse_action(raw)
        if data is None:
            consecutive_fails += 1
            print(f"  [ERROR] JSON解析失败，连续第{consecutive_fails}次")
            history.append({"role": "assistant", "content": raw})
            history.append({"role": "user", "content": "JSON解析失败，请只返回合法JSON，不要其他内容。"})
            if consecutive_fails >= 3:
                print("  [ABORT] 连续3次JSON解析失败，终止")
                return False, "连续3次JSON解析失败"
            continue

        consecutive_fails = 0
        history.append({"role": "assistant", "content": raw})

        # 执行
        status, msg = execute(data)
        print(f"  执行: {msg}")

        if status == "DONE":
            print(f"\n{'='*60}")
            print(f"  完成: {msg}")
            print(f"{'='*60}\n")
            return True, msg

        elif status == "FAILED":
            print(f"\n{'='*60}")
            print(f"  失败: {msg}")
            print(f"{'='*60}\n")
            return False, msg

        history.append({"role": "user", "content": f"已执行: {msg}。继续下一步。"})

        # UI更新等待（随机，更像真人）
        time.sleep(random.uniform(0.5, 1.2))

    return False, f"达到最大步数 {max_steps}"


# ─────────────────────────── CLI ───────────────────────────

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding='utf-8')

    if len(sys.argv) < 2:
        print("Table Agent — 真人表格操作")
        print()
        print('  python table_agent.py do "在Google Sheets A1填入标题"')
        print('  python table_agent.py do "打开飞书表格填写本周日报"')
        print('  python table_agent.py shot    仅截图')
        sys.exit(0)

    cmd = sys.argv[1]
    if cmd == "do":
        task = " ".join(sys.argv[2:])
        success, msg = run(task)
        sys.exit(0 if success else 1)
    elif cmd == "shot":
        _, path = screenshot()
        print(f"截图: {path}")
