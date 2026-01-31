"""
单曲查询图片渲染 (Pillow)
"""
import io
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger("render.song")

# 复用 b50_render 的颜色和字体配置
from .b50_render import COLORS, get_font, get_rank_text, get_level_color


def render_song_card(
    song_info: Dict[str, Any],
    user_scores: List[Dict[str, Any]] = None,
    cover_image: Image.Image = None
) -> bytes:
    """
    渲染单曲查询卡片
    
    Args:
        song_info: 歌曲信息 (id, title, artist, bpm, ds, level)
        user_scores: 用户在各难度的成绩
        cover_image: 封面图片
    
    Returns:
        PNG 图片字节数据
    """
    # 卡片尺寸
    WIDTH = 600
    HEIGHT = 400
    PADDING = 20
    
    img = Image.new("RGB", (WIDTH, HEIGHT), COLORS["background"])
    draw = ImageDraw.Draw(img)
    
    # === 顶部渐变背景 ===
    header_height = 120
    for i in range(header_height):
        alpha = i / header_height
        color = tuple(int(COLORS["primary"][j] * (1 - alpha * 0.3)) for j in range(3))
        draw.line([(0, i), (WIDTH, i)], fill=color)
    
    # === 封面 ===
    cover_size = 100
    cover_x = PADDING
    cover_y = 10
    
    if cover_image:
        cover_resized = cover_image.resize((cover_size, cover_size))
        img.paste(cover_resized, (cover_x, cover_y))
    else:
        draw.rounded_rectangle(
            [cover_x, cover_y, cover_x + cover_size, cover_y + cover_size],
            radius=10,
            fill=COLORS["primary_light"]
        )
        # ID 文字
        font_id = get_font(24, bold=True)
        song_id = str(song_info.get("id", "?"))
        draw.text((cover_x + 30, cover_y + 35), song_id, fill=COLORS["white"], font=font_id)
    
    # === 歌曲信息 ===
    info_x = cover_x + cover_size + 20
    
    # 标题
    font_title = get_font(24, bold=True)
    title = song_info.get("title", "Unknown")
    if len(title) > 20:
        title = title[:19] + "..."
    draw.text((info_x, cover_y + 5), title, fill=COLORS["white"], font=font_title)
    
    # 艺术家
    font_artist = get_font(14)
    artist = song_info.get("artist", "Unknown")
    if len(artist) > 30:
        artist = artist[:29] + "..."
    draw.text((info_x, cover_y + 35), artist, fill=(200, 200, 200), font=font_artist)
    
    # BPM 和 ID
    font_meta = get_font(12)
    bpm = song_info.get("bpm", "?")
    song_id = song_info.get("id", "?")
    draw.text((info_x, cover_y + 55), f"BPM: {bpm}  |  ID: {song_id}", fill=(180, 180, 180), font=font_meta)
    
    # === 难度信息 ===
    difficulty_y = header_height + 20
    difficulties = ["Basic", "Advanced", "Expert", "Master", "Re:MASTER"]
    ds_list = song_info.get("ds", [0, 0, 0, 0, 0])
    level_list = song_info.get("level", ["", "", "", "", ""])
    
    font_diff_name = get_font(14, bold=True)
    font_diff_level = get_font(20, bold=True)
    font_score = get_font(12)
    
    for i, (diff_name, ds, level) in enumerate(zip(difficulties, ds_list, level_list)):
        if not level:
            continue
        
        col = i % 3
        row = i // 3
        
        box_x = PADDING + col * 190
        box_y = difficulty_y + row * 80
        box_width = 180
        box_height = 70
        
        diff_color = get_level_color(i)
        
        # 难度卡片背景
        draw.rounded_rectangle(
            [box_x, box_y, box_x + box_width, box_y + box_height],
            radius=10,
            fill=COLORS["card_bg"]
        )
        
        # 左侧颜色条
        draw.rectangle([box_x, box_y, box_x + 6, box_y + box_height], fill=diff_color)
        
        # 难度名称
        draw.text((box_x + 14, box_y + 8), diff_name, fill=diff_color, font=font_diff_name)
        
        # 等级
        draw.text((box_x + 14, box_y + 28), f"Lv.{level}", fill=COLORS["text"], font=font_diff_level)
        
        # 定数
        draw.text((box_x + 100, box_y + 35), f"({ds})", fill=COLORS["text_secondary"], font=font_score)
        
        # 用户成绩 (如果有)
        if user_scores:
            for score in user_scores:
                if score.get("level_index") == i:
                    ach = score.get("achievement", 0)
                    ach_text = f"{ach / 10000:.4f}%"
                    rank = get_rank_text(ach)
                    draw.text((box_x + 14, box_y + 52), f"{ach_text} {rank}", fill=COLORS["primary"], font=font_score)
                    break
    
    # === 底部水印 ===
    font_footer = get_font(10)
    draw.text(
        (WIDTH - PADDING - 150, HEIGHT - 25),
        "Maimai Bot",
        fill=COLORS["text_secondary"],
        font=font_footer
    )
    
    # 导出
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", quality=95)
    buffer.seek(0)
    
    logger.info(f"单曲卡片渲染完成: {song_info.get('title', 'Unknown')}")
    return buffer.getvalue()
