"""
水鱼查分器 API
"""
import json
import logging
from typing import Dict, Any, List, Optional

import aiohttp

logger = logging.getLogger("api.divingfish")

BASE_URL = "https://www.diving-fish.com/api/maimaidxprober"

COMMON_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


async def get_b50_by_qq(qq: str) -> Optional[Dict[str, Any]]:
    """
    通过 QQ 号获取 B50 数据（公共接口，无需 Token）
    
    这个接口只需要用户在水鱼上绑定了 QQ 并公开成绩
    
    API: POST /query/player
    """
    url = f"{BASE_URL}/query/player"
    
    payload = {
        "qq": str(qq).strip(),
        "b50": True
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url, 
                json=payload, 
                headers=COMMON_HEADERS,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    logger.info(f"公共接口查询成功: QQ={qq}")
                    return data
                elif resp.status == 403:
                    logger.debug(f"用户 {qq} 未公开成绩或未绑定")
                    return None
                else:
                    text = await resp.text()
                    logger.warning(f"公共接口查询失败: {resp.status} - {text[:100]}")
                    return None
    except Exception as e:
        logger.error(f"公共接口请求异常: {e}")
        return None


async def fetch_user_records(token: str) -> Optional[Dict[str, Any]]:
    """
    获取用户所有成绩记录
    
    [关键] 这个接口可以返回 username，用于后续 B50 查询
    
    API: GET /player/records
    """
    url = f"{BASE_URL}/player/records"
    
    headers = {
        **COMMON_HEADERS,
        "Import-Token": token.strip()
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            if resp.status != 200:
                text = await resp.text()
                logger.warning(f"获取用户记录失败: {resp.status} - {text[:100]}")
                return None
            
            return await resp.json()


async def get_b50(token: str, qq: Optional[str] = None, config: dict = None) -> Dict[str, Any]:
    """
    获取 B50 数据
    
    [关键差异修复]:
    - 如果提供了 QQ，使用 QQ 查询
    - 如果没有提供 QQ，先调用 /player/records 获取 username，再用 username 查询
    
    Args:
        token: Import-Token
        qq: 可选的 QQ 号
        config: 配置
    
    Returns:
        B50 数据
    """
    url = f"{BASE_URL}/query/player"
    
    headers = {
        **COMMON_HEADERS,
        "Import-Token": token.strip()
    }
    
    payload = {"b50": "1"}
    
    # 1. 参数准备
    if qq and qq.strip():
        payload["qq"] = qq.strip()
    else:
        # [关键修复] 没有 QQ 时，需要先获取 username
        logger.info("未提供 QQ，正在通过 Token 获取 username...")
        
        records = await fetch_user_records(token)
        if records and records.get("username"):
            username = records["username"]
            logger.info(f"获取到 username: {username}")
            payload["username"] = username
        else:
            logger.warning("无法获取 username，尝试直接查询（可能失败）")
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as resp:
            if resp.status == 403:
                # 可能需要同意协议，尝试自动签署
                logger.warning("收到 403，尝试自动签署协议...")
                signed = await _try_sign_agreement(session, token)
                
                if signed:
                    # 重试
                    async with session.post(url, json=payload, headers=headers) as retry_resp:
                        if retry_resp.status == 200:
                            return await retry_resp.json()
                        text = await retry_resp.text()
                        raise RuntimeError(f"协议签署后仍失败 ({retry_resp.status}): {text[:100]}")
                else:
                    raise RuntimeError("需要同意水鱼用户协议，请访问 diving-fish.com 完成")
            
            if resp.status != 200:
                text = await resp.text()
                raise RuntimeError(f"API 错误 ({resp.status}): {text[:100]}")
            
            return await resp.json()


async def _try_sign_agreement(session: aiohttp.ClientSession, token: str) -> bool:
    """尝试自动签署用户协议"""
    url = f"{BASE_URL}/player/agreement"
    headers = {
        **COMMON_HEADERS,
        "Import-Token": token.strip()
    }
    
    # 检查是否已签署
    try:
        async with session.get(url, headers=headers) as resp:
            if resp.status == 200:
                logger.info("协议已签署")
                return True
    except:
        pass
    
    # 尝试签署
    try:
        payload = {"accept_agreement": "true"}  # 必须是字符串 "true"
        async with session.post(url, json=payload, headers=headers) as resp:
            if resp.status == 200:
                logger.info("协议签署成功")
                return True
    except Exception as e:
        logger.error(f"签署协议失败: {e}")
    
    return False


async def get_music_data(config: dict = None) -> List[Dict]:
    """获取所有歌曲数据"""
    url = f"{BASE_URL}/music_data"
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=20)) as resp:
            if resp.status != 200:
                raise RuntimeError(f"获取歌曲数据失败: {resp.status}")
            return await resp.json()


async def get_single_record(
    qq: str = None,
    username: str = None,
    music_id: int = None,
    dev_token: str = None,
    config: dict = None
) -> Optional[List[Dict]]:
    """
    获取用户的单曲成绩信息
    
    API: POST /dev/player/record
    需要 Developer-Token
    
    Args:
        qq: 用户 QQ 号 (qq 或 username 二选一)
        username: 水鱼用户名
        music_id: 歌曲 ID
        dev_token: Developer-Token
        config: 配置 (可从 config 中读取 dev_token)
    
    Returns:
        成绩列表 (包含该歌曲所有难度的成绩)
    """
    url = f"{BASE_URL}/dev/player/record"
    
    # 获取 dev_token
    if not dev_token and config:
        dev_token = config.get("divingfish", {}).get("dev_token", "")
    
    if not dev_token:
        logger.warning("未配置 Developer-Token，无法查询单曲成绩")
        return None
    
    headers = {
        **COMMON_HEADERS,
        "Developer-Token": dev_token.strip()
    }
    
    # 构建请求体
    payload = {"music_id": music_id}
    if qq:
        payload["qq"] = str(qq).strip()
    elif username:
        payload["username"] = username.strip()
    else:
        logger.error("必须提供 qq 或 username")
        return None
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    logger.info(f"单曲查询成功: music_id={music_id}")
                    return data
                elif resp.status == 400:
                    text = await resp.text()
                    logger.debug(f"用户不存在或无成绩: {text}")
                    return None
                elif resp.status == 403:
                    logger.warning("Developer-Token 无效")
                    return None
                else:
                    text = await resp.text()
                    logger.warning(f"单曲查询失败: {resp.status} - {text[:100]}")
                    return None
    except Exception as e:
        logger.error(f"单曲查询异常: {e}")
        return None


async def update_records(token: str, records: List[Dict], config: dict = None) -> Dict[str, Any]:
    """
    上传成绩到水鱼查分器
    
    API: POST /player/update_records
    
    [关键] 水鱼 API 使用 title + type 来查找歌曲，不支持 song_id！
    所以我们需要先获取歌曲数据，建立 song_id -> title 的映射。
    
    Args:
        token: Import-Token
        records: 成绩列表（包含 song_id）
        config: 配置
    
    Returns:
        API 响应
    """
    if not records:
        logger.warning("没有成绩可上传")
        return {"message": "no records to upload"}
    
    # 1. 获取水鱼歌曲数据，建立 song_id -> (title, type) 映射
    logger.info("正在获取水鱼歌曲数据...")
    try:
        music_data = await get_music_data(config)
        # 建立 id -> {title, type} 映射
        id_to_music = {}
        for song in music_data:
            song_id = song.get("id")
            title = song.get("title")
            song_type = song.get("type")  # "SD" 或 "DX"
            if song_id and title:
                id_to_music[song_id] = {"title": title, "type": song_type}
        logger.info(f"歌曲数据加载完成: {len(id_to_music)} 首")
    except Exception as e:
        logger.error(f"获取歌曲数据失败: {e}")
        raise RuntimeError(f"无法获取水鱼歌曲数据: {e}")
    
    # 2. 将成绩转换为水鱼格式（使用 title 替代 song_id）
    converted_records = []
    skipped = 0
    for record in records:
        song_id = record.get("song_id")
        music_info = id_to_music.get(song_id)
        
        if not music_info:
            # 尝试查找 DX 版本（ID + 10000）或 SD 版本（ID - 10000）
            if song_id >= 10000:
                music_info = id_to_music.get(song_id - 10000)
            else:
                music_info = id_to_music.get(song_id + 10000)
        
        if not music_info:
            skipped += 1
            continue
        
        converted_records.append({
            "title": music_info["title"],
            "type": music_info["type"],
            "level_index": record.get("level_index"),
            "achievements": record.get("achievements"),
            "fc": record.get("fc", ""),
            "fs": record.get("fs", ""),
            "dxScore": record.get("dxScore", 0)
        })
    
    if skipped > 0:
        logger.warning(f"跳过 {skipped} 条无法匹配的成绩")
    
    if not converted_records:
        logger.warning("转换后没有可上传的成绩")
        return {"message": "no valid records to upload"}
    
    logger.info(f"正在上传 {len(converted_records)} 条成绩到水鱼...")
    if converted_records:
        sample = converted_records[0]
        logger.info(f"数据样例: title={sample.get('title')}, type={sample.get('type')}, "
                   f"level_index={sample.get('level_index')}, achievements={sample.get('achievements')}")
    
    url = f"{BASE_URL}/player/update_records"
    headers = {
        **COMMON_HEADERS,
        "Import-Token": token.strip()
    }
    
    # 3. 分批上传（每批 100 条）
    BATCH_SIZE = 100
    total_batches = (len(converted_records) + BATCH_SIZE - 1) // BATCH_SIZE
    total_updates = 0
    total_creates = 0
    
    async with aiohttp.ClientSession() as session:
        for batch_idx in range(total_batches):
            start = batch_idx * BATCH_SIZE
            end = min(start + BATCH_SIZE, len(converted_records))
            batch = converted_records[start:end]
            
            logger.info(f"上传第 {batch_idx + 1}/{total_batches} 批 ({len(batch)} 条)")
            
            async with session.post(url, json=batch, headers=headers) as resp:
                text = await resp.text()
                
                if resp.status == 403:
                    raise RuntimeError("Token 无效或需要同意用户协议")
                
                if resp.status == 500:
                    logger.error(f"服务器内部错误")
                    logger.error(f"本批第一条数据: {json.dumps(batch[0], ensure_ascii=False)}")
                    raise RuntimeError(f"水鱼服务器内部错误 (500)")
                
                if resp.status != 200:
                    raise RuntimeError(f"上传失败 ({resp.status}): {text[:200]}")
                
                try:
                    result = json.loads(text)
                    total_updates += result.get("updates", 0)
                    total_creates += result.get("creates", 0)
                except:
                    pass
    
    logger.info(f"上传完成: 更新 {total_updates} 条, 新增 {total_creates} 条")
    return {"message": "success", "updates": total_updates, "creates": total_creates}


