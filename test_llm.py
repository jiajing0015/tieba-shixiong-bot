"""llm.py 单元测试（不依赖 nonebot，用假模块替身）。

运行：python test_llm.py
"""
import asyncio
import importlib.util
import os
import sys
import tempfile
import types
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
_tmplibs = Path(r"E:\qqbot\tmplibs")
if _tmplibs.is_dir():  # 沙箱里临时解压的 python-dotenv；正常环境装过 nonebot2 后自带
    sys.path.insert(0, str(_tmplibs))

# ---- 假 nonebot.log ----
fake_nonebot = types.ModuleType("nonebot")
fake_log = types.ModuleType("nonebot.log")


class _FakeLogger:
    def info(self, *a, **k):
        print("  [log INFO]", *a)

    def warning(self, *a, **k):
        print("  [log WARNING]", *a)


fake_log.logger = _FakeLogger()
fake_nonebot.log = fake_log
sys.modules["nonebot"] = fake_nonebot
sys.modules["nonebot.log"] = fake_log

# ---- 假 httpx ----
fake_httpx = types.ModuleType("httpx")


class TimeoutException(Exception):
    pass


class HTTPError(Exception):
    pass


class FakeResponse:
    def __init__(self, status_code, text, data):
        self.status_code = status_code
        self.text = text
        self._data = data

    def json(self):
        return self._data


class AsyncClient:
    last_kwargs = {}

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        pass

    async def post(self, url, **kwargs):
        AsyncClient.last_kwargs = kwargs
        return FakeResponse(200, "{}", {"choices": [{"message": {"content": "雀食，太对了哥"}}]})


fake_httpx.TimeoutException = TimeoutException
fake_httpx.HTTPError = HTTPError
fake_httpx.AsyncClient = AsyncClient
sys.modules["httpx"] = fake_httpx

# ---- 加载真实 llm.py ----
spec = importlib.util.spec_from_file_location(
    "llm", Path(__file__).parent / "src" / "plugins" / "shixiong" / "llm.py"
)
llm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(llm)

print("llm.py 计算出的 .env 路径:", llm._ENV_FILE)
assert llm._ENV_FILE == Path(r"E:\qqbot\.env"), "parents[3] 定位错误！"

# ---- 场景1：.env 里填了 key ----
# 注意：沙箱限制不能用 tempfile.mkdtemp 系列，这里用普通目录
tmp = Path(r"E:\qqbot\tmptest")
tmp.mkdir(exist_ok=True)
env_file = tmp / ".env"
env_file.write_text(
    "DEEPSEEK_API_KEY=sk-test-123\nDEEPSEEK_MODEL=deepseek-chat\n", encoding="utf-8"
)
llm._ENV_FILE = env_file

assert llm._cfg("DEEPSEEK_API_KEY") == "sk-test-123", "读 .env 失败"
assert llm._cfg("DEEPSEEK_MODEL") == "deepseek-chat"
assert llm._cfg("不存在的项", "默认值") == "默认值"
assert llm.enabled() is True, "填了 key 应该 enabled"
print("场景1 PASS: .env 文件能被读到，enabled=True")

# 场景2：真实环境变量优先级更高
os.environ["DEEPSEEK_API_KEY"] = "sk-from-os-env"
try:
    assert llm._cfg("DEEPSEEK_API_KEY") == "sk-from-os-env", "环境变量应优先"
    print("场景2 PASS: 环境变量优先于 .env")
finally:
    del os.environ["DEEPSEEK_API_KEY"]

# 场景3：chat() 走完整流程（假 httpx 返回 200）
reply = asyncio.run(llm.chat("g123", "今天咋样"))
assert reply == "雀食，太对了哥", f"chat 返回值异常: {reply!r}"
sent = AsyncClient.last_kwargs
assert sent["headers"]["Authorization"] == "Bearer sk-test-123"
assert sent["json"]["model"] == "deepseek-chat"
assert sent["json"]["messages"][0]["role"] == "system"
assert sent["json"]["messages"][-1] == {"role": "user", "content": "今天咋样"}
print("场景3 PASS: chat() 请求体正确，回复正常")

# 场景4：空 key -> 不发请求
llm._ENV_FILE = tmp / ".env_empty"
llm._ENV_FILE.write_text("DEEPSEEK_API_KEY=\n", encoding="utf-8")
assert llm.enabled() is False
assert asyncio.run(llm.chat("g123", "你好")) is None
print("场景4 PASS: key 为空时 enabled=False，chat 直接返回 None")

print("ALL PASS ✅ 大模型配置读取逻辑没问题了")
