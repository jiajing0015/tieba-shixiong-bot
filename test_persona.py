"""人设规则引擎自测（不需要装依赖）：python test_persona.py"""
import importlib.util
import random
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 直接按路径加载 persona.py，绕开会 import nonebot 的插件包
_spec = importlib.util.spec_from_file_location(
    "persona", Path(__file__).parent / "src" / "plugins" / "shixiong" / "persona.py"
)
persona = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(persona)
get_reply = persona.get_reply
fallback_reply = persona.fallback_reply

random.seed(42)

# 输入 -> 期望回复里必须包含的字眼
CASES = {
    "在吗": {"不在", "有事"},
    "在不在": {"不在", "有事"},
    "你是机器人吗": {"老哥", "机器人"},
    "哈哈哈": {"乐", "笑"},
    "我好难过": {"典中典", "蚌埠", "细说"},
    "牛逼": {"低调", "基本操作"},
    "cnm": {"急了急了"},
    "谢谢": {"彳亍", "客气"},
    "推荐个电影": {"上海堡垒", "让子弹飞"},
    "今天天气不错": {"躺平", "被窝"},
    "？": {"？"},
}

failed = 0
for text, expects in CASES.items():
    got = get_reply(text)
    ok = got is not None and any(e in got for e in expects)
    print(f"[{'PASS' if ok else 'FAIL'}] {text!r} -> {got!r}")
    if not ok:
        failed += 1

# 没命中规则的句子应返回 None（交给大模型/兜底池）
assert get_reply("随便水一句不相干的话") is None

fb = fallback_reply()
print(f"[INFO] fallback sample: {fb!r}")
assert fb, "兜底池不能为空"

if failed:
    raise SystemExit(f"{failed} 个用例没过")
print("all good，兄弟萌把公屏打在兄弟上👍")
