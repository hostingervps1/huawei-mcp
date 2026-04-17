#!/usr/bin/env python3
"""
Eye Agent v2.0 - 自主视觉操作 Agent（人类化升级版）
Gemini Vision（主力）+ 千问 VL Max（备用）看屏幕 + 人类化操作

铁律：
1. 真实鼠标点击，不用自动化脚本登录
2. 动作原子化：screenshot/click/type/scroll/wait
3. 每步Diff验证，diff≈0就停
4. 一次失败就停，分析根因
5. 先研究后执行，不烧冤枉钱
"""

import pyautogui
import pyperclip
import base64
import json
import time
import sys
import os
import math
import random
import requests
from io import BytesIO
from PIL import Image, ImageChops

# ─── 模型配置 ───────────────────────────────────────────────
GEMINI_KEYS = [
    "AIzaSyA_Pc-3y97T5IExwQPZ6SNAMhyTd7FY19o",
    "AIzaSyCv_CA3WFQc6zFCGZH-B74hGU3acDJWINw",
]
GEMINI_VISION_MODEL = "gemini-2.5-flash"
OPENROUTER_KEY = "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"
QWEN_MODEL = "qwen/qwen-vl-max"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05  # 降低内置PAUSE，由人类化函数控制节奏

SCREENSHOT_DIR = "D:/Desktop/screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# ─── 人类化操作模块 ─────────────────────────────────────────

def _bezier(p0, p1, p2, t):
    """二次贝塞尔曲线插值"""
    return (
        (1-t)**2 * p0[0] + 2*(1-t)*t * p1[0] + t**2 * p2[0],
        (1-t)**2 * p0[1] + 2*(1-t)*t * p1[1] + t**2 * p2[1],
    )

def _ease_in_out(t):
    """缓动函数：模拟加速→匀速→减速"""
    return 0.5 * (1 - math.cos(math.pi * t))

def human_move(target_x, target_y):
    """
    人类化鼠标移动：贝塞尔曲线 + ease-in-out速度 + 微抖动
    """
    sx, sy = pyautogui.position()
    ex, ey = int(target_x), int(target_y)

    dist = math.hypot(ex - sx, ey - sy)
    if dist < 5:
        return  # 太近了直接不动

    # 随机控制点（产生弧线）
    mid_x = (sx + ex) / 2 + random.uniform(-dist*0.3, dist*0.3)
    mid_y = (sy + ey) / 2 + random.uniform(-dist*0.3, dist*0.3)
    p0, p1, p2 = (sx, sy), (mid_x, mid_y), (ex, ey)

    # 步数 & 总时长随距离变化
    steps = max(30, int(dist / 8))
    total_dur = random.uniform(0.4 + dist/3000, 0.9 + dist/1500)

    prev_eased = 0.0
    for i in range(steps):
        t = i / (steps - 1)
        eased = _ease_in_out(t)
        seg_dur = (eased - prev_eased) * total_dur
        prev_eased = eased

        x, y = _bezier(p0, p1, p2, t)
        # 微抖动（±1px）
        x += random.randint(-1, 1)
        y += random.randint(-1, 1)
        pyautogui.moveTo(int(x), int(y), duration=0)
        if seg_dur > 0.001:
            time.sleep(seg_dur)

    # 最终精确落点（±3px自然偏差）
    pyautogui.moveTo(
        ex + random.randint(-3, 3),
        ey + random.randint(-3, 3),
        duration=0
    )
    time.sleep(random.uniform(0.05, 0.12))


def human_click(x, y, button='left', double=False):
    """
    人类化点击：先移动 → mouseDown随机按住 → mouseUp → 点后停顿
    """
    human_move(x, y)
    time.sleep(random.uniform(0.05, 0.15))  # 到位后停一下再按

    if double:
        pyautogui.doubleClick(x, y)
        time.sleep(random.uniform(0.1, 0.25))
        return

    pyautogui.mouseDown(button=button)
    time.sleep(random.uniform(0.05, 0.15))  # 按住时长
    pyautogui.mouseUp(button=button)
    time.sleep(random.uniform(0.08, 0.25))  # 点后停顿


def human_type(text):
    """
    人类化英文打字：随机间隔 + 大写走Shift + 5%概率打错→退格→重输
    """
    for ch in text:
        # 大写字母：按住Shift
        if ch.isupper() and ch.isalpha():
            pyautogui.keyDown('shift')
            time.sleep(random.uniform(0.03, 0.08))
            pyautogui.press(ch.lower())
            time.sleep(random.uniform(0.03, 0.07))
            pyautogui.keyUp('shift')
        else:
            # 偶尔打错一个字符再退格
            if random.random() < 0.04 and ch.isalpha():
                wrong = random.choice('qwertyuiopasdfghjklzxcvbnm')
                pyautogui.press(wrong)
                time.sleep(random.uniform(0.1, 0.22))
                pyautogui.press('backspace')
                time.sleep(random.uniform(0.07, 0.15))
            pyautogui.press(ch)

        time.sleep(random.uniform(0.06, 0.18))


def human_scroll(amount):
    """人类化滚动：分段滚动，模拟真实滑轮"""
    clicks = abs(amount)
    direction = 1 if amount > 0 else -1
    for _ in range(clicks):
        pyautogui.scroll(direction)
        time.sleep(random.uniform(0.04, 0.12))


# ─── Diff 验证（SOP v1.0）────────────────────────────────────

_last_screenshot = None

def _diff_score(img1_b64, img2_b64):
    """计算两张截图的差异分（0=完全相同）"""
    def decode(b64):
        return Image.open(BytesIO(base64.b64decode(b64))).convert("RGB")
    try:
        diff = ImageChops.difference(decode(img1_b64), decode(img2_b64))
        pixels = list(diff.getdata())
        return sum(max(p) for p in pixels) / len(pixels)
    except Exception:
        return 999


def take_screenshot():
    img = pyautogui.screenshot()
    ts = time.strftime("%Y%m%d_%H%M%S")
    path = f"{SCREENSHOT_DIR}/screen_{ts}.png"
    img.save(path)
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return b64, path, img.size


# ─── 视觉模型调用 ─────────────────────────────────────────────

SYSTEM_PROMPT = """你是一个 Windows 电脑视觉操作 Agent。你能看到屏幕截图，能操作鼠标和键盘。

你的能力（通过 JSON action 执行）：
- click(x, y) — 左键点击
- double_click(x, y) — 双击
- right_click(x, y) — 右键
- type(text) — 输入英文/数字（会模拟人类打字节奏）
- type_chinese(text) — 输入中文（通过剪贴板）
- hotkey(keys) — 快捷键，如 {"action":"hotkey","keys":["ctrl","a"]}
- scroll(amount) — 滚动，正数向上，负数向下
- wait(seconds) — 等待
- done(message) — 任务完成，报告结果
- failed(reason) — 任务失败，说明原因

每次你会收到当前屏幕截图。你需要：
1. 分析屏幕内容
2. 决定下一步操作
3. 只返回 JSON，不要其他文字

规则：
- 一次只返回一个 action
- 坐标必须精确到像素
- 只返回 JSON，不要返回其他文字
- 如果需要等页面加载，用 wait
- 遇到验证码或无法继续，用 failed 报告
"""


def ask_agent_gemini(b64_image, task, history=None, key_idx=0):
    key = GEMINI_KEYS[key_idx % len(GEMINI_KEYS)]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_VISION_MODEL}:generateContent?key={key}"

    hist_text = ""
    if history:
        for h in history[-6:]:
            role = "AI" if h["role"] == "assistant" else "User"
            content = h["content"] if isinstance(h["content"], str) else str(h["content"])[:200]
            hist_text += f"{role}: {content}\n"

    prompt = f"{SYSTEM_PROMPT}\n\n{hist_text}任务：{task}\n\n当前屏幕截图如下，分析后返回下一步操作的 JSON。只返回JSON。"
    payload = {
        "contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "image/png", "data": b64_image}}
        ]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 500}
    }
    try:
        resp = requests.post(url, json=payload, timeout=60)
        if resp.status_code == 200:
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif resp.status_code in (429, 503) and key_idx + 1 < len(GEMINI_KEYS):
            return ask_agent_gemini(b64_image, task, history, key_idx + 1)
        print(f"Gemini error {resp.status_code}, falling back to Qwen...")
        return ask_agent_qwen(b64_image, task, history)
    except Exception as e:
        print(f"Gemini exception: {e}, falling back to Qwen...")
        return ask_agent_qwen(b64_image, task, history)


def ask_agent_qwen(b64_image, task, history=None):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history[-6:])
    messages.append({
        "role": "user",
        "content": [
            {"type": "text", "text": f"任务：{task}\n\n这是当前屏幕截图。分析后返回下一步操作的 JSON。"},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64_image}"}}
        ]
    })
    payload = {"model": QWEN_MODEL, "messages": messages, "temperature": 0.1, "max_tokens": 500}
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://tianwang.local",
        "X-Title": "Eye Agent"
    }
    resp = requests.post(OPENROUTER_URL, json=payload, headers=headers, timeout=60)
    if resp.status_code == 200:
        return resp.json()["choices"][0]["message"]["content"]
    return f'{{"action": "failed", "reason": "API Error {resp.status_code}: {resp.text[:200]}"}}'


def ask_agent(b64_image, task, history=None):
    return ask_agent_gemini(b64_image, task, history)


# ─── 动作执行器（人类化版）───────────────────────────────────

def execute_action(action_json):
    global _last_screenshot

    # 解析 JSON
    try:
        if "```" in action_json:
            action_json = action_json.split("```")[1].replace("json", "").strip()
        action_json = action_json.strip()
        if not action_json.startswith("{"):
            start = action_json.find("{")
            if start >= 0:
                action_json = action_json[start:]
        end = action_json.rfind("}")
        if end >= 0:
            action_json = action_json[:end+1]
        try:
            data = json.loads(action_json)
        except json.JSONDecodeError:
            import re
            fixed = re.sub(r'("x"\s*:\s*\d+)\s*,\s*(\d+)', r'\1, "y": \2', action_json)
            open_count = fixed.count('{') - fixed.count('}')
            if open_count > 0:
                fixed += '}' * open_count
            data = json.loads(fixed)
    except Exception as e:
        return False, f"JSON parse failed: {action_json[:200]}"

    act = data.get("action", "")

    # 动作前截图（用于Diff验证）
    before_b64 = None
    needs_diff = act in ("click", "double_click", "right_click", "type", "type_chinese", "hotkey", "scroll")
    if needs_diff:
        before_b64, _, _ = take_screenshot()

    # ─── 执行动作（全部人类化）───
    if act == "click":
        human_click(data["x"], data["y"])
        msg = f"Clicked ({data['x']}, {data['y']})"

    elif act == "double_click":
        human_click(data["x"], data["y"], double=True)
        msg = f"Double-clicked ({data['x']}, {data['y']})"

    elif act == "right_click":
        human_click(data["x"], data["y"], button='right')
        msg = f"Right-clicked ({data['x']}, {data['y']})"

    elif act == "type":
        human_type(data["text"])
        msg = f"Typed: {data['text']}"

    elif act == "type_chinese":
        pyperclip.copy(data["text"])
        time.sleep(random.uniform(0.1, 0.2))
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(random.uniform(0.1, 0.2))
        msg = f"Typed Chinese: {data['text']}"

    elif act == "hotkey":
        keys = data.get("keys", [])
        if isinstance(keys, str):
            keys = keys.split("+")
        time.sleep(random.uniform(0.1, 0.2))
        pyautogui.hotkey(*keys)
        time.sleep(random.uniform(0.1, 0.2))
        msg = f"Hotkey: {'+'.join(keys)}"

    elif act == "scroll":
        human_scroll(data.get("amount", -3))
        msg = f"Scrolled {data.get('amount', -3)}"

    elif act == "wait":
        s = data.get("seconds", 2)
        time.sleep(s)
        return True, f"Waited {s}s"

    elif act == "done":
        return "DONE", data.get("message", "Task completed")

    elif act == "failed":
        return "FAILED", data.get("reason", "Unknown failure")

    else:
        return False, f"Unknown action: {act}"

    # ─── Diff 验证（SOP v1.0）────
    if needs_diff and before_b64:
        time.sleep(0.5)  # 等 UI 更新
        after_b64, _, _ = take_screenshot()
        score = _diff_score(before_b64, after_b64)
        if score < 1.0:
            print(f"  [WARN] Diff score={score:.1f} — 屏幕几乎没变化，操作可能无效")
            return False, f"操作可能无效（diff={score:.1f}）: {msg}"
        print(f"  [OK] Diff={score:.1f}")

    return True, msg


# ─── 主任务循环 ───────────────────────────────────────────────

def run_task(task, max_steps=30, skip_research=False):
    print(f"=== Eye Agent v2.0: {task} ===")

    # Phase 1: 研究
    if not skip_research:
        print("\n--- Phase 1: Research ---")
        try:
            import brain
            prep = brain.prepare(task)
            research_context = f"\n研究结果：{prep['research'][:500]}\n操作计划：{prep['plan'][:500]}"
        except Exception as e:
            print(f"Research failed: {e}, continuing...")
            research_context = ""
    else:
        research_context = ""

    print("\n--- Phase 2: Execute ---")
    history = []
    if research_context:
        history.append({"role": "user", "content": f"背景资料（已提前研究）：{research_context}"})

    for step in range(max_steps):
        print(f"\n--- Step {step + 1} ---")

        b64, path, size = take_screenshot()
        print(f"Screenshot: {path}")

        response = ask_agent(b64, task, history)
        print(f"Agent: {response[:200]}")

        history.append({"role": "assistant", "content": response})

        result, msg = execute_action(response)
        print(f"Result: {msg}")

        if result == "DONE":
            print(f"\n=== DONE: {msg} ===")
            return True, msg
        elif result == "FAILED":
            print(f"\n=== FAILED: {msg} ===")
            return False, msg
        elif result is False:
            # SOP v1.0: 一次失败就停
            print(f"\n=== STOPPED (action failed): {msg} ===")
            return False, msg

        history.append({"role": "user", "content": f"操作结果：{msg}。继续下一步。"})
        time.sleep(random.uniform(0.8, 1.5))  # 步间等待也随机化

    return False, "Max steps reached"


# ─── CLI ────────────────────────────────────────────────────
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding='utf-8')

    if len(sys.argv) < 2:
        print("Eye Agent v2.0 - 人类化视觉操作")
        print('  python eye.py do "任务描述"   — 自主执行任务')
        print("  python eye.py screenshot      — 仅截图")
        print("  python eye.py click x y       — 点击")
        print("  python eye.py type text        — 输入")
        sys.exit(0)

    cmd = sys.argv[1]

    if cmd == "do":
        task = " ".join(sys.argv[2:])
        run_task(task)
    elif cmd == "screenshot":
        _, path, size = take_screenshot()
        print(f"Saved: {path} ({size[0]}x{size[1]})")
    elif cmd == "click":
        human_click(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "type":
        human_type(" ".join(sys.argv[2:]))
    elif cmd == "hotkey":
        pyautogui.hotkey(*sys.argv[2:])
    elif cmd == "pos":
        print(pyautogui.position())
