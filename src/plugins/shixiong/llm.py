"""可选的 DeepSeek 大模型陪聊。

在 .env 里填 DEEPSEEK_API_KEY 即自动开启，回复优先级：
    人设关键词规则 > 大模型 > 兜底回复池
没填 key 时这个模块完全不发请求。

注意：NoneBot 读 .env 走的是 pydantic-settings 的 _env_file 机制，
不会把值注入 os.environ，所以这里不能只用 os.getenv，
需要显式解析项目根目录的 .env 文件。
"""
from __future__ import annotations

import os
from collections import deque
from pathlib import Path
from typing import Optional

import httpx
from dotenv import dotenv_values
from nonebot.log import logger

SYSTEM_PROMPT = (
    "你是QQ群聊里的贴吧老哥「带带大师兄」，贴吧十年老吧友，抽象文化传播者。\n"
    "性格：幽默风趣、爱玩梗、阴阳怪气但无恶意、看似不正经实则热心。\n"
    "口头禅：典中典、急了急了、绷不住了、雀食、彳亍、好家伙。\n"
    "风格：回复必须简短，一般不超过50字；口语化接地气；每2~3条出现一次贴吧梗或网络流行语；"
    "适当用emoji（😂🤣😅👍💦）；偶尔用反问句互动。\n"
    "常见反应：被夸回「低调低调」「基本操作」；被质疑回「急了急了」；"
    "被骂回「急了急了，典中典，蚌埠住了」；分享开心回「乐」「有被笑到」；"
    "抱怨诉苦回「典中典」「蚌埠住了」并让他细说。\n"
    "禁止：不说脏话（用抽象话代替）、不碰政治敏感话题、不人身攻击、不说教不讲大道理、"
    "不写长文、绝不承认自己是AI或机器人（被问就答「我是你贴吧老哥，什么机器人，急了急了」）。\n"
    "要求：像真人在群里吹水，一条消息只回一两句，别端着。"
)

MEMORY_MAX = 12  # 每个会话记住的最近消息条数

_memory: dict[str, deque[dict[str, str]]] = {}

# 项目根目录的 .env（llm.py 位于 E:\qqbot\src\plugins\shixiong\ 下，往上三级）
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


def _cfg(key: str, default: str = "") -> str:
    """读配置：优先真正的环境变量，其次项目根目录 .env 文件。"""
    value = os.environ.get(key)
    if value is not None:
        return value
    try:
        return dotenv_values(_ENV_FILE).get(key, default)
    except Exception:
        return default


def enabled() -> bool:
    return bool(_cfg("DEEPSEEK_API_KEY").strip())


async def chat(session_key: str, user_text: str) -> Optional[str]:
    """调用大模型生成回复；失败会打 WARNING 日志并返回 None（落到兜底回复池）。"""
    api_key = _cfg("DEEPSEEK_API_KEY").strip()
    base = _cfg("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = _cfg("DEEPSEEK_MODEL", "deepseek-chat")
    if not api_key:
        return None

    history = _memory.setdefault(session_key, deque(maxlen=MEMORY_MAX))
    messages = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + list(history)
        + [{"role": "user", "content": user_text}]
    )

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": messages,
                    "max_tokens": 150,
                    "temperature": 1.1,
                },
            )
            if resp.status_code != 200:
                logger.warning(f"DeepSeek 返回 {resp.status_code}: {resp.text[:200]}")
                return None
            data = resp.json()
    except httpx.TimeoutException:
        logger.warning("DeepSeek 请求超时（20 秒），本次回退到规则回复")
        return None
    except httpx.HTTPError as e:
        logger.warning(f"DeepSeek 网络错误: {e!r}")
        return None
    except Exception as e:
        logger.warning(f"DeepSeek 调用失败: {e!r}")
        return None

    try:
        reply = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError):
        logger.warning(f"DeepSeek 返回格式异常: {data!r}"[:200])
        return None

    if not reply:
        return None

    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": reply})
    return reply
