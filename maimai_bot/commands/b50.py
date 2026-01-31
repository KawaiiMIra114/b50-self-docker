"""
B50 查询命令

支持：
1. 自动获取发送者 QQ 号
2. 优先使用公共接口（通过 QQ 号查询）
3. 回退到 Token 查询
"""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("cmd.b50")


async def handle_b50(bot, event: dict, db, config: dict):
    """
    处理 B50 查询命令
    
    用法: b50 [@某人 | QQ号]
    
    流程:
    1. 自动获取发送者 QQ 号
    2. 优先使用公共接口（QQ 号查询，无需 Token）
    3. 如果失败，尝试使用 Token 查询
    4. 渲染并发送图片
    """
    user_id = str(event.get("user_id", ""))
    
    # 获取发送者 QQ 号（从 OneBot 事件中直接获取）
    sender_qq = user_id
    
    await bot.reply(event, "⏳ 正在查询 B50...")
    
    # 尝试方案 1: 使用 QQ 号通过公共接口查询（无需 Token）
    b50_data = None
    try:
        from ..api.divingfish import get_b50_by_qq
        b50_data = await get_b50_by_qq(sender_qq)
        if b50_data:
            logger.info(f"使用公共接口查询成功: QQ={sender_qq}")
    except Exception as e:
        logger.debug(f"公共接口查询失败: {e}")
    
    # 回退方案: 使用 Token 查询
    if not b50_data:
        bind = await db.get_user_bind(user_id)
        if bind and bind.get("df_token"):
            try:
                from ..api.divingfish import get_b50
                b50_data = await get_b50(bind["df_token"], config=config)
                if b50_data:
                    logger.info("使用 Token 查询成功")
            except Exception as e:
                logger.error(f"Token 查询失败: {e}")
    
    if not b50_data:
        await bot.reply(event, "❌ 获取 B50 数据失败\n\n可能原因:\n1. 水鱼未绑定该 QQ 或未公开成绩\n2. 未绑定 Token：请使用 `bind <Token>` 绑定")
        return
    
    # 解析数据
    user_name = b50_data.get("nickname", "Unknown")
    player_rating = b50_data.get("rating", 0)
    
    charts = b50_data.get("charts", {})
    b35_data = charts.get("sd", [])
    b15_data = charts.get("dx", [])
    
    # 渲染
    await _render_and_send(bot, event, user_name, player_rating, b35_data, b15_data)


async def handle_b50_with_target(bot, event: dict, target_qq: str, db, config: dict):
    """
    查询指定 QQ 的 B50
    
    用法: b50 @某人 或 b50 QQ号
    """
    await bot.reply(event, f"⏳ 正在查询 {target_qq} 的 B50...")
    
    # 使用公共接口通过 QQ 号查询
    b50_data = None
    try:
        from ..api.divingfish import get_b50_by_qq
        b50_data = await get_b50_by_qq(target_qq)
    except Exception as e:
        logger.error(f"查询失败: {e}")
    
    if not b50_data:
        await bot.reply(event, "❌ 获取数据失败，可能该用户未在水鱼绑定 QQ 或未公开成绩")
        return
    
    user_name = b50_data.get("nickname", "Unknown")
    player_rating = b50_data.get("rating", 0)
    charts = b50_data.get("charts", {})
    b35_data = charts.get("sd", [])
    b15_data = charts.get("dx", [])
    
    await _render_and_send(bot, event, user_name, player_rating, b35_data, b15_data)


async def _render_and_send(bot, event, user_name, player_rating, b35_data, b15_data):
    """渲染并发送 B50 图片"""
    try:
        # 尝试 Playwright 渲染
        image_bytes = None
        try:
            from ..render.b50_html import render_b50_with_playwright
            image_bytes = await render_b50_with_playwright(
                user_name=user_name,
                player_rating=player_rating,
                b35_data=b35_data,
                b15_data=b15_data
            )
            logger.info("使用 Playwright 渲染成功")
        except Exception as e:
            logger.warning(f"Playwright 渲染失败，回退到 Pillow: {e}")
        
        # 回退到 Pillow
        if not image_bytes:
            all_song_ids = [
                song.get("song_id", song.get("id")) 
                for song in b35_data + b15_data 
                if song.get("song_id") or song.get("id")
            ]
            
            cover_cache = {}
            try:
                from ..services.cover_service import batch_download_covers
                cover_cache = await batch_download_covers(all_song_ids)
            except Exception as e:
                logger.warning(f"封面下载失败: {e}")
            
            from ..render.b50_render import render_b50
            image_bytes = render_b50(
                user_name=user_name,
                player_rating=player_rating,
                b35_data=b35_data,
                b15_data=b15_data,
                cover_cache=cover_cache
            )
        
        await bot.send_image(event, image_bytes)
        logger.info(f"B50 查询成功: {user_name} (Rating: {player_rating})")
    
    except Exception as e:
        logger.error(f"B50 渲染失败: {e}", exc_info=True)
        await bot.reply(event, f"❌ 渲染失败: {str(e)}")
