"""
Web 管理面板服务器
"""
import logging
from pathlib import Path
from typing import Dict, Any, List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

logger = logging.getLogger("web")


class WebServer:
    """Web 管理面板服务器"""
    
    def __init__(self, host: str, port: int, bot, db, config: dict):
        self.host = host
        self.port = port
        self.bot = bot
        self.db = db
        self.config = config
        
        self.app = FastAPI(title="Maimai Bot", version="0.1.0")
        self._setup_routes()
        self._setup_cors()
        
        # 日志订阅者
        self.log_subscribers: List[WebSocket] = []
    
    def _setup_cors(self):
        """配置 CORS"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"]
        )
    
    def _setup_routes(self):
        """设置路由"""
        app = self.app
        
        @app.get("/api/status")
        async def get_status():
            """获取机器人状态"""
            return {
                "online": self.bot.is_connected if self.bot else False,
                "version": "0.1.0",
                "uptime": 0  # TODO: 计算运行时间
            }
        
        @app.get("/api/stats")
        async def get_stats():
            """获取统计数据"""
            # TODO: 实现统计
            return {
                "users": 0,
                "messages": 0,
                "errors": 0,
                "uptime": "0h 0m"
            }
        
        @app.get("/api/plugins")
        async def list_plugins():
            """获取插件列表"""
            # TODO: 从插件系统获取
            return [
                {
                    "name": "maimai_b50",
                    "version": "0.1.0",
                    "description": "B50 成绩查询",
                    "enabled": True
                },
                {
                    "name": "maimai_song",
                    "version": "0.1.0",
                    "description": "单曲查询",
                    "enabled": True
                },
                {
                    "name": "maimai_update",
                    "version": "0.1.0",
                    "description": "更新 B50 到水鱼",
                    "enabled": True
                }
            ]
        
        @app.post("/api/plugins/{name}/toggle")
        async def toggle_plugin(name: str):
            """启用/禁用插件"""
            # TODO: 实现插件切换
            return {"success": True, "enabled": True}
        
        @app.post("/api/plugins/{name}/reload")
        async def reload_plugin(name: str):
            """热重载插件"""
            # TODO: 实现热重载
            return {"success": True}
        
        @app.get("/api/config")
        async def get_config():
            """获取配置"""
            # 返回脱敏配置
            safe_config = {
                "onebot": {
                    "url": self.config.get("onebot", {}).get("url", ""),
                    "access_token": "***" if self.config.get("onebot", {}).get("access_token") else ""
                },
                "web": {
                    "host": self.config.get("web", {}).get("host", "0.0.0.0"),
                    "port": self.config.get("web", {}).get("port", 8080)
                },
                "render": self.config.get("render", {}),
                "log_level": self.config.get("log_level", "INFO")
            }
            return safe_config
        
        @app.put("/api/config")
        async def update_config(new_config: dict):
            """更新配置"""
            # TODO: 保存配置到文件
            return {"success": True}
        
        @app.websocket("/api/logs")
        async def logs_websocket(ws: WebSocket):
            """实时日志推送"""
            await ws.accept()
            self.log_subscribers.append(ws)
            
            try:
                while True:
                    # 保持连接
                    await ws.receive_text()
            except WebSocketDisconnect:
                self.log_subscribers.remove(ws)
        
        # 静态文件 (Vue 构建产物)
        static_path = Path(__file__).parent / "static"
        if static_path.exists():
            app.mount("/", StaticFiles(directory=str(static_path), html=True), name="static")
    
    async def broadcast_log(self, message: str):
        """广播日志消息"""
        for ws in self.log_subscribers[:]:
            try:
                await ws.send_text(message)
            except:
                self.log_subscribers.remove(ws)
    
    async def start(self):
        """启动服务器"""
        logger.info(f"Web 面板启动于 http://{self.host}:{self.port}")
        
        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level="warning"
        )
        server = uvicorn.Server(config)
        await server.serve()
    
    async def stop(self):
        """停止服务器"""
        logger.info("Web 面板已停止")
