"""
Maimai Bot 入口
"""
import asyncio
import logging
import signal
import sys
from pathlib import Path

from .config import load_config
from .bot.onebot import OneBotClient
from .bot.message import MessageHandler
from .database.sqlite import Database
from .web.server import WebServer

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("maimai-bot")


class MaimaiBot:
    """主应用类"""
    
    def __init__(self):
        self.config = None
        self.db = None
        self.bot = None
        self.web = None
        self.running = False
    
    async def start(self):
        """启动机器人"""
        logger.info("正在启动 Maimai Bot...")
        
        # 加载配置
        config_path = Path("config.yaml")
        if not config_path.exists():
            logger.error("配置文件不存在，请复制 config.example.yaml 为 config.yaml")
            sys.exit(1)
        
        self.config = load_config(config_path)
        
        # 设置日志级别
        logging.getLogger().setLevel(getattr(logging, self.config.get("log_level", "INFO")))
        
        # 初始化数据库
        db_path = Path(self.config["database"]["path"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db = Database(str(db_path))
        await self.db.init()
        logger.info("数据库初始化完成")
        
        # 预加载封面（后台执行，不阻塞启动）
        asyncio.create_task(self._preload_covers())
        
        # 初始化消息处理器
        handler = MessageHandler(self.db, self.config)
        
        # 初始化 OneBot 客户端
        onebot_config = self.config["onebot"]
        self.bot = OneBotClient(
            url=onebot_config["url"],
            access_token=onebot_config.get("access_token")
        )
        self.bot.on_message(handler.handle)
        
        # 初始化 Web 服务器
        if self.config["web"]["enabled"]:
            self.web = WebServer(
                host=self.config["web"]["host"],
                port=self.config["web"]["port"],
                bot=self.bot,
                db=self.db,
                config=self.config
            )
        
        # 启动服务
        self.running = True
        
        tasks = [
            asyncio.create_task(self.bot.connect())
        ]
        
        if self.web:
            tasks.append(asyncio.create_task(self.web.start()))
        
        logger.info("Maimai Bot 启动完成!")
        
        # 等待退出信号
        await asyncio.gather(*tasks)
    
    async def _preload_covers(self):
        """后台预加载封面"""
        try:
            from .services.cover_service import preload_all_covers
            await preload_all_covers()
        except Exception as e:
            logger.warning(f"封面预加载失败: {e}")
    
    async def stop(self):
        """停止机器人"""
        logger.info("正在停止 Maimai Bot...")
        self.running = False
        
        if self.bot:
            await self.bot.close()
        if self.web:
            await self.web.stop()
        if self.db:
            await self.db.close()
        
        logger.info("Maimai Bot 已停止")


async def main():
    """主函数"""
    bot = MaimaiBot()
    
    # 处理退出信号
    loop = asyncio.get_event_loop()
    
    def signal_handler():
        asyncio.create_task(bot.stop())
    
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, signal_handler)
        except NotImplementedError:
            # Windows 不支持 add_signal_handler
            pass
    
    try:
        await bot.start()
    except KeyboardInterrupt:
        await bot.stop()


if __name__ == "__main__":
    asyncio.run(main())
