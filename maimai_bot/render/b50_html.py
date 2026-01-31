"""
B50 HTML 渲染器 (Playwright)

使用 Playwright 浏览器截图，完全复制原版 Koishi 插件的渲染效果
使用 base64 嵌入本地封面
"""
import asyncio
import base64
import logging
from typing import Dict, Any, List, Optional
from pathlib import Path

logger = logging.getLogger("render.b50_html")

# 封面缓存目录
COVER_DIR = Path("data/covers")


def get_cover_base64(song_id: int) -> str:
    """获取封面的 base64 编码"""
    cover_file = COVER_DIR / f"{song_id}.png"
    
    if cover_file.exists():
        try:
            data = cover_file.read_bytes()
            b64 = base64.b64encode(data).decode("utf-8")
            return f"data:image/png;base64,{b64}"
        except Exception:
            pass
    
    # 回退到网络 URL
    return f"https://www.diving-fish.com/covers/{song_id}.png"


def get_difficulty_theme(level_index: int) -> dict:
    """获取难度主题颜色"""
    themes = [
        {"color": "#22c55e", "sidebar": "linear-gradient(180deg, #22c55e 0%, #16a34a 100%)"},  # Basic
        {"color": "#fbbf24", "sidebar": "linear-gradient(180deg, #fbbf24 0%, #f59e0b 100%)"},  # Advanced
        {"color": "#ef4444", "sidebar": "linear-gradient(180deg, #ef4444 0%, #dc2626 100%)"},  # Expert
        {"color": "#a855f7", "sidebar": "linear-gradient(180deg, #a855f7 0%, #9333ea 100%)"},  # Master
        {"color": "#f472b6", "sidebar": "linear-gradient(180deg, #f472b6 0%, #ec4899 100%)"},  # Re:MASTER
    ]
    return themes[min(level_index, len(themes) - 1)]


def get_rank_badge_color(rate: str) -> str:
    """获取评级徽章颜色"""
    colors = {
        "sssp": "#ff6b9d", "sss+": "#ff6b9d",
        "sss": "#ffd700",
        "ssp": "#ffd700", "ss+": "#ffd700",
        "ss": "#ffc864",
        "sp": "#c0c0c0", "s+": "#c0c0c0",
        "s": "#c0c0c0",
        "aaa": "#b4b464",
        "aa": "#969664",
        "a": "#808080",
    }
    return colors.get(rate.lower() if rate else "", "#808080")


def format_rate(rate: str) -> str:
    """格式化评级显示"""
    if not rate:
        return "B"
    return rate.upper().replace("P", "+")


def render_card_html(chart: dict, index: int) -> str:
    """渲染单个卡片的 HTML"""
    song_id = chart.get("song_id", chart.get("id", 0))
    title = chart.get("title", "Unknown")
    
    # 达成率
    achievement = chart.get("achievements", chart.get("achievement", 0))
    if isinstance(achievement, (int, float)):
        if achievement > 1000:
            achievement = achievement / 10000
        ach_str = f"{achievement:.4f}%"
    else:
        ach_str = "0.0000%"
    
    # 评级
    rate = chart.get("rate", "")
    formatted_rate = format_rate(rate)
    badge_bg = get_rank_badge_color(rate)
    
    # 难度
    level_index = chart.get("level_index", 0)
    diff_theme = get_difficulty_theme(level_index)
    ds = chart.get("ds", chart.get("level", "0"))
    internal_level = f"{ds:.1f}" if isinstance(ds, float) else str(ds)
    
    # 谱面类型
    chart_type = chart.get("type", "SD")
    type_class = "type-dx" if chart_type == "DX" else "type-sd"
    
    # FC/FS 徽章
    fc = chart.get("fc", "")
    fs = chart.get("fs", "")
    fc_html = f'<span class="mini-badge fc">{fc.upper()}</span>' if fc else ""
    fs_html = f'<span class="mini-badge fs">{fs.upper()}</span>' if fs else ""
    
    # Rating
    ra = chart.get("ra", chart.get("rating", 0))
    
    # 封面 - 使用 base64
    cover_src = get_cover_base64(song_id)
    
    tint_color = diff_theme["color"]
    
    return f'''
    <div class="card" style="background: linear-gradient(to right, #FFFFFF, {tint_color}14); border-color: {tint_color}20;">
      <div class="sidebar" style="background: {diff_theme['sidebar']};"></div>
      <div class="cover-area">
        <img src="{cover_src}" class="cover" onerror="this.style.display='none'" />
        <div class="rank-index">#{index + 1}</div>
      </div>
      <div class="info-area">
        <div class="row-title">
          <span class="song-title">{title}</span>
          <span class="chart-type {type_class}">{chart_type}</span>
        </div>
        <div class="row-score">
          <span class="achievement">{ach_str}</span>
          <div class="rate-badge" style="background-color: {badge_bg}">{formatted_rate}</div>
        </div>
        <div class="row-footer">
          <div class="level-pill" style="background-color: {diff_theme['color']}; color: #FFFFFF;">Lv.{internal_level}</div>
          <div class="badges-group">
            {fc_html}
            {fs_html}
          </div>
          <span class="dx-score">DX <span class="dx-val">{ra}</span></span>
        </div>
      </div>
    </div>
    '''


def generate_b50_html(
    nickname: str,
    rating: int,
    sd_charts: List[dict],
    dx_charts: List[dict]
) -> str:
    """生成完整的 B50 HTML"""
    
    # 生成卡片 HTML
    sd_cards = "".join(render_card_html(c, i) for i, c in enumerate(sd_charts))
    dx_cards = "".join(render_card_html(c, i) for i, c in enumerate(dx_charts))
    
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;700;800&family=JetBrains+Mono:wght@700&display=swap');

  :root {{
    --bg-color: #F0F1E8;
    --card-bg: #FFFFFF;
    --text-primary: #1C1B1F;
    --text-secondary: #49454F;
  }}

  body, html {{ 
    margin: 0; padding: 0; 
    background-color: var(--bg-color);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: var(--text-primary);
  }}
  
  .container {{
    width: 1440px; margin: 0 auto; padding: 40px; box-sizing: border-box;
  }}
  
  /* Header */
  .header {{
    display: flex; justify-content: space-between; align-items: center;
    background: #F0F1E8; padding: 32px; border-radius: 24px;
    margin-bottom: 40px;
    box-shadow: 0 4px 6px -1px rgba(0,0,0,0.02);
  }}
  .user-info h1 {{ font-size: 48px; margin: 0; font-weight: 800; color: #596429; letter-spacing: -1px; }}
  .app-logo {{ font-size: 13px; font-weight: 700; color: #596429; margin-top: 6px; text-transform: uppercase; letter-spacing: 1.5px; opacity: 0.8; }}
  
  .total-block {{ text-align: right; }}
  .total-val {{ font-family: 'JetBrains Mono', monospace; font-size: 64px; font-weight: 700; line-height: 1; color: #596429; letter-spacing: -2px; }}
  .total-lbl {{ font-size: 14px; font-weight: 600; color: #7F8466; margin-top: 4px; }}

  /* Section Styles */
  .section-header {{ display: flex; align-items: center; margin: 32px 0 16px 0; }}
  .section-pill {{ padding: 6px 16px; border-radius: 100px; font-weight: 700; font-size: 14px; margin-right: 12px; color: white; }}
  .old-pill {{ background: #57606f; }}
  .new-pill {{ background: #ff4757; }}
  .section-title {{ font-size: 20px; font-weight: 700; color: #374151; }}

  .grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; }}

  /* Card Component */
  .card {{
    height: 100px;
    background: white;
    border-radius: 10px;
    display: flex;
    overflow: hidden;
    position: relative;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
    border: 1px solid rgba(0,0,0,0.05);
  }}
  
  .sidebar {{ width: 6px; height: 100%; flex-shrink: 0; }}
  
  .cover-area {{
    width: 100px; height: 100px; flex-shrink: 0; position: relative;
    background: #e5e7eb;
  }}
  .cover {{ width: 100%; height: 100%; object-fit: cover; }}
  .rank-index {{
    position: absolute; top: 6px; left: 6px;
    background: rgba(0,0,0,0.75); color: #fff;
    font-size: 10px; font-weight: 700; padding: 2px 6px;
    border-radius: 4px;
  }}

  .info-area {{
    flex: 1; padding: 8px 12px;
    display: flex; flex-direction: column; justify-content: space-between;
    min-width: 0;
  }}
  
  .row-title {{ display: flex; justify-content: space-between; align-items: baseline; }}
  .song-title {{
    font-size: 13px; font-weight: 800; color: #111;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 75%;
  }}
  .chart-type {{ 
    font-size: 9px; font-weight: 800;
    padding: 2px 6px; border-radius: 4px;
    letter-spacing: 0.5px;
  }}
  .type-sd {{ background: #64748b; color: white; }}
  .type-dx {{ background: #ea580c; color: white; }}

  .row-score {{ display: flex; align-items: center; }}
  .achievement {{
    font-family: 'JetBrains Mono', monospace; font-size: 17px; font-weight: 700; color: #1a1a1a;
    letter-spacing: -0.3px; margin-right: 6px;
  }}
  .rate-badge {{
    padding: 2px 6px; border-radius: 4px; color: white;
    font-size: 10px; font-weight: 700;
  }}

  .row-footer {{ display: flex; align-items: center; justify-content: space-between; width: 100%; }}
  
  .level-pill {{
    padding: 2px 8px; border-radius: 6px;
    font-size: 10px; font-weight: 900; letter-spacing: 0.5px;
  }}
  
  .badges-group {{ display: flex; gap: 4px; margin-left: auto; margin-right: 8px; }}
  .mini-badge {{
    padding: 1px 3px; border-radius: 3px;
    font-size: 9px; font-weight: 700; color: white;
  }}
  .fc {{ background: #10B981; }}
  .fs {{ background: #F59E0B; }}

  .dx-score {{ font-size: 10px; font-weight: 500; color: #9CA3AF; }}
  .dx-val {{ font-size: 11px; font-weight: 700; color: #4B5563; margin-left: 2px; }}

</style>
</head>
<body>
  <div class="container">
     <div class="header">
        <div class="user-info">
           <h1>{nickname}</h1>
           <div class="app-logo">Best 50 Simulator • By KawaiiMira</div>
        </div>
        <div class="total-block">
           <div class="total-val">{rating}</div>
           <div class="total-lbl">Total DX Rating</div>
        </div>
     </div>

     <div class="section-header">
        <div class="section-pill old-pill">Old</div>
        <div class="section-title">Old Chart (Best 35)</div>
     </div>
     <div class="grid">
       {sd_cards}
     </div>
     
     <div class="section-header">
        <div class="section-pill new-pill">New</div>
        <div class="section-title">New Chart (Best 15)</div>
     </div>
     <div class="grid">
       {dx_cards}
     </div>
  </div>
</body>
</html>'''


async def render_b50_with_playwright(
    user_name: str,
    player_rating: int,
    b35_data: List[Dict],
    b15_data: List[Dict]
) -> bytes:
    """
    使用 Playwright 渲染 B50 图片
    
    Returns:
        PNG 图片字节
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        logger.error("Playwright 未安装")
        raise RuntimeError("Playwright 未安装")
    
    # 生成 HTML
    html_content = generate_b50_html(user_name, player_rating, b35_data, b15_data)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        
        try:
            page = await browser.new_page(viewport={"width": 1520, "height": 2000})
            
            # 加载 HTML（使用 domcontentloaded 加速，因为 base64 不需要网络请求）
            await page.set_content(html_content, wait_until="domcontentloaded")
            
            # 等待字体加载
            await page.wait_for_timeout(300)
            
            # 获取内容高度
            container = await page.query_selector(".container")
            if container:
                box = await container.bounding_box()
                height = int(box["height"] + 80) if box else 2000
            else:
                height = 2000
            
            await page.set_viewport_size({"width": 1520, "height": height})
            
            screenshot = await page.screenshot(
                type="png",
                full_page=False,
                clip={"x": 0, "y": 0, "width": 1520, "height": height}
            )
            
            logger.info(f"Playwright 渲染完成: 1520x{height}")
            return screenshot
        
        finally:
            await browser.close()
