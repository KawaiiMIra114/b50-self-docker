"""
单曲查询命令
"""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("cmd.song")

# 本地歌曲数据缓存
_music_data_cache: Optional[list] = None


async def get_music_data(config: dict) -> list:
    """获取歌曲数据 (带缓存)"""
    global _music_data_cache
    
    if _music_data_cache is not None:
        return _music_data_cache
    
    from ..api.divingfish import get_music_data as fetch_music_data
    
    try:
        _music_data_cache = await fetch_music_data(config)
        logger.info(f"加载歌曲数据: {len(_music_data_cache)} 首")
        return _music_data_cache
    except Exception as e:
        logger.error(f"获取歌曲数据失败: {e}")
        return []


async def handle_song_by_id(bot, event: dict, song_id: int, db, config: dict):
    """
    通过 ID 查询歌曲
    
    用法: id 123
    """
    user_id = str(event["user_id"])
    
    # 获取歌曲数据
    music_list = await get_music_data(config)
    
    # 查找歌曲
    song_info = None
    for song in music_list:
        if song.get("id") == str(song_id) or song.get("id") == song_id:
            song_info = song
            break
    
    if not song_info:
        await bot.reply(event, f"❌ 未找到 ID 为 {song_id} 的歌曲")
        return
    
    # 获取用户成绩 (如果已绑定)
    user_scores = []
    bind = await db.get_user_bind(user_id)
    
    if bind and bind.get("game_user_id"):
        scores = await db.get_music_scores(bind["game_user_id"])
        user_scores = [s for s in scores if s.get("song_id") == song_id]
    
    # 渲染图片
    from ..render.song_render import render_song_card
    
    image_bytes = render_song_card(
        song_info=song_info,
        user_scores=user_scores
    )
    
    await bot.send_image(event, image_bytes)
    logger.info(f"单曲查询成功: {song_info.get('title')}")


async def handle_song_search(bot, event: dict, keyword: str, db, config: dict):
    """
    搜索歌曲
    
    用法: xxx是什么歌
    """
    keyword = keyword.strip().lower()
    
    if not keyword:
        await bot.reply(event, "❌ 请输入搜索关键词")
        return
    
    # 获取歌曲数据
    music_list = await get_music_data(config)
    
    # 搜索匹配
    matches = []
    for song in music_list:
        title = song.get("title", "").lower()
        artist = song.get("artist", "").lower()
        
        if keyword in title or keyword in artist:
            matches.append(song)
        
        if len(matches) >= 5:
            break
    
    if not matches:
        await bot.reply(event, f"❌ 未找到包含 \"{keyword}\" 的歌曲")
        return
    
    if len(matches) == 1:
        # 直接显示详情
        song_id = int(matches[0].get("id", 0))
        await handle_song_by_id(bot, event, song_id, db, config)
    else:
        # 显示列表
        lines = ["🎵 搜索结果:", ""]
        for i, song in enumerate(matches, 1):
            lines.append(f"{i}. [{song.get('id')}] {song.get('title')} - {song.get('artist')}")
        
        lines.append("")
        lines.append("使用 `id <数字>` 查看详情")
        
        await bot.reply(event, "\n".join(lines))


async def handle_song_alias(bot, event: dict, alias: str, db, config: dict):
    """
    通过别名查询歌曲
    
    TODO: 实现别名系统
    """
    # 先尝试搜索
    await handle_song_search(bot, event, alias, db, config)
