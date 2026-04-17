#!/usr/bin/env python3
"""
Brain - Claude Code 的记忆和搜索中枢
- Gemini 免费 API 驱动搜索和分析
- 本地知识库持久化
- 任务日志和学习记录
"""

import json
import os
import time
import glob
import requests
import sys

GEMINI_KEYS = [
    "AIzaSyA_Pc-3y97T5IExwQPZ6SNAMhyTd7FY19o",
    "AIzaSyCv_CA3WFQc6zFCGZH-B74hGU3acDJWINw",
]
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]

BASE_DIR = "D:/Desktop/brain"
KNOWLEDGE_DIR = f"{BASE_DIR}/knowledge"
TASK_LOG_DIR = f"{BASE_DIR}/tasks"
SEARCH_CACHE_DIR = f"{BASE_DIR}/search_cache"

for d in [BASE_DIR, KNOWLEDGE_DIR, TASK_LOG_DIR, SEARCH_CACHE_DIR]:
    os.makedirs(d, exist_ok=True)


def _gemini(prompt, key_idx=0, model_idx=0, max_tokens=4000):
    key = GEMINI_KEYS[key_idx % len(GEMINI_KEYS)]
    model = GEMINI_MODELS[model_idx % len(GEMINI_MODELS)]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens}
    }
    try:
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code == 200:
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif resp.status_code in (429, 503):
            # 先换 key，再换模型
            if key_idx + 1 < len(GEMINI_KEYS):
                return _gemini(prompt, key_idx + 1, model_idx, max_tokens)
            elif model_idx + 1 < len(GEMINI_MODELS):
                return _gemini(prompt, 0, model_idx + 1, max_tokens)
            return f"All keys/models exhausted ({resp.status_code})"
        return f"Error {resp.status_code}"
    except Exception as e:
        return f"Error: {e}"


# ==================== 搜索 ====================

def search(query):
    """用 Gemini 搜索研究一个问题，返回结果并缓存"""
    # 先查缓存
    cache_key = query.replace(" ", "_")[:60]
    cache_files = glob.glob(f"{SEARCH_CACHE_DIR}/*{cache_key}*.json")
    for cf in cache_files:
        with open(cf, 'r', encoding='utf-8') as f:
            cached = json.load(f)
        age_hours = (time.time() - cached.get("timestamp", 0)) / 3600
        if age_hours < 24:
            return cached["result"]

    result = _gemini(f"详细研究以下问题，提供准确、实用的信息。用中文回答。\n\n{query}")

    # 缓存
    ts = time.strftime("%Y%m%d_%H%M%S")
    cache_path = f"{SEARCH_CACHE_DIR}/{ts}_{cache_key}.json"
    with open(cache_path, 'w', encoding='utf-8') as f:
        json.dump({"query": query, "result": result, "timestamp": time.time()}, f, ensure_ascii=False)

    return result


def deep_research(topic):
    """深度研究：多角度分析"""
    angles = [
        f"从技术角度详细分析：{topic}",
        f"列出{topic}的具体操作步骤和注意事项",
        f"列出{topic}的常见问题、陷阱和解决方案",
    ]
    results = []
    for angle in angles:
        r = _gemini(angle)
        results.append(r)
    combined = "\n\n---\n\n".join(results)

    # 保存
    save_knowledge(topic, combined, "research")
    return combined


# ==================== 知识库 ====================

def save_knowledge(title, content, category="general"):
    """保存知识到本地库"""
    cat_dir = f"{KNOWLEDGE_DIR}/{category}"
    os.makedirs(cat_dir, exist_ok=True)
    safe_name = "".join(c if c.isalnum() or c in '-_' else '_' for c in title)[:60]
    ts = time.strftime("%Y%m%d")
    path = f"{cat_dir}/{ts}_{safe_name}.md"
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f"# {title}\n\n")
        f.write(f"_时间: {time.strftime('%Y-%m-%d %H:%M')} | 分类: {category}_\n\n")
        f.write(content)
    return path


def find_knowledge(keyword):
    """搜索知识库"""
    results = []
    for root, dirs, files in os.walk(KNOWLEDGE_DIR):
        for fname in files:
            if fname.endswith('.md'):
                path = os.path.join(root, fname)
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                if keyword.lower() in content.lower() or keyword.lower() in fname.lower():
                    results.append({
                        "file": path.replace(KNOWLEDGE_DIR + "/", ""),
                        "preview": content[:300]
                    })
    return results


def list_knowledge():
    """列出所有知识"""
    items = []
    for root, dirs, files in os.walk(KNOWLEDGE_DIR):
        for fname in files:
            if fname.endswith('.md'):
                rel = os.path.join(root, fname).replace(KNOWLEDGE_DIR + "/", "")
                items.append(rel)
    return sorted(items)


# ==================== 任务日志 ====================

def log_task(task_name, status, details=""):
    """记录任务执行日志"""
    ts = time.strftime("%Y%m%d_%H%M%S")
    log = {
        "task": task_name,
        "status": status,
        "details": details,
        "timestamp": ts
    }
    path = f"{TASK_LOG_DIR}/{ts}_{status}.json"
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    return path


def get_recent_tasks(n=10):
    """获取最近的任务日志"""
    files = sorted(glob.glob(f"{TASK_LOG_DIR}/*.json"), reverse=True)[:n]
    tasks = []
    for f in files:
        with open(f, 'r', encoding='utf-8') as fh:
            tasks.append(json.load(fh))
    return tasks


# ==================== 任务准备（铁律：先搜后做）====================

def prepare(task):
    """任务准备 — 铁律：先搜索研究，制定计划，再执行"""
    print(f"=== 准备: {task} ===\n")

    # 1. 先查知识库有没有相关经验
    print("1. 查本地知识库...")
    existing = find_knowledge(task.split()[0] if task.split() else task)
    if existing:
        print(f"   找到 {len(existing)} 条相关记录")
        for e in existing[:3]:
            print(f"   - {e['file']}")

    # 2. Gemini 研究
    print("2. Gemini 研究...")
    info = search(task)
    print(f"   研究完成 ({len(info)} 字)")

    # 3. 制定操作计划
    print("3. 制定操作计划...")
    plan = _gemini(f"""为以下浏览器操作任务制定精确步骤：

任务：{task}

要求：
- 列出每步：打开什么URL、点什么按钮、输什么内容
- 标注验证码/弹窗等障碍
- 标注安全事项（哪些地方绝对不能用脚本）
- 准备什么材料（邮箱、手机号等）

用中文，步骤具体到可直接执行。""")
    print(f"   计划完成")

    # 4. 保存
    combined = f"## 研究\n{info}\n\n## 操作计划\n{plan}"
    path = save_knowledge(task, combined, "task_prep")
    print(f"4. 已保存: {path}")

    # 5. 记录
    log_task(task, "prepared", f"研究+计划完成")

    return {"research": info, "plan": plan, "existing": existing, "saved": path}


# CLI
if __name__ == "__main__":
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    if len(sys.argv) < 2:
        print("Brain - 搜索+记忆中枢")
        print('  search "问题"      搜索研究')
        print('  deep "主题"        深度研究')
        print('  prepare "任务"     任务准备（先搜后做）')
        print('  save "标题" "内容" 保存知识')
        print('  find "关键词"      搜索知识库')
        print('  list               列出所有知识')
        print('  tasks              最近任务日志')
        print('  ask "问题"         直接问 Gemini')
        sys.exit(0)

    cmd = sys.argv[1]
    text = " ".join(sys.argv[2:])

    if cmd == "search":
        print(search(text))
    elif cmd == "deep":
        print(deep_research(text))
    elif cmd == "prepare":
        prepare(text)
    elif cmd == "save":
        if len(sys.argv) >= 4:
            path = save_knowledge(sys.argv[2], " ".join(sys.argv[3:]))
            print(f"Saved: {path}")
    elif cmd == "find":
        for r in find_knowledge(text):
            print(f"  {r['file']}: {r['preview'][:100]}...")
    elif cmd == "list":
        for item in list_knowledge():
            print(f"  {item}")
    elif cmd == "tasks":
        for t in get_recent_tasks():
            print(f"  [{t['timestamp']}] {t['status']}: {t['task']}")
    elif cmd == "ask":
        print(_gemini(text))
