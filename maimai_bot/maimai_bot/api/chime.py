"""
Chime 认证 API

移植自: sdgb/chime.py
"""
import hashlib
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional

import aiohttp
import pytz

logger = logging.getLogger("api.chime")

# 默认 Keychip ID (可在配置中覆盖)
DEFAULT_KEYCHIP_ID = "A63E01C28055905"

# Chime 认证密钥
CHIME_SECRET = "XcW5FW4cPArBXEk4vzKz3CIrMuA5EVVW"

# AIME 服务器地址
AIME_API_URL = "http://ai.sys-allnet.cn/wc_aime/api/get_data"


async def authenticate_chime(qr_code: str, config: dict = None) -> Optional[Dict[str, Any]]:
    """
    使用 ChimeID (QR 码) 进行认证
    
    Args:
        qr_code: ChimeID 字符串 (84位，格式: SGWCMAID + 时间戳 + 64位hex)
        config: 配置 (可选)
    
    Returns:
        {"userID": int, "token": str} 或 None
    """
    # 提取有效部分 (最后64位)
    if len(qr_code) > 64:
        qr_code = qr_code[-64:]
    
    # 获取 Keychip ID
    keychip_id = DEFAULT_KEYCHIP_ID
    if config and "maimai" in config:
        keychip_id = config["maimai"].get("keychip_id", DEFAULT_KEYCHIP_ID)
    
    # 生成时间戳 (东京时区)
    tokyo_tz = pytz.timezone("Asia/Tokyo")
    time_stamp = datetime.now(tokyo_tz).strftime("%y%m%d%H%M%S")
    
    # 生成认证密钥
    auth_key = hashlib.sha256(
        (keychip_id + time_stamp + CHIME_SECRET).encode("UTF-8")
    ).hexdigest().upper()
    
    # 构造请求参数
    params = {
        "chipID": keychip_id,
        "openGameID": "MAID",
        "key": auth_key,
        "qrCode": qr_code,
        "timestamp": time_stamp
    }
    
    headers = {
        "Content-Type": "application/json",
        "Connection": "Keep-Alive",
        "Host": "ai.sys-allnet.cn",
        "User-Agent": "WC_AIME_LIB"
    }
    
    logger.info(f"正在进行 Chime 认证...")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                AIME_API_URL,
                data=json.dumps(params, separators=(",", ":")),
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status != 200:
                    logger.error(f"Chime 认证失败: HTTP {resp.status}")
                    return None
                
                result = await resp.json()
                
                # 检查返回结果
                if "userID" in result:
                    logger.info(f"Chime 认证成功: userID={result['userID']}")
                    return result
                else:
                    logger.error(f"Chime 认证失败: {result}")
                    return None
    
    except aiohttp.ClientError as e:
        logger.error(f"Chime 认证网络错误: {e}")
        return None
    except Exception as e:
        logger.error(f"Chime 认证异常: {e}")
        return None
