"""
B50 图片渲染 (Pillow 改进版)

支持封面图片、更好的视觉效果
"""
import io
import logging
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

from PIL import Image, ImageDraw, ImageFont, ImageFilter

logger = logging.getLogger("render.b50")

# 颜色定义 (橄榄绿 Material You 主题)
COLORS = {
    "background": (240, 241, 232),    # #F0F1E8 淡橄榄
    "header_bg": (89, 100, 41),       # #596429 橄榄绿
    "primary": (89, 100, 41),         # #596429 橄榄绿
    "primary_light": (139, 154, 75),  # #8B9A4B
    "text": (28, 27, 31),             # #1C1B1F
    "text_secondary": (100, 100, 100),
    "white": (255, 255, 255),
    "card_bg": (255, 255, 255),
    
    # 难度颜色
    "basic": (34, 197, 94),           # 绿色
    "advanced": (251, 191, 36),       # 黄色
    "expert": (239, 68, 68),          # 红色
    "master": (168, 85, 247),         # 紫色
    "remaster": (244, 114, 182),      # 粉色
    
    # Rank 颜色
    "sssp": (255, 100, 100),          # 粉红
    "sss": (255, 215, 0),             # 金色
    "ssp": (255, 215, 0),
    "ss": (255, 200, 100),
    "sp": (192, 192, 192),
    "s": (192, 192, 192),
    
    # 标签颜色
    "old_pill": (87, 96, 111),        # 灰蓝
    "new_pill": (255, 71, 87),        # 红色
    "dx_badge": (234, 88, 12),        # 橙色
    "sd_badge": (100, 116, 139),      # 灰蓝
}

# 字体路径 (按优先级排序)
FONT_PATHS = [
    # Linux - Noto CJK 字体 (Docker 推荐)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    # Linux - 其他中文字体
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    # Windows
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    # macOS
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    # 默认回退
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """获取字体"""
    for path in FONT_PATHS:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    # 如果所有字体都失败，返回默认字体
    logger.warning("未找到合适的字体，使用默认字体")
    return ImageFont.load_default()


def get_rank_text(achievement: float) -> str:
    """根据达成率获取 Rank 文字"""
    if achievement >= 100.5:
        return "SSS+"
    elif achievement >= 100.0:
        return "SSS"
    elif achievement >= 99.5:
        return "SS+"
    elif achievement >= 99.0:
        return "SS"
    elif achievement >= 98.0:
        return "S+"
    elif achievement >= 97.0:
        return "S"
    elif achievement >= 94.0:
        return "AAA"
    elif achievement >= 90.0:
        return "AA"
    elif achievement >= 80.0:
        return "A"
    else:
        return "B"


def get_rank_color(rank: str) -> Tuple[int, int, int]:
    """获取 Rank 徽章颜色"""
    colors = {
        "SSS+": (255, 100, 150),
        "SSS": (255, 215, 0),
        "SS+": (255, 215, 0),
        "SS": (255, 200, 100),
        "S+": (192, 192, 192),
        "S": (192, 192, 192),
        "AAA": (180, 180, 100),
        "AA": (150, 150, 100),
        "A": (128, 128, 128),
        "B": (100, 100, 100),
    }
    return colors.get(rank, (128, 128, 128))


def get_level_color(level_index: int) -> Tuple[int, int, int]:
    """获取难度颜色"""
    colors = [
        COLORS["basic"],      # 0: Basic
        COLORS["advanced"],   # 1: Advanced
        COLORS["expert"],     # 2: Expert
        COLORS["master"],     # 3: Master
        COLORS["remaster"],   # 4: Re:MASTER
    ]
    return colors[min(level_index, len(colors) - 1)]


def render_song_card(
    draw: ImageDraw.Draw,
    img: Image.Image,
    x: int, y: int,
    width: int, height: int,
    song_data: Dict[str, Any],
    rank: int,
    cover_image: Optional[Image.Image] = None
) -> None:
    """绘制单个歌曲卡片"""
    
    # 卡片背景 (白色圆角矩形)
    card_radius = 10
    draw.rounded_rectangle(
        [x, y, x + width, y + height],
        radius=card_radius,
        fill=COLORS["card_bg"]
    )
    
    # 难度颜色侧边条
    level_index = song_data.get("level_index", 0)
    level_color = get_level_color(level_index)
    draw.rectangle([x, y, x + 6, y + height], fill=level_color)
    
    # 封面
    cover_size = 80
    cover_x = x + 8
    cover_y = y + 10
    
    if cover_image:
        try:
            cover_resized = cover_image.resize((cover_size, cover_size), Image.Resampling.LANCZOS)
            img.paste(cover_resized, (cover_x, cover_y))
        except Exception:
            draw.rounded_rectangle(
                [cover_x, cover_y, cover_x + cover_size, cover_y + cover_size],
                radius=6,
                fill=COLORS["primary_light"]
            )
    else:
        draw.rounded_rectangle(
            [cover_x, cover_y, cover_x + cover_size, cover_y + cover_size],
            radius=6,
            fill=COLORS["primary_light"]
        )
    
    # 排名标签
    font_rank = get_font(11, bold=True)
    rank_text = f"#{rank}"
    draw.rounded_rectangle([cover_x + 4, cover_y + 4, cover_x + 30, cover_y + 20], radius=3, fill=(0, 0, 0, 180))
    draw.text((cover_x + 7, cover_y + 4), rank_text, fill=COLORS["white"], font=font_rank)
    
    # 右侧信息区域
    info_x = cover_x + cover_size + 10
    info_y = cover_y
    
    # 歌曲标题
    font_title = get_font(13, bold=True)
    title = song_data.get("title", "Unknown")
    if len(title) > 14:
        title = title[:13] + "..."
    draw.text((info_x, info_y), title, fill=COLORS["text"], font=font_title)
    
    # DX/SD 标签
    chart_type = song_data.get("type", "SD")
    type_color = COLORS["dx_badge"] if chart_type == "DX" else COLORS["sd_badge"]
    font_type = get_font(9, bold=True)
    type_x = x + width - 30
    draw.rounded_rectangle([type_x, info_y, type_x + 24, info_y + 14], radius=3, fill=type_color)
    draw.text((type_x + 4, info_y + 1), chart_type, fill=COLORS["white"], font=font_type)
    
    # 达成率
    achievement = song_data.get("achievements", song_data.get("achievement", 0))
    if isinstance(achievement, (int, float)):
        if achievement > 1000:  # 万分比格式
            achievement = achievement / 10000
        ach_text = f"{achievement:.4f}%"
    else:
        ach_text = "0.0000%"
    
    font_ach = get_font(16, bold=True)
    draw.text((info_x, info_y + 20), ach_text, fill=COLORS["text"], font=font_ach)
    
    # Rank 徽章
    rank_str = get_rank_text(achievement if isinstance(achievement, float) else 0)
    rank_color = get_rank_color(rank_str)
    font_rank_badge = get_font(10, bold=True)
    badge_x = info_x + 100
    draw.rounded_rectangle([badge_x, info_y + 22, badge_x + 32, info_y + 36], radius=3, fill=rank_color)
    draw.text((badge_x + 4, info_y + 23), rank_str, fill=COLORS["white"], font=font_rank_badge)
    
    # 底部信息：难度等级和 Rating
    bottom_y = info_y + 50
    
    # 难度等级
    ds = song_data.get("ds", song_data.get("level", "0"))
    if isinstance(ds, (int, float)):
        level_text = f"Lv.{ds:.1f}" if isinstance(ds, float) else f"Lv.{ds}"
    else:
        level_text = f"Lv.{ds}"
    
    font_level = get_font(10, bold=True)
    draw.rounded_rectangle([info_x, bottom_y, info_x + 45, bottom_y + 16], radius=4, fill=level_color)
    draw.text((info_x + 4, bottom_y + 2), level_text, fill=COLORS["white"], font=font_level)
    
    # FC/FS 徽章
    fc = song_data.get("fc", "")
    fs = song_data.get("fs", "")
    badge_x = info_x + 50
    font_badge = get_font(9, bold=True)
    
    if fc:
        fc_label = {"fc": "FC", "fcp": "FC+", "ap": "AP", "app": "AP+"}.get(fc, fc.upper())
        draw.rounded_rectangle([badge_x, bottom_y, badge_x + 22, bottom_y + 14], radius=3, fill=(16, 185, 129))
        draw.text((badge_x + 3, bottom_y + 1), fc_label, fill=COLORS["white"], font=font_badge)
        badge_x += 26
    
    if fs:
        fs_label = {"fs": "FS", "fsp": "FS+", "fsd": "FSD", "fsdp": "FSD+"}.get(fs, fs.upper())
        draw.rounded_rectangle([badge_x, bottom_y, badge_x + 22, bottom_y + 14], radius=3, fill=(245, 158, 11))
        draw.text((badge_x + 3, bottom_y + 1), fs_label, fill=COLORS["white"], font=font_badge)
    
    # Rating
    ra = song_data.get("ra", song_data.get("rating", 0))
    font_ra = get_font(10)
    ra_text = f"DX {ra}"
    draw.text((x + width - 50, bottom_y + 2), ra_text, fill=COLORS["text_secondary"], font=font_ra)


def render_b50(
    user_name: str,
    player_rating: int,
    b35_data: List[Dict],
    b15_data: List[Dict],
    cover_cache: Dict[int, bytes] = None
) -> bytes:
    """
    渲染 B50 图片
    
    Args:
        user_name: 用户名
        player_rating: 玩家 Rating
        b35_data: 旧版本 Best 35 数据
        b15_data: 新版本 Best 15 数据
        cover_cache: 封面图片缓存 {song_id: image_bytes}
    
    Returns:
        PNG 图片字节数据
    """
    # 图片尺寸
    CARD_WIDTH = 270
    CARD_HEIGHT = 100
    CARDS_PER_ROW = 5
    PADDING = 30
    HEADER_HEIGHT = 100
    SECTION_HEADER_HEIGHT = 50
    
    # 计算行数
    b35_rows = (len(b35_data) + CARDS_PER_ROW - 1) // CARDS_PER_ROW if b35_data else 0
    b15_rows = (len(b15_data) + CARDS_PER_ROW - 1) // CARDS_PER_ROW if b15_data else 0
    
    # 计算总尺寸
    total_width = PADDING * 2 + CARDS_PER_ROW * (CARD_WIDTH + 12) - 12
    total_height = (
        PADDING * 2 +
        HEADER_HEIGHT +
        SECTION_HEADER_HEIGHT +
        b35_rows * (CARD_HEIGHT + 12) +
        SECTION_HEADER_HEIGHT +
        b15_rows * (CARD_HEIGHT + 12) +
        40
    )
    
    # 创建图片
    img = Image.new("RGB", (total_width, total_height), COLORS["background"])
    draw = ImageDraw.Draw(img)
    
    # === Header ===
    draw.rounded_rectangle(
        [PADDING, PADDING, total_width - PADDING, PADDING + HEADER_HEIGHT],
        radius=24,
        fill=COLORS["background"]
    )
    
    # 用户名
    font_name = get_font(42, bold=True)
    draw.text((PADDING + 20, PADDING + 15), user_name, fill=COLORS["header_bg"], font=font_name)
    
    # 副标题
    font_subtitle = get_font(12)
    draw.text((PADDING + 20, PADDING + 65), "BEST 50 SIMULATOR • BY KAWAIIMIRA", fill=COLORS["primary_light"], font=font_subtitle)
    
    # Rating
    font_rating = get_font(56, bold=True)
    rating_text = str(player_rating)
    draw.text((total_width - PADDING - 200, PADDING + 10), rating_text, fill=COLORS["header_bg"], font=font_rating)
    
    font_rating_label = get_font(14)
    draw.text((total_width - PADDING - 200, PADDING + 75), "Total DX Rating", fill=COLORS["primary_light"], font=font_rating_label)
    
    # === Best 35 Section ===
    current_y = PADDING + HEADER_HEIGHT + 20
    
    # Section Header
    font_section = get_font(18, bold=True)
    
    # Old 标签
    draw.rounded_rectangle([PADDING, current_y, PADDING + 45, current_y + 28], radius=14, fill=COLORS["old_pill"])
    font_pill = get_font(12, bold=True)
    draw.text((PADDING + 10, current_y + 6), "Old", fill=COLORS["white"], font=font_pill)
    
    draw.text((PADDING + 55, current_y + 4), "Old Chart (Best 35)", fill=COLORS["text"], font=font_section)
    current_y += SECTION_HEADER_HEIGHT
    
    # B35 卡片
    cover_images = {}
    if cover_cache:
        for song_id, img_bytes in cover_cache.items():
            try:
                cover_images[song_id] = Image.open(io.BytesIO(img_bytes))
            except Exception:
                pass
    
    for i, song in enumerate(b35_data):
        row = i // CARDS_PER_ROW
        col = i % CARDS_PER_ROW
        
        card_x = PADDING + col * (CARD_WIDTH + 12)
        card_y = current_y + row * (CARD_HEIGHT + 12)
        
        song_id = song.get("song_id", song.get("id", 0))
        cover = cover_images.get(song_id)
        render_song_card(draw, img, card_x, card_y, CARD_WIDTH, CARD_HEIGHT, song, i + 1, cover)
    
    current_y += b35_rows * (CARD_HEIGHT + 12) + 20
    
    # === Best 15 Section ===
    # New 标签
    draw.rounded_rectangle([PADDING, current_y, PADDING + 50, current_y + 28], radius=14, fill=COLORS["new_pill"])
    draw.text((PADDING + 10, current_y + 6), "New", fill=COLORS["white"], font=font_pill)
    
    draw.text((PADDING + 60, current_y + 4), "New Chart (Best 15)", fill=COLORS["text"], font=font_section)
    current_y += SECTION_HEADER_HEIGHT
    
    # B15 卡片
    for i, song in enumerate(b15_data):
        row = i // CARDS_PER_ROW
        col = i % CARDS_PER_ROW
        
        card_x = PADDING + col * (CARD_WIDTH + 12)
        card_y = current_y + row * (CARD_HEIGHT + 12)
        
        song_id = song.get("song_id", song.get("id", 0))
        cover = cover_images.get(song_id)
        render_song_card(draw, img, card_x, card_y, CARD_WIDTH, CARD_HEIGHT, song, i + 1, cover)
    
    # 底部水印
    font_footer = get_font(11)
    footer_text = "Maimai Bot - Powered by Pillow"
    draw.text(
        (total_width - PADDING - 180, total_height - 30),
        footer_text,
        fill=COLORS["text_secondary"],
        font=font_footer
    )
    
    # 导出为 PNG
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", quality=95)
    buffer.seek(0)
    
    logger.info(f"B50 图片渲染完成: {total_width}x{total_height}")
    return buffer.getvalue()
