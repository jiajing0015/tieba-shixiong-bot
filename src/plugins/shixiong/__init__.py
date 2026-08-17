"""带带大师兄：贴吧老哥人设 QQ 群聊机器人。

行为：
- 私聊：每条必回
- 群聊：被 @ 必回；没 @ 时按 SHIXIONG_GROUP_REPLY_RATE 概率插嘴（默认 0.15）
- 新人入群：自动欢迎并收保护费
- 回复优先级：人设关键词规则 > DeepSeek 大模型（填了 key 才启用）> 兜底回复池
"""
from __future__ import annotations

import random

from nonebot import on_message, on_notice
from nonebot.adapters.onebot.v11 import (
    Bot,
    GroupIncreaseNoticeEvent,
    GroupMessageEvent,
    MessageEvent,
    MessageSegment,
)
from nonebot.log import logger
from nonebot.plugin import PluginMetadata

from . import llm
from .persona import fallback_reply, get_reply

__plugin_meta__ = PluginMetadata(
    name="带带大师兄",
    description="贴吧老哥人设陪聊：关键词触发 + 可选 DeepSeek 大模型",
    usage="群里 @ 我或私聊直接唠；新人入群自动欢迎",
)

if llm.enabled():
    logger.info("DeepSeek 陪聊已开启：未命中关键词的消息交给大模型")
else:
    logger.warning(
        "DeepSeek 未配置（.env 里 DEEPSEEK_API_KEY 为空），大模型陪聊未开启"
    )

chat_matcher = on_message(priority=10, block=False)
notice_matcher = on_notice(priority=10, block=False)


def _reply_rate() -> float:
    try:
        return float(llm._cfg("SHIXIONG_GROUP_REPLY_RATE", "0.15"))
    except ValueError:
        return 0.15


@chat_matcher.handle()
async def handle_chat(bot: Bot, event: MessageEvent) -> None:
    if event.user_id == event.self_id:
        return

    text = event.get_message().extract_plain_text().strip()

    # 群里没 @ 我：按概率插嘴，避免刷屏；纯表情/图片不主动回
    if isinstance(event, GroupMessageEvent) and not event.is_tome():
        if not text or random.random() > _reply_rate():
            return

    if not text:
        reply = "？"
    else:
        reply = get_reply(text)

    # 规则没命中时，交给大模型（开了才用），再不行就兜底回复池
    if reply is None and llm.enabled():
        session_key = (
            f"g{event.group_id}"
            if isinstance(event, GroupMessageEvent)
            else f"p{event.user_id}"
        )
        reply = await llm.chat(session_key, text)

    if reply is None:
        reply = fallback_reply()

    if isinstance(event, GroupMessageEvent):
        message = MessageSegment.at(event.user_id) + " " + reply
    else:
        message = reply
    await chat_matcher.finish(message)


@notice_matcher.handle()
async def handle_notice(bot: Bot, event: GroupIncreaseNoticeEvent) -> None:
    if event.user_id == event.self_id:
        await notice_matcher.finish("来了来了，带带大师兄闪亮登场，兄弟萌列队欢迎😂")
    await notice_matcher.finish(
        MessageSegment.at(event.user_id) + " 来了来了，欢迎新人，先交保护费😂"
    )
