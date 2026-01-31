"""
CBD 命令 - 从本地数据库上传成绩到水鱼

用于处理以下场景：
1. ccb 获取成绩成功但上传水鱼失败
2. 需要重新上传本地缓存的成绩
"""
import logging
from typing import Dict, Any

logger = logging.getLogger("cmd.cbd")


async def handle_upload_local(bot, event: dict, db, config: dict):
    """
    处理 cbd 命令 - 上传本地数据库成绩到水鱼
    
    触发方式:
    - 命令: cbd
    
    流程:
    1. 检查是否已绑定水鱼 Token 和游戏用户 ID
    2. 从本地数据库读取成绩
    3. 转换格式并上传水鱼
    """
    user_id = str(event["user_id"])
    
    # 1. 检查绑定信息
    bind = await db.get_user_bind(user_id)
    if not bind:
        await bot.reply(event, "❌ 请先使用 `bind <水鱼Token>` 绑定水鱼账号")
        return
    
    df_token = bind.get("df_token")
    game_user_id = bind.get("game_user_id")
    
    if not df_token:
        await bot.reply(event, "❌ 请先使用 `bind <水鱼Token>` 绑定水鱼账号")
        return
    
    if not game_user_id:
        await bot.reply(event, "❌ 请先使用 `ccb <ChimeID>` 获取游戏数据")
        return
    
    await bot.reply(event, "⏳ 正在从本地数据库读取成绩...")
    
    try:
        # 2. 获取本地数据库统计
        total_scores = await db.get_music_scores_count(game_user_id)
        unique_songs = await db.get_unique_songs_count(game_user_id)
        
        if total_scores == 0:
            await bot.reply(event, "❌ 本地数据库没有成绩记录，请先使用 `ccb <ChimeID>` 获取数据")
            return
        
        # 3. 读取本地成绩
        local_scores = await db.get_music_scores(game_user_id)
        
        logger.info(f"从本地数据库读取 {len(local_scores)} 条成绩")
        
        # 4. 转换为水鱼格式
        divingfish_records = _convert_to_divingfish_format(local_scores)
        
        # 5. 上传到水鱼
        from ..api.divingfish import update_records
        result = await update_records(df_token, divingfish_records, config)
        
        await bot.reply(
            event,
            f"✅ 上传成功！\n"
            f"📊 已上传 {len(divingfish_records)} 条成绩\n"
            f"💾 本地数据库: {total_scores} 条成绩 / {unique_songs} 首曲目"
        )
        
    except Exception as e:
        logger.error(f"上传本地成绩失败: {e}", exc_info=True)
        await bot.reply(event, f"❌ 上传失败: {str(e)}")


def _convert_to_divingfish_format(scores: list) -> list:
    """
    转换本地数据库成绩为水鱼格式
    
    本地数据库格式:
    - song_id, level_index, achievement (整数), dx_score, fc, fs
    
    水鱼格式 (必需字段):
    - song_id, level_index, achievements (小数), dxScore, fc, fs, type
    """
    records = []
    
    for score in scores:
        # 转换 achievement 为小数
        achievement = score.get("achievement", 0)
        if achievement > 10000:  # 原始格式是整数
            achievement = achievement / 10000
        
        song_id = score["song_id"]
        
        # [关键] 根据 song_id 判断 type
        # song_id >= 10000 为 DX 谱，否则为 SD 谱
        song_type = "DX" if song_id >= 10000 else "SD"
        
        records.append({
            "song_id": song_id,
            "level_index": score["level_index"],
            "achievements": achievement,
            "fc": score.get("fc", ""),
            "fs": score.get("fs", ""),
            "dxScore": score.get("dx_score", 0),
            "type": song_type  # [新增] 必需字段
        })
    
    return records
