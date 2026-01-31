"""
封面图片服务

从多个源下载歌曲封面，支持启动时预加载
"""
import io
import logging
from pathlib import Path
from typing import Dict, Optional, List

import aiohttp

logger = logging.getLogger("services.cover")

# 封面缓存目录
CACHE_DIR = Path("data/covers")

# 封面源 URL 模板
COVER_SOURCES = [
    "https://www.diving-fish.com/covers/{id}.png",
    "https://assets.lxns.net/maimai/jacket/{id}.png",
    "https://shama.dxrating.net/images/cover/v2/{id}.png",
]

COMMON_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.diving-fish.com/"
}

# 全局封面缓存
_cover_cache: Dict[int, bytes] = {}
_initialized = False


async def download_cover(song_id: int, session: aiohttp.ClientSession = None) -> Optional[bytes]:
    """下载单个歌曲封面"""
    # 检查内存缓存
    if song_id in _cover_cache:
        return _cover_cache[song_id]
    
    # 检查文件缓存
    cache_file = CACHE_DIR / f"{song_id}.png"
    if cache_file.exists():
        data = cache_file.read_bytes()
        _cover_cache[song_id] = data
        return data
    
    # 确保缓存目录存在
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    # 尝试多种 ID 格式
    id_variants = [str(song_id), str(song_id).zfill(5)]
    if song_id > 10000:
        base_id = song_id - 10000
        id_variants.extend([str(base_id), str(base_id).zfill(5)])
    
    # 使用现有 session 或创建新的
    own_session = session is None
    if own_session:
        session = aiohttp.ClientSession()
    
    try:
        for source in COVER_SOURCES:
            for id_str in id_variants:
                url = source.format(id=id_str)
                try:
                    async with session.get(
                        url,
                        headers=COMMON_HEADERS,
                        timeout=aiohttp.ClientTimeout(total=5)
                    ) as resp:
                        if resp.status == 200:
                            data = await resp.read()
                            if len(data) > 100:
                                # 保存到文件和内存缓存
                                cache_file.write_bytes(data)
                                _cover_cache[song_id] = data
                                return data
                except Exception:
                    continue
    finally:
        if own_session:
            await session.close()
    
    return None


async def batch_download_covers(song_ids: list) -> Dict[int, bytes]:
    """批量下载封面"""
    result = {}
    BATCH_SIZE = 10
    
    async with aiohttp.ClientSession() as session:
        for i in range(0, len(song_ids), BATCH_SIZE):
            batch = song_ids[i:i + BATCH_SIZE]
            
            import asyncio
            tasks = [download_cover(sid, session) for sid in batch]
            covers = await asyncio.gather(*tasks, return_exceptions=True)
            
            for sid, cover in zip(batch, covers):
                if isinstance(cover, bytes):
                    result[sid] = cover
    
    logger.info(f"批量下载封面: {len(result)}/{len(song_ids)} 成功")
    return result


async def preload_all_covers():
    """
    启动时预加载所有封面
    
    从水鱼 API 获取歌曲列表，检查并下载缺失的封面
    """
    global _initialized
    
    if _initialized:
        logger.info("封面已初始化，跳过预加载")
        return
    
    logger.info("开始预加载封面...")
    
    # 确保缓存目录存在
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    # 获取现有缓存的歌曲 ID
    cached_ids = set()
    for f in CACHE_DIR.glob("*.png"):
        try:
            cached_ids.add(int(f.stem))
        except ValueError:
            pass
    
    logger.info(f"已缓存 {len(cached_ids)} 个封面")
    
    # 从水鱼获取歌曲列表
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://www.diving-fish.com/api/maimaidxprober/music_data",
                timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status != 200:
                    logger.warning("获取歌曲列表失败")
                    _initialized = True
                    return
                
                music_data = await resp.json()
    except Exception as e:
        logger.warning(f"获取歌曲列表异常: {e}")
        _initialized = True
        return
    
    # 找出缺失的封面
    all_song_ids = []
    for song in music_data:
        song_id = song.get("id")
        if song_id:
            try:
                all_song_ids.append(int(song_id))
            except (ValueError, TypeError):
                pass
    
    missing_ids = [sid for sid in all_song_ids if sid not in cached_ids]
    
    if not missing_ids:
        logger.info(f"所有 {len(all_song_ids)} 个封面已缓存")
        _initialized = True
        return
    
    logger.info(f"需要下载 {len(missing_ids)}/{len(all_song_ids)} 个封面...")
    
    # 批量下载缺失的封面
    await batch_download_covers(missing_ids)
    
    _initialized = True
    logger.info("封面预加载完成")


def get_cover_url(song_id: int) -> str:
    """获取封面 URL（用于 HTML 渲染）"""
    return f"https://www.diving-fish.com/covers/{song_id}.png"


def get_cached_cover(song_id: int) -> Optional[bytes]:
    """从缓存获取封面（同步方法）"""
    if song_id in _cover_cache:
        return _cover_cache[song_id]
    
    cache_file = CACHE_DIR / f"{song_id}.png"
    if cache_file.exists():
        data = cache_file.read_bytes()
        _cover_cache[song_id] = data
        return data
    
    return None


def get_cache_stats() -> dict:
    """获取缓存统计"""
    cached_count = len(list(CACHE_DIR.glob("*.png"))) if CACHE_DIR.exists() else 0
    memory_count = len(_cover_cache)
    
    return {
        "file_cache": cached_count,
        "memory_cache": memory_count,
        "initialized": _initialized
    }
