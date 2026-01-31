"""
绑定命令
"""
import logging

logger = logging.getLogger("cmd.bind")


async def handle_bind(bot, event: dict, token: str, db, config: dict):
    """
    处理绑定命令
    用法: bind <水鱼Token>
    """
    user_id = str(event["user_id"])
    
    if not token or len(token) < 10:
        await bot.reply(event, "❌ 请提供有效的水鱼 Token\n用法: bind <Token>")
        return
    
    # 保存绑定
    await db.set_user_bind(user_id, df_token=token.strip())
    
    logger.info(f"用户 {user_id} 绑定水鱼 Token")
    await bot.reply(event, "✅ 水鱼 Token 绑定成功！\n现在可以使用 b50 命令查询成绩了。")


async def handle_bind_lx(bot, event: dict, token: str, db, config: dict):
    """
    绑定落雪 Token
    用法: bind.lx <落雪Token>
    """
    user_id = str(event["user_id"])
    
    if not token or len(token) < 10:
        await bot.reply(event, "❌ 请提供有效的落雪 Token")
        return
    
    await db.set_user_bind(user_id, lx_token=token.strip())
    
    logger.info(f"用户 {user_id} 绑定落雪 Token")
    await bot.reply(event, "✅ 落雪 Token 绑定成功！")


async def handle_unbind(bot, event: dict, db, config: dict):
    """
    解绑命令
    """
    user_id = str(event["user_id"])
    
    bind = await db.get_user_bind(user_id)
    if not bind:
        await bot.reply(event, "❌ 你还没有绑定任何账号")
        return
    
    await db.set_user_bind(user_id, df_token=None, lx_token=None)
    await bot.reply(event, "✅ 已解除所有绑定")
