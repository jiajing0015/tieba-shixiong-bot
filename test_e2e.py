"""端到端测试：模拟 OneBot V11 客户端连上机器人发消息，验证真实回复。

前提：bot.py 已在跑（python bot.py，PYTHONPATH 指向 libs）
运行：python test_e2e.py
"""
import asyncio
import json
import sys

import websockets

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SELF_ID = 10001
USER_ID = 20002
GROUP_ID = 30003


async def main():
    uri = "ws://127.0.0.1:8080/onebot/v11/ws"
    headers = {"X-Self-ID": str(SELF_ID)}
    async with websockets.connect(uri, additional_headers=headers, open_timeout=10) as ws:
        event = {
            "post_type": "message",
            "message_type": "group",
            "time": 1755228000,
            "self_id": SELF_ID,
            "sub_type": "normal",
            "user_id": USER_ID,
            "group_id": GROUP_ID,
            "message_id": 1234,
            "font": 0,
            "message": [
                {"type": "at", "data": {"qq": str(SELF_ID)}},
                {"type": "text", "data": {"text": "在吗"}},
            ],
            "raw_message": "在吗",
            "sender": {"user_id": USER_ID, "nickname": "测试老哥", "card": "", "role": "member"},
        }
        await ws.send(json.dumps(event))

        # 等机器人调 API 回消息
        reply_texts = []
        for _ in range(3):
            raw = await asyncio.wait_for(ws.recv(), timeout=15)
            data = json.loads(raw)
            print("收到 API 调用:", data.get("action"))
            if data.get("action") in ("send_msg", "send_group_msg"):
                msg = data["params"]["message"]
                text = "".join(
                    seg["data"].get("text", "")
                    for seg in msg
                    if isinstance(seg, dict) and seg.get("type") == "text"
                )
                reply_texts.append(text)
                # 回一个 echo，防止机器人报超时
                await ws.send(json.dumps({"status": "ok", "retcode": 0, "data": {"message_id": 1}, "echo": data.get("echo")}))
                break

        ok = reply_texts and any(k in reply_texts[0] for k in ("不在", "有事"))
        print("机器人回复:", reply_texts)
        print("场景1(在吗):", "PASS ✅" if ok else "FAIL ❌")
        if not ok:
            sys.exit(1)

        # 场景2：新人入群
        notice = {
            "post_type": "notice",
            "notice_type": "group_increase",
            "time": 1755228000,
            "self_id": SELF_ID,
            "sub_type": "approve",
            "user_id": 40004,
            "group_id": GROUP_ID,
            "operator_id": 20002,
        }
        await ws.send(json.dumps(notice))
        welcome_texts = []
        at_ok = False
        for _ in range(3):
            raw = await asyncio.wait_for(ws.recv(), timeout=15)
            data = json.loads(raw)
            print("收到 API 调用:", data.get("action"))
            if data.get("action") in ("send_msg", "send_group_msg"):
                msg = data["params"]["message"]
                welcome_texts.append(
                    "".join(
                        seg["data"].get("text", "")
                        for seg in msg
                        if isinstance(seg, dict) and seg.get("type") == "text"
                    )
                )
                at_ok = any(
                    isinstance(seg, dict)
                    and seg.get("type") == "at"
                    and str(seg["data"].get("qq")) == "40004"
                    for seg in msg
                )
                await ws.send(json.dumps({"status": "ok", "retcode": 0, "data": {"message_id": 2}, "echo": data.get("echo")}))
                break

        ok2 = welcome_texts and any(k in welcome_texts[0] for k in ("欢迎", "保护费")) and at_ok
        print("机器人回复:", welcome_texts, "| @了新人:", at_ok)
        print("场景2(新人入群):", "PASS ✅" if ok2 else "FAIL ❌")
        print("RESULT:", "ALL PASS ✅✅" if ok2 else "FAIL ❌")
        sys.exit(0 if ok2 else 1)


asyncio.run(main())
