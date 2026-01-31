"""
Maimai DX 游戏服务器 API

完全复刻原版 eaquira/sdgb 逻辑
使用 httpx 保持与原版一致
"""
import zlib
import json
import hashlib
import time
import logging
from typing import Dict, Any, Optional

import httpx
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

logger = logging.getLogger("api.maimai_server")

# AES 加密参数 (版本 1.53)
AES_KEY = "o2U8F6<adcYl25f_qwx_n]5_qxRcbLN>"
AES_IV = "AL<G:k:X6Vu7@_U]"
OBFUSCATE_PARAM = "LatuAa81"

# 服务器地址
SERVER_URL = "https://maimai-gm.wahlap.com:42081/Maimai2Servlet/"

# 默认配置
DEFAULT_REGION_ID = 1
DEFAULT_PLACE_ID = 1403
DEFAULT_CLIENT_ID = "A63E01C2805"


class AESCrypto:
    """AES-CBC 加解密 (与原版 encrypt.py 一致)"""
    
    def __init__(self, key: str, iv: str):
        self.key = key.encode("utf-8")
        self.iv = iv.encode("utf-8")
    
    def encrypt(self, data: bytes) -> bytes:
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        padded = pad(data, AES.block_size)
        return cipher.encrypt(padded)
    
    def decrypt(self, data: bytes) -> bytes:
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        decrypted = cipher.decrypt(data)
        return unpad(decrypted, AES.block_size)


def get_api_hash(api_name: str) -> str:
    """生成 API 端点哈希 (与原版 get_hash_api 一致)"""
    return hashlib.md5((api_name + "MaimaiChn" + OBFUSCATE_PARAM).encode()).hexdigest()


class MaimaiClient:
    """
    Maimai DX 游戏服务器客户端
    
    完全复刻原版 eaquira/sdgb/sdgb.py 的 MaimaiClient
    """
    
    def __init__(self):
        self.base_url = SERVER_URL
        self.aes = AESCrypto(AES_KEY, AES_IV)
    
    async def call_api(
        self, 
        client: httpx.AsyncClient, 
        api_type: str, 
        data: dict, 
        user_id: int
    ) -> Optional[str]:
        """
        调用游戏服务器 API
        
        与原版完全一致：
        1. JSON 序列化 -> zlib 压缩 -> AES 加密
        2. 发送请求
        3. AES 解密 -> zlib 解压 -> 返回 JSON 字符串
        
        Returns:
            成功返回 JSON 字符串，失败返回 None
        """
        api_hash = get_api_hash(api_type)
        url = f"{self.base_url}{api_hash}"
        
        headers = {
            "User-Agent": f"{api_hash}#{user_id}",
            "Content-Type": "application/json",
            "Mai-Encoding": "1.53",
            "Accept-Encoding": "",
            "Charset": "UTF-8",
            "Content-Encoding": "deflate",
            "Host": "maimai-gm.wahlap.com:42081"
        }
        
        # 序列化 -> 压缩 -> 加密
        json_bytes = json.dumps(data).encode("utf-8")
        compressed = zlib.compress(json_bytes)
        encrypted = self.aes.encrypt(compressed)
        
        try:
            resp = await client.post(url, headers=headers, data=encrypted, timeout=15.0)
            resp.raise_for_status()
            
            encrypted_resp = resp.content
            
            if len(encrypted_resp) == 0:
                logger.info(f"✅ {api_type} 成功（空响应）")
                return "{}"
            
            # 解密 -> 解压
            decrypted = self.aes.decrypt(encrypted_resp)
            decompressed = zlib.decompress(decrypted).decode("utf-8")
            
            logger.info(f"✅ {api_type} 成功")
            return decompressed
            
        except httpx.HTTPStatusError as e:
            logger.error(f"❌ {api_type} HTTP 错误: {e.response.status_code}")
            return None
        except Exception as e:
            logger.error(f"❌ {api_type} 异常: {e}")
            return None


class MaimaiServerAPI:
    """
    Maimai DX 游戏服务器 API 封装
    
    提供高级接口，内部使用 MaimaiClient
    """
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.client = MaimaiClient()
    
    async def fetch_all_user_data(self, user_id: int, token: str) -> Optional[dict]:
        """
        获取用户完整数据
        
        完全复刻原版 get_user_data.py 的逻辑：
        1. GetUserPreviewApi (检查状态，但不阻止)
        2. UserLoginApi
        3. GetUserDataApi
        4. GetUserMusicApi (分页)
        5. UserLogoutApi
        """
        current_time = int(time.time())
        
        async with httpx.AsyncClient(verify=False) as http_client:
            
            # ===== Step 1: 获取用户预览 =====
            preview_data = {
                "userId": user_id,
                "segaIdAuthKey": "",
                "token": token,
                "clientId": DEFAULT_CLIENT_ID
            }
            
            preview_resp = await self.client.call_api(
                http_client, "GetUserPreviewApi", preview_data, user_id
            )
            
            if preview_resp:
                preview = json.loads(preview_resp)
                user_name = preview.get("userName", "Unknown")
                is_login = preview.get("isLogin", False)
                logger.info(f"用户: {user_name}, 在线状态: {is_login}")
                
                if is_login:
                    logger.warning("⚠️ 用户已在其他地方登录，继续尝试...")
            
            # ===== Step 2: 用户登录 =====
            login_data = {
                "userId": user_id,
                "accessCode": "",
                "regionId": DEFAULT_REGION_ID,
                "placeId": DEFAULT_PLACE_ID,
                "clientId": DEFAULT_CLIENT_ID,
                "dateTime": current_time - 600,
                "loginDateTime": current_time,
                "isContinue": False,
                "genericFlag": 0,
                "token": token
            }
            
            login_resp = await self.client.call_api(
                http_client, "UserLoginApi", login_data, user_id
            )
            
            if not login_resp:
                logger.error("登录失败: 无响应")
                return None
            
            login_result = json.loads(login_resp)
            return_code = login_result.get("returnCode", -1)
            
            if return_code != 1:
                if return_code == 106:
                    logger.error("❌ Chime 验证失败 (code: 106)")
                elif return_code == 100:
                    logger.error("❌ 已在他处登录 (code: 100)，需等待超时")
                else:
                    logger.error(f"❌ 登录失败: returnCode={return_code}")
                return None
            
            login_id = login_result.get("loginId")
            logger.info(f"✅ 登录成功: loginId={login_id}")
            
            try:
                # ===== Step 3: 获取用户数据 =====
                user_data_req = {"userId": user_id}
                user_data_resp = await self.client.call_api(
                    http_client, "GetUserDataApi", user_data_req, user_id
                )
                
                user_data = {}
                if user_data_resp:
                    user_data_json = json.loads(user_data_resp)
                    # GetUserDataApi 返回 {"userId": ..., "userData": {...}}
                    user_data = user_data_json.get("userData", {})
                
                # ===== Step 4: 获取用户音乐成绩（分页）=====
                all_music = []
                next_index = 0
                max_count = 50
                
                while True:
                    music_req = {
                        "userId": user_id,
                        "nextIndex": next_index,
                        "maxCount": max_count
                    }
                    
                    music_resp = await self.client.call_api(
                        http_client, "GetUserMusicApi", music_req, user_id
                    )
                    
                    if not music_resp:
                        break
                    
                    music_data = json.loads(music_resp)
                    music_list = music_data.get("userMusicList", [])
                    all_music.extend(music_list)
                    
                    # 检查是否还有更多
                    next_index = music_data.get("nextIndex", 0)
                    if next_index == 0 or len(music_list) < max_count:
                        break
                    
                    logger.info(f"   获取中... 已获取 {len(all_music)} 首")
                
                logger.info(f"✅ 共获取 {len(all_music)} 首乐曲成绩")
                
                return {
                    "userData": user_data,
                    "userMusicList": all_music,
                    "loginId": login_id
                }
            
            finally:
                # ===== Step 5: 用户登出 =====
                # [修复] 使用登录时保存的时间戳
                logout_data = {
                    "userId": user_id,
                    "accessCode": "",
                    "regionId": DEFAULT_REGION_ID,
                    "placeId": DEFAULT_PLACE_ID,
                    "clientId": DEFAULT_CLIENT_ID,
                    "dateTime": current_time,  # 使用登录时的时间戳
                    "type": 1
                }
                
                logout_resp = await self.client.call_api(
                    http_client, "UserLogoutApi", logout_data, user_id
                )
                
                # 打印登出响应以便诊断
                if logout_resp:
                    logger.info(f"登出响应: {logout_resp[:200] if len(logout_resp) > 200 else logout_resp}")
                else:
                    logger.warning("登出响应为空")
