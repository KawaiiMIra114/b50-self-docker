"""
消息处理与命令路由
"""
import logging
import re
from typing import Dict, Any, Callable, List, Optional
from dataclasses import dataclass

logger = logging.getLogger("message")


@dataclass
class CommandInfo:
    """命令信息"""
    name: str
    pattern: re.Pattern
    handler: Callable
    description: str = ""


class MessageHandler:
    """消息处理器"""
    
    def __init__(self, db, config: Dict[str, Any]):
        self.db = db
        self.config = config
        self.commands: List[CommandInfo] = []
        self._register_builtin_commands()
    
    def _register_builtin_commands(self):
        """注册内置命令"""
        # ping 测试命令
        self.register_command(
            "ping",
            r"^ping$",
            self._cmd_ping,
            "测试机器人是否在线"
        )
        
        # 帮助命令
        self.register_command(
            "help",
            r"^(help|帮助)$",
            self._cmd_help,
            "显示帮助信息"
        )
        
        # b50 命令
        self.register_command(
            "b50",
            r"^b50$",
            self._cmd_b50,
            "查询 B50 成绩"
        )
        
        # bind 命令
        self.register_command(
            "bind",
            r"^bind\s+(.+)$",
            self._cmd_bind,
            "绑定水鱼 Token"
        )
        
        # ccb 命令 (更新 B50)
        self.register_command(
            "ccb",
            r"^ccb\s+(.+)$",
            self._cmd_ccb,
            "更新 B50 到水鱼"
        )
        
        # cbd 命令 (上传本地数据库成绩)
        self.register_command(
            "cbd",
            r"^cbd$",
            self._cmd_cbd,
            "上传本地数据库成绩到水鱼"
        )
    
    def register_command(self, name: str, pattern: str, handler: Callable, description: str = ""):
        """注册命令"""
        self.commands.append(CommandInfo(
            name=name,
            pattern=re.compile(pattern, re.IGNORECASE),
            handler=handler,
            description=description
        ))
        logger.debug(f"注册命令: {name}")
    
    async def handle(self, bot, event: dict):
        """处理消息事件"""
        message_type = event.get("message_type")
        user_id = event.get("user_id")
        raw_message = event.get("raw_message", "")
        
        logger.debug(f"收到消息: [{message_type}] {user_id}: {raw_message}")
        
        # 检查是否是图片消息（私聊二维码识别）
        if message_type == "private":
            image_url = self._extract_image_url(event.get("message", []))
            if image_url:
                await self._handle_qrcode_image(bot, event, image_url)
                return
        
        # 匹配命令
        for cmd in self.commands:
            match = cmd.pattern.match(raw_message.strip())
            if match:
                try:
                    await cmd.handler(bot, event, *match.groups())
                except Exception as e:
                    logger.error(f"命令执行失败 [{cmd.name}]: {e}")
                    await bot.reply(event, f"❌ 命令执行失败: {e}")
                return
        
        # 未匹配到命令，检查快捷指令
        await self._handle_shortcuts(bot, event, raw_message)
    
    def _extract_image_url(self, message: list) -> Optional[str]:
        """从消息中提取图片 URL"""
        for seg in message:
            if seg.get("type") == "image":
                return seg.get("data", {}).get("url")
        return None
    
    async def _handle_qrcode_image(self, bot, event: dict, image_url: str):
        """处理二维码图片"""
        try:
            from .qrcode_handler import extract_qrcode_from_url
            
            content = await extract_qrcode_from_url(image_url)
            if content and content.startswith("SGWCMAID"):
                logger.info(f"识别到 ChimeID: {content[:20]}...")
                # 触发更新 B50 流程
                from ..commands.update_b50 import handle_update_b50
                await handle_update_b50(bot, event, content, self.db, self.config)
            else:
                logger.debug("图片中未识别到 ChimeID")
        except ImportError:
            logger.warning("pyzbar 未安装，无法识别二维码")
        except Exception as e:
            logger.error(f"二维码识别失败: {e}")
    
    async def _handle_shortcuts(self, bot, event: dict, message: str):
        """处理快捷指令"""
        # id 123 -> 查询歌曲
        id_match = re.match(r"^id\s*(\d+)$", message, re.IGNORECASE)
        if id_match:
            from ..commands.song import handle_song_by_id
            await handle_song_by_id(bot, event, int(id_match.group(1)), self.db, self.config)
            return
        
        # xxx是什么歌 -> 搜索歌曲
        search_match = re.match(r"^(.+?)是什么歌[？?]?$", message)
        if search_match:
            from ..commands.song import handle_song_search
            await handle_song_search(bot, event, search_match.group(1), self.db, self.config)
            return
    
    async def _cmd_ping(self, bot, event: dict):
        """ping 命令"""
        await bot.reply(event, "pong! 🏓")
    
    async def _cmd_help(self, bot, event: dict):
        """帮助命令"""
        lines = ["📖 Maimai Bot 帮助", ""]
        
        for cmd in self.commands:
            lines.append(f"• {cmd.name}: {cmd.description}")
        
        lines.extend([
            "",
            "快捷指令:",
            "• id <数字>: 查询歌曲",
            "• <名称>是什么歌: 搜索歌曲",
            "• 私聊发送二维码图片: 自动更新 B50"
        ])
        
        await bot.reply(event, "\n".join(lines))
    
    async def _cmd_b50(self, bot, event: dict):
        """b50 命令"""
        from ..commands.b50 import handle_b50
        await handle_b50(bot, event, self.db, self.config)
    
    async def _cmd_bind(self, bot, event: dict, token: str):
        """bind 命令"""
        from ..commands.bind import handle_bind
        await handle_bind(bot, event, token, self.db, self.config)
    
    async def _cmd_ccb(self, bot, event: dict, chime_id: str):
        """ccb 命令"""
        from ..commands.update_b50 import handle_update_b50
        await handle_update_b50(bot, event, chime_id, self.db, self.config)
    
    async def _cmd_cbd(self, bot, event: dict):
        """cbd 命令 - 上传本地数据库成绩"""
        from ..commands.upload_local import handle_upload_local
        await handle_upload_local(bot, event, self.db, self.config)
