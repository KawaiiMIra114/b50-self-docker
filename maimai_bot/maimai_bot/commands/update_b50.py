"""
更新 B50 命令
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger("cmd.update_b50")


async def handle_update_b50(bot, event: dict, chime_id: str, db, config: dict):
    """
    处理更新 B50 命令
    
    触发方式:
    1. 命令: ccb <ChimeID>
    2. 私聊发送二维码图片 (自动识别)
    
    流程:
    1. 检查是否已绑定水鱼 Token
    2. 调用 Chime API 认证
    3. 获取游戏服务器数据
    4. 保存到数据库
    5. 转换格式并上传水鱼
    """
    user_id = str(event["user_id"])
    
    # 1. 检查是否已绑定水鱼 Token
    bind = await db.get_user_bind(user_id)
    if not bind or not bind.get("df_token"):
        await bot.reply(event, "❌ 请先使用 `bind <水鱼Token>` 绑定水鱼账号")
        return
    
    df_token = bind["df_token"]
    
    # 验证 ChimeID 格式
    if not chime_id or not chime_id.startswith("SGWCMAID"):
        await bot.reply(event, "❌ 无效的 ChimeID 格式")
        return
    
    await bot.reply(event, "⏳ 正在获取游戏数据，请稍候...")
    
    try:
        # 2. Chime 认证
        from ..api.chime import authenticate_chime
        auth_result = await authenticate_chime(chime_id, config)
        
        if not auth_result:
            await bot.reply(event, "❌ ChimeID 认证失败，可能已过期")
            return
        
        game_user_id = auth_result["userID"]
        token = auth_result["token"]
        
        logger.info(f"Chime 认证成功: userId={game_user_id}")
        
        # 3. 获取游戏数据
        from ..api.maimai_server import MaimaiServerAPI
        server_api = MaimaiServerAPI(config)
        
        game_data = await server_api.fetch_all_user_data(game_user_id, token)
        
        if not game_data:
            await bot.reply(event, "❌ 获取游戏数据失败")
            return
        
        # [修复] userData 已经是提取后的内层数据
        user_data = game_data.get("userData", {})
        user_name = user_data.get("userName", "Unknown")
        player_rating = user_data.get("playerRating", 0)
        
        logger.info(f"获取游戏数据成功: {user_name} (Rating: {player_rating})")
        
        # 4. 保存到数据库
        await db.save_game_data(
            game_user_id=game_user_id,
            user_name=user_name,
            player_rating=player_rating,
            raw_data=json.dumps(game_data)
        )
        
        # 关联游戏用户ID到QQ
        await db.set_user_bind(user_id, game_user_id=game_user_id)
        
        # 保存音乐成绩到本地数据库
        music_scores = _extract_music_scores(game_data)
        saved_count = await db.save_music_scores(game_user_id, music_scores)
        
        # 获取本地数据库统计
        total_scores = await db.get_music_scores_count(game_user_id)
        unique_songs = await db.get_unique_songs_count(game_user_id)
        
        logger.info(f"保存 {saved_count} 条成绩到本地数据库，共 {total_scores} 条 ({unique_songs} 首曲目)")
        
        # 5. 转换格式并上传水鱼
        divingfish_records = _convert_to_divingfish_format(music_scores)
        
        from ..api.divingfish import update_records
        result = await update_records(df_token, divingfish_records, config)
        
        await bot.reply(
            event,
            f"✅ 更新成功！\n"
            f"👤 玩家: {user_name}\n"
            f"🎵 Rating: {player_rating}\n"
            f"📊 本次获取 {len(divingfish_records)} 条成绩\n"
            f"💾 本地数据库: {total_scores} 条成绩 / {unique_songs} 首曲目"
        )
        
    except Exception as e:
        logger.error(f"更新 B50 失败: {e}", exc_info=True)
        await bot.reply(event, f"❌ 更新失败: {str(e)}")


def _extract_music_scores(game_data: dict) -> list:
    """
    从游戏数据中提取音乐成绩
    
    数据结构:
    userMusicList: [
        {
            "userMusicDetailList": [
                {"musicId": 17, "level": 4, "achievement": 971738, ...}
            ],
            "length": 1
        }
    ]
    
    注意: musicId 在 userMusicDetailList 内部的每个 detail 中！
    """
    scores = []
    
    user_music_list = game_data.get("userMusicList", [])
    
    # 调试日志
    logger.info(f"[DEBUG] userMusicList 长度: {len(user_music_list)}")
    if user_music_list:
        first_item = user_music_list[0]
        logger.info(f"[DEBUG] 第一条数据 keys: {list(first_item.keys())}")
        logger.info(f"[DEBUG] 第一条数据: {json.dumps(first_item, ensure_ascii=False)[:300]}")
    
    for music in user_music_list:
        # [修复] musicId 在 detail 内部，不是外层
        detail_list = music.get("userMusicDetailList", [])
        
        for detail in detail_list:
            song_id = detail.get("musicId")  # [修复] 从 detail 获取 musicId
            
            # 跳过无效的 song_id
            if not song_id:
                continue
            
            scores.append({
                "song_id": song_id,
                "level_index": detail.get("level", 0),
                "achievement": detail.get("achievement", 0),
                "dx_score": detail.get("deluxscoreMax", 0),
                "fc": _convert_fc(detail.get("comboStatus", 0)),
                "fs": _convert_fs(detail.get("syncStatus", 0))
            })
    
    logger.info(f"[DEBUG] 提取出 {len(scores)} 条成绩")
    return scores


def _convert_fc(status: int) -> str:
    """转换 Full Combo 状态"""
    mapping = {0: "", 1: "fc", 2: "fcp", 3: "ap", 4: "app"}
    return mapping.get(status, "")


def _convert_fs(status: int) -> str:
    """
    转换 Full Sync 状态
    0 = 无
    1 = FS (Full Sync)
    2 = FS+ (Full Sync Plus)
    3 = FSD (Full Sync DX)
    4 = FSD+ (Full Sync DX Plus)
    5 = 无（Solo Play，没有协奏）
    """
    mapping = {0: "", 1: "fs", 2: "fsp", 3: "fsd", 4: "fsdp", 5: ""}
    return mapping.get(status, "")


def _convert_to_divingfish_format(scores: list) -> list:
    """
    转换为水鱼查分器格式
    
    水鱼 API 格式 (必需字段):
    - achievements: 成绩（小数，如 101.0000）
    - dxScore: DX 分数
    - fc: "", "fc", "fcp", "ap", "app"
    - fs: "", "fs", "fsp", "fsd", "fsdp"
    - level_index: 难度索引 (0-4)
    - title 或 song_id: 歌曲标题或 ID (二选一)
    - type: "SD" 或 "DX"
    """
    records = []
    
    for score in scores:
        # 游戏返回的 achievement 是整数（如 1010000），需要除以 10000 转换为小数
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
