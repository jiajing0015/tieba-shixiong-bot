# 带带大师兄 —— 贴吧老哥 QQ 机器人

NoneBot2 + OneBot V11 + NapCat 的 QQ 群聊机器人，全程贴吧老哥人设：
问"在吗"回"不在，滚"，被骂回"急了急了，典中典，蚌埠住了"，新人进群先交保护费 😂

## 功能

- 全套人设关键词触发：在吗 / 问号 / 夸夸 / 诉苦 / 被骂三连 / 电影 / 游戏 / 吃什么……
- 私聊每条必回；群里被 @ 必回；没 @ 时按概率插嘴（默认 15%，`.env` 可调）
- 新人入群自动欢迎："来了来了，欢迎新人，先交保护费😂"
- 可选 DeepSeek 大模型兜底：填了 key 后，没命中关键词的消息交给大模型按人设陪聊（每群/私聊单独记忆）

## 目录结构

```
E:\qqbot
├── bot.py                          # 入口：python bot.py
├── .env.example                    # 配置模板（复制成 .env 再填，真实 .env 不入库）
├── requirements.txt
├── LICENSE                         # MIT
├── test_persona.py                 # 人设规则自测（无需依赖）
├── test_llm.py                     # DeepSeek 配置读取自测（需装依赖）
├── test_e2e.py                     # 端到端测试（模拟QQ发消息，需先启动 bot）
└── src\plugins\shixiong\
    ├── __init__.py                 # 插件主体：消息/入群事件处理
    ├── persona.py                  # 关键词规则 + 兜底回复池
    └── llm.py                      # 可选 DeepSeek 陪聊
```

## 一、装 Python 依赖

需要 Python 3.10+（装的时候勾选 Add to PATH）。

```powershell
cd E:\qqbot
python -m venv .venv
.venv\Scripts\Activate.ps1        # 若被拦，先执行：Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env            # 生成自己的配置文件；开大模型的话往里填 key（见第六节）
```

## 二、装 NapCat（QQ 协议端）

1. 电脑上装**官方 Windows QQ**（NT 版 9.9+），扫码登录靠它
2. 下载 NapCat：GitHub Releases 里的 `NapCat.Shell.zip`，解压到任意目录
   - 下载页：https://github.com/NapNeko/NapCatQQ/releases
   - 启动说明：https://doc.napneko.icu/guide/boot/Shell
3. 按官方文档启动 NapCat Shell，首次启动会生成 WebUI 访问 token（启动日志里找）
4. 浏览器打开 http://127.0.0.1:6099/webui ，填 token 登录

## 三、让 NapCat 连上机器人

1. WebUI 左侧「网络配置」→ 新建 → WebSocket 服务器
2. 地址填：`ws://127.0.0.1:8080/onebot/v11/ws`
   - 配置参考：https://doc.napneko.icu/config/basic

## 四、启动机器人

```powershell
cd E:\qqbot
.venv\Scripts\Activate.ps1
python bot.py
```

看到日志里插件加载成功、服务跑在 8080 即可。然后用 **QQ 小号** 在 NapCat 里扫码登录。

## 五、测试

- 群里 @ 它："在吗" → "不在，滚"
- 私聊它："你是机器人吗" → "我是你贴吧老哥，什么机器人，急了急了"
- 拉个号进群 → 自动欢迎收保护费
- 人设规则自测（不用连 QQ 就能跑）：`python test_persona.py`
- 端到端自测（模拟 QQ 发消息，需先启动 `python bot.py`）：`python test_e2e.py`

## 六、可选：DeepSeek 大模型（更会聊）

1. 去 https://platform.deepseek.com 注册拿 API key（有免费额度）
2. 编辑 `.env`：`DEEPSEEK_API_KEY=sk-xxxx`（**key 别加引号，直接 `key=值`**）
3. 重启 `python bot.py`（改完 `.env` 必须重启才生效）

之后没命中关键词的消息会由大模型按人设回复，且每个群/私聊单独记忆最近对话。

怎么确认开没开？看启动日志：

- `DeepSeek 陪聊已开启` → 配置成功
- `DeepSeek 未配置（.env 里 DEEPSEEK_API_KEY 为空）` → key 没填或没填对
- 调用失败会打 `WARNING` 日志并写明原因（401 是 key 无效、超时是网络问题），本次回复自动回退到规则/兜底池

相关自测：`python test_llm.py`（验证 .env 读取和请求体构造，需已装依赖）。

## 配置项（.env）

| 变量 | 默认 | 说明 |
|---|---|---|
| `SHIXIONG_GROUP_REPLY_RATE` | `0.15` | 群里没 @ 时的插嘴概率（1 = 每条都回） |
| `DEEPSEEK_API_KEY` | 空 | 填了才开启大模型兜底 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 大模型名 |
| `PORT` | `8080` | 机器人 WS 端口，要和 NapCat 里配的一致 |

## ⚠️ 风险提示

- 协议机器人有被 QQ 风控/封号的可能，**务必用不重要的 QQ 小号**
- 小号建议先正常挂机聊几天再上机器人
- 填了 key 的 `.env` 别传到网上，低调整活，别在公开场合到处宣传
