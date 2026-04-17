#!/usr/bin/env python3
"""
Search - 搜索工具
用 Gemini 免费 API 做搜索研究，任务执行前必先调用
"""

import requests
import json
import sys
import os
import time

# Gemini API (免费 tier)
GEMINI_KEYS = [
    "AIzaSyA_Pc-3y97T5IExwQPZ6SNAMhyTd7FY19o",
    "AIzaSyCv_CA3WFQc6zFCGZH-B74hGU3acDJWINw",
]
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]

# 本地知识库
KNOWLEDGE_DIR = "D:/Desktop/knowledge"
os.makedirs(KNOWLEDGE_DIR, exist_ok=True)


def gemini_ask(prompt, key_index=0):
    """调 Gemini 问问题"""
    key = GEMINI_KEYS[key_index % len(GEMINI_KEYS)]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4000}
    }
    resp = requests.post(url, json=payload, timeout=30)
    if resp.status_code == 200:
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    elif resp.status_code == 429:
        if key_index + 1 < len(GEMINI_KEYS):
            return gemini_ask(prompt, key_index + 1)
        return f"Rate limited on all keys"
    return f"Error {resp.status_code}: {resp.text[:300]}"


def research(topic):
    """研究一个主题，返回详细信息"""
    prompt = f"""你是一个研究助手。详细研究以下主题，提供：
1. 关键信息和步骤
2. 注意事项和常见陷阱
3. 最佳实践

主题：{topic}

用中文回答，信息要准确实用。"""
    return gemini_ask(prompt)


def plan_task(task):
    """为浏览器操作任务制定计划"""
    prompt = f"""你是一个浏览器操作规划师。为以下任务制定详细的操作步骤：

任务：{task}

要求：
1. 列出每一步具体操作（打开什么URL、点击什么按钮、输入什么内容）
2. 标注可能遇到的验证码、弹窗等障碍
3. 标注需要注意的安全事项
4. 如果需要注册，说明需要准备什么信息（邮箱、手机号等）

用中文回答，步骤要具体到可以直接执行。"""
    return gemini_ask(prompt)


def save_knowledge(topic, content):
    """保存研究结果到知识库"""
    safe_name = "".join(c if c.isalnum() or c in '-_' else '_' for c in topic)[:50]
    ts = time.strftime("%Y%m%d")
    path = f"{KNOWLEDGE_DIR}/{ts}_{safe_name}.md"
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f"# {topic}\n\n")
        f.write(f"_研究时间: {time.strftime('%Y-%m-%d %H:%M')}_\n\n")
        f.write(content)
    return path


def search_knowledge(keyword):
    """搜索本地知识库"""
    results = []
    for fname in os.listdir(KNOWLEDGE_DIR):
        if fname.endswith('.md'):
            path = f"{KNOWLEDGE_DIR}/{fname}"
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            if keyword.lower() in content.lower() or keyword.lower() in fname.lower():
                results.append({"file": fname, "preview": content[:200]})
    return results


def prepare_for_task(task):
    """任务前完整准备：研究 + 制定计划 + 保存"""
    print(f"=== 准备任务: {task} ===\n")

    # 1. 研究
    print("1. 研究中...")
    info = research(task)
    print(f"研究结果:\n{info}\n")

    # 2. 制定计划
    print("2. 制定操作计划...")
    plan = plan_task(task)
    print(f"操作计划:\n{plan}\n")

    # 3. 保存
    combined = f"## 研究信息\n\n{info}\n\n## 操作计划\n\n{plan}"
    path = save_knowledge(task, combined)
    print(f"3. 已保存: {path}")

    return {"research": info, "plan": plan, "saved": path}


# CLI
if __name__ == "__main__":
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    if len(sys.argv) < 2:
        print("Search - 搜索研究工具")
        print('  python search.py research "主题"     - 研究主题')
        print('  python search.py plan "任务"         - 制定操作计划')
        print('  python search.py prepare "任务"      - 完整准备（研究+计划+保存）')
        print('  python search.py ask "问题"          - 直接问 Gemini')
        print('  python search.py find "关键词"       - 搜索本地知识库')
        sys.exit(0)

    cmd = sys.argv[1]
    text = " ".join(sys.argv[2:])

    if cmd == "research":
        print(research(text))
    elif cmd == "plan":
        print(plan_task(text))
    elif cmd == "prepare":
        prepare_for_task(text)
    elif cmd == "ask":
        print(gemini_ask(text))
    elif cmd == "find":
        results = search_knowledge(text)
        if results:
            for r in results:
                print(f"  {r['file']}: {r['preview'][:100]}...")
        else:
            print("没找到")
