"""带带大师兄 QQ 机器人入口。

启动方式：python bot.py
"""
import nonebot
from nonebot.adapters.onebot.v11 import Adapter as OneBotV11Adapter

nonebot.init(_env_file=".env")

driver = nonebot.get_driver()
driver.register_adapter(OneBotV11Adapter)

nonebot.load_plugins("src/plugins")

nonebot.run()
