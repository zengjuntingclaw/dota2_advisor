"""Dota2 智能出装助手 - 配置文件"""
import os

# ============== GSI 服务器配置 ==============
GSI_HOST = "0.0.0.0"
GSI_PORT = 3500
GSI_TOKEN = "dota2advisor2026"

# ============== 推荐 API（备用） ==============
OPEN_DOTA_BASE = "https://api.opendota.com/api"
STRATZ_BASE = "https://api.stratz.com/api/v1"
STRATZ_TOKEN = ""  # 可选：从 https://stratz.com/api 申请

# ============== 数据文件路径 ==============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
STATS_FILE = os.path.join(DATA_DIR, "hero_item_stats.json")

# ============== UI 配置 ==============
# 主界面（第二屏）
MAIN_WINDOW_TITLE = "Dota2 智能助手 - 出装 & 选人推荐"
MAIN_WINDOW_WIDTH = 1400
MAIN_WINDOW_HEIGHT = 900

# 悬浮窗（第一屏游戏上方）
OVERLAY_WIDTH = 380
OVERLAY_HEIGHT = 600
OVERLAY_POS_X = 50   # 距屏幕左边距（游戏窗口旁）
OVERLAY_POS_Y = 50   # 距屏幕上边距

# 刷新频率（毫秒）
UI_REFRESH_MS = 500

# ============== 推荐阈值 ==============
MIN_WIN_RATE = 0.50       # 最低推荐胜率门槛
MIN_PICK_RATE = 0.03      # 最低出场率门槛
COUNTER_THRESHOLD = 0.55  # 反制英雄门槛

# ============== 英雄/物品数据缓存（秒） ==============
CACHE_TTL = 3600 * 6      # 6小时刷新一次
