"""
二维码图片识别
"""
import io
import logging
from typing import Optional

import aiohttp
from PIL import Image

logger = logging.getLogger("qrcode")


async def extract_qrcode_from_url(url: str) -> Optional[str]:
    """从图片 URL 解码二维码"""
    try:
        from pyzbar.pyzbar import decode
    except ImportError:
        logger.error("pyzbar 未安装，请运行: pip install pyzbar")
        return None
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    logger.warning(f"下载图片失败: HTTP {resp.status}")
                    return None
                
                data = await resp.read()
        
        # 解码图片
        img = Image.open(io.BytesIO(data))
        
        # 识别二维码
        results = decode(img)
        
        if results:
            content = results[0].data.decode("utf-8")
            logger.info(f"识别到二维码: {content[:30]}...")
            return content
        
        return None
    
    except Exception as e:
        logger.error(f"二维码识别失败: {e}")
        return None


async def extract_qrcode_from_bytes(data: bytes) -> Optional[str]:
    """从图片字节数据解码二维码"""
    try:
        from pyzbar.pyzbar import decode
    except ImportError:
        return None
    
    try:
        img = Image.open(io.BytesIO(data))
        results = decode(img)
        
        if results:
            return results[0].data.decode("utf-8")
        return None
    except Exception as e:
        logger.error(f"二维码识别失败: {e}")
        return None
