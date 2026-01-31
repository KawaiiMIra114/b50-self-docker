"""
OneBot V11 WebSocket 客户端
"""
import asyncio
import json
import logging
from typing import Callable, Dict, Any, Optional, List

import aiohttp

logger = logging.getLogger("onebot")


class OneBotClient:
    """OneBot V11 正向 WebSocket 客户端"""
    
    def __init__(self, url: str, access_token: Optional[str] = None):
        self.url = url
        self.access_token = access_token
        self.ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self._handlers: Dict[str, List[Callable]] = {
            "message": [],
            "notice": [],
            "request": [],
            "meta_event": []
        }
        self._echo_callbacks: Dict[str, asyncio.Future] = {}
        self._echo_counter = 0
        self._reconnect_interval = 5
        self._running = False
    
    def on_message(self, handler: Callable):
        """注册消息处理器"""
        self._handlers["message"].append(handler)
    
    def on_notice(self, handler: Callable):
        """注册通知处理器"""
        self._handlers["notice"].append(handler)
    
    async def connect(self):
        """建立 WebSocket 连接"""
        self._running = True
        
        while self._running:
            try:
                await self._connect_once()
            except Exception as e:
                logger.error(f"连接失败: {e}")
            
            if self._running:
                logger.info(f"{self._reconnect_interval} 秒后重连...")
                await asyncio.sleep(self._reconnect_interval)
    
    async def _connect_once(self):
        """单次连接"""
        headers = {}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        
        self.session = aiohttp.ClientSession()
        
        try:
            logger.info(f"正在连接 {self.url}...")
            self.ws = await self.session.ws_connect(self.url, headers=headers)
            logger.info("WebSocket 连接成功!")
            
            await self._listen()
        finally:
            if self.ws:
                await self.ws.close()
            if self.session:
                await self.session.close()
    
    async def _listen(self):
        """监听消息"""
        async for msg in self.ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                    await self._dispatch(data)
                except json.JSONDecodeError:
                    logger.warning(f"无效的 JSON: {msg.data}")
            elif msg.type == aiohttp.WSMsgType.ERROR:
                logger.error(f"WebSocket 错误: {self.ws.exception()}")
                break
            elif msg.type == aiohttp.WSMsgType.CLOSED:
                logger.info("WebSocket 连接关闭")
                break
    
    async def _dispatch(self, event: dict):
        """分发事件"""
        # 处理 API 响应
        if "echo" in event:
            echo = event["echo"]
            if echo in self._echo_callbacks:
                future = self._echo_callbacks.pop(echo)
                if not future.done():
                    future.set_result(event)
            return
        
        # 处理事件
        post_type = event.get("post_type")
        handlers = self._handlers.get(post_type, [])
        
        for handler in handlers:
            try:
                result = handler(self, event)
                if asyncio.iscoroutine(result):
                    asyncio.create_task(result)
            except Exception as e:
                logger.error(f"处理事件时出错: {e}")
    
    async def call_api(self, action: str, params: dict = None, timeout: float = 30.0) -> dict:
        """调用 OneBot API"""
        if not self.ws:
            raise RuntimeError("WebSocket 未连接")
        
        self._echo_counter += 1
        echo = f"{action}_{self._echo_counter}"
        
        payload = {
            "action": action,
            "params": params or {},
            "echo": echo
        }
        
        future = asyncio.get_event_loop().create_future()
        self._echo_callbacks[echo] = future
        
        await self.ws.send_json(payload)
        
        try:
            result = await asyncio.wait_for(future, timeout)
            if result.get("status") == "failed":
                raise RuntimeError(f"API 调用失败: {result.get('message')}")
            return result.get("data", {})
        except asyncio.TimeoutError:
            self._echo_callbacks.pop(echo, None)
            raise RuntimeError(f"API 调用超时: {action}")
    
    async def send_group_msg(self, group_id: int, message: List[dict]) -> int:
        """发送群消息"""
        result = await self.call_api("send_group_msg", {
            "group_id": group_id,
            "message": message
        })
        return result.get("message_id", 0)
    
    async def send_private_msg(self, user_id: int, message: List[dict]) -> int:
        """发送私聊消息"""
        result = await self.call_api("send_private_msg", {
            "user_id": user_id,
            "message": message
        })
        return result.get("message_id", 0)
    
    async def reply(self, event: dict, message: str | List[dict]):
        """快捷回复消息"""
        if isinstance(message, str):
            message = [{"type": "text", "data": {"text": message}}]
        
        message_type = event.get("message_type")
        if message_type == "group":
            await self.send_group_msg(event["group_id"], message)
        elif message_type == "private":
            await self.send_private_msg(event["user_id"], message)
    
    async def send_image(self, event: dict, image_bytes: bytes):
        """发送图片"""
        import base64
        b64 = base64.b64encode(image_bytes).decode()
        message = [{"type": "image", "data": {"file": f"base64://{b64}"}}]
        await self.reply(event, message)
    
    async def close(self):
        """关闭连接"""
        self._running = False
        if self.ws:
            await self.ws.close()
        if self.session:
            await self.session.close()
    
    @property
    def is_connected(self) -> bool:
        """是否已连接"""
        return self.ws is not None and not self.ws.closed
