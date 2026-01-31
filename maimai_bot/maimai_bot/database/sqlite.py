"""
SQLite 数据库封装
"""
import aiosqlite
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path

logger = logging.getLogger("database")

# 数据库 Schema
SCHEMA = """
-- 用户绑定表
CREATE TABLE IF NOT EXISTS user_binds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    qq_id TEXT NOT NULL UNIQUE,
    df_token TEXT,
    lx_token TEXT,
    game_user_id INTEGER,
    preferred_source TEXT DEFAULT 'diving-fish',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 游戏用户数据缓存表
CREATE TABLE IF NOT EXISTS user_game_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_user_id INTEGER NOT NULL UNIQUE,
    user_name TEXT,
    player_rating INTEGER,
    raw_data TEXT NOT NULL,
    last_sync_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 乐曲成绩表
CREATE TABLE IF NOT EXISTS music_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_user_id INTEGER NOT NULL,
    song_id INTEGER NOT NULL,
    level_index INTEGER NOT NULL,
    achievement INTEGER NOT NULL,
    dx_score INTEGER,
    fc TEXT,
    fs TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(game_user_id, song_id, level_index)
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_scores_user ON music_scores(game_user_id);
CREATE INDEX IF NOT EXISTS idx_scores_song ON music_scores(song_id);
CREATE INDEX IF NOT EXISTS idx_binds_qq ON user_binds(qq_id);
"""


class Database:
    """异步 SQLite 数据库"""
    
    def __init__(self, path: str):
        self.path = path
        self.conn: Optional[aiosqlite.Connection] = None
    
    async def init(self):
        """初始化数据库"""
        # 确保目录存在
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        
        # 创建表
        await self.conn.executescript(SCHEMA)
        await self.conn.commit()
        
        logger.info(f"数据库初始化完成: {self.path}")
    
    async def close(self):
        """关闭数据库连接"""
        if self.conn:
            await self.conn.close()
            logger.info("数据库连接已关闭")
    
    # ==================== 用户绑定 ====================
    
    async def get_user_bind(self, qq_id: str) -> Optional[Dict[str, Any]]:
        """获取用户绑定信息"""
        async with self.conn.execute(
            "SELECT * FROM user_binds WHERE qq_id = ?",
            (str(qq_id),)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    async def set_user_bind(self, qq_id: str, **kwargs) -> None:
        """设置用户绑定信息"""
        existing = await self.get_user_bind(qq_id)
        
        if existing:
            # 更新
            sets = []
            values = []
            for key, value in kwargs.items():
                if key in ("df_token", "lx_token", "game_user_id", "preferred_source"):
                    sets.append(f"{key} = ?")
                    values.append(value)
            
            if sets:
                sets.append("updated_at = CURRENT_TIMESTAMP")
                values.append(str(qq_id))
                await self.conn.execute(
                    f"UPDATE user_binds SET {', '.join(sets)} WHERE qq_id = ?",
                    values
                )
        else:
            # 插入
            columns = ["qq_id"]
            values = [str(qq_id)]
            for key, value in kwargs.items():
                if key in ("df_token", "lx_token", "game_user_id", "preferred_source"):
                    columns.append(key)
                    values.append(value)
            
            placeholders = ", ".join(["?"] * len(columns))
            await self.conn.execute(
                f"INSERT INTO user_binds ({', '.join(columns)}) VALUES ({placeholders})",
                values
            )
        
        await self.conn.commit()
    
    # ==================== 游戏数据缓存 ====================
    
    async def save_game_data(self, game_user_id: int, user_name: str, player_rating: int, raw_data: str) -> None:
        """保存游戏用户数据"""
        await self.conn.execute(
            """
            INSERT OR REPLACE INTO user_game_cache 
            (game_user_id, user_name, player_rating, raw_data, last_sync_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (game_user_id, user_name, player_rating, raw_data)
        )
        await self.conn.commit()
    
    async def get_game_data(self, game_user_id: int) -> Optional[Dict[str, Any]]:
        """获取游戏用户数据"""
        async with self.conn.execute(
            "SELECT * FROM user_game_cache WHERE game_user_id = ?",
            (game_user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    # ==================== 音乐成绩 ====================
    
    async def save_music_scores(self, game_user_id: int, scores: List[Dict]) -> int:
        """批量保存音乐成绩"""
        count = 0
        for score in scores:
            await self.conn.execute(
                """
                INSERT OR REPLACE INTO music_scores
                (game_user_id, song_id, level_index, achievement, dx_score, fc, fs, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    game_user_id,
                    score["song_id"],
                    score["level_index"],
                    score["achievement"],
                    score.get("dx_score", 0),
                    score.get("fc", ""),
                    score.get("fs", "")
                )
            )
            count += 1
        
        await self.conn.commit()
        return count
    
    async def get_music_scores(self, game_user_id: int) -> List[Dict[str, Any]]:
        """获取用户所有音乐成绩"""
        async with self.conn.execute(
            "SELECT * FROM music_scores WHERE game_user_id = ? ORDER BY song_id, level_index",
            (game_user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_music_scores_count(self, game_user_id: int) -> int:
        """获取用户成绩数量"""
        async with self.conn.execute(
            "SELECT COUNT(*) FROM music_scores WHERE game_user_id = ?",
            (game_user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0
    
    async def get_unique_songs_count(self, game_user_id: int) -> int:
        """获取用户游玩过的不同乐曲数量"""
        async with self.conn.execute(
            "SELECT COUNT(DISTINCT song_id) FROM music_scores WHERE game_user_id = ?",
            (game_user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0
