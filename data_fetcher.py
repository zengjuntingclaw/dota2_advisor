"""数据获取模块：从 OpenDota API 拉取英雄/装备统计数据"""
import json
import time
import os
import logging
import requests
from typing import Dict, Any, Optional
from config import OPEN_DOTA_BASE, STATS_FILE, DATA_DIR, CACHE_TTL

logger = logging.getLogger("DataFetcher")
session = requests.Session()
session.headers.update({"User-Agent": "Dota2Advisor/1.0"})

_cache: Dict[str, Any] = {}
_cache_time: Dict[str, float] = {}


def _get(url: str, params: dict = None, timeout: int = 10) -> Optional[dict]:
    """带缓存的 HTTP GET"""
    cache_key = url + "?" + str(params)
    if cache_key in _cache and (time.time() - _cache_time.get(cache_key, 0)) < CACHE_TTL:
        logger.info(f"[缓存命中] {url}")
        return _cache[cache_key]
    try:
        r = session.get(url, params=params, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        _cache[cache_key] = data
        _cache_time[cache_key] = time.time()
        return data
    except Exception as e:
        logger.warning(f"[请求失败] {url}: {e}")
        return _cache.get(cache_key)


# ============== OpenDota API ==============

def fetch_hero_stats() -> list:
    """拉取全英雄胜率/出场率"""
    url = f"{OPEN_DOTA_BASE}/heroStats"
    return _get(url) or []


def fetch_pro_matches(limit: int = 100) -> list:
    """拉取职业比赛数据（用于出装分析）"""
    url = f"{OPEN_DOTA_BASE}/proMatches"
    return _get(url, params={"limit": limit}) or []


def fetch_public_matches(hero_id: int, limit: int = 200) -> list:
    """拉取指定英雄的高 MMR 比赛"""
    url = f"{OPEN_DOTA_BASE}/playersByHero/{hero_id}/matches"
    return _get(url, params={
        "limit": limit,
        "significant": 0,
        "game_mode": 22,  # 全英雄选择
    }) or []


# ============== 数据预处理 ==============

def build_hero_item_stats() -> Dict[str, Any]:
    """构建英雄 × 物品 × 时段 推荐矩阵"""
    logger.info("[数据] 开始构建英雄物品胜率矩阵...")

    heroes = fetch_hero_stats()
    if not heroes:
        logger.warning("[数据] 无法获取英雄数据，使用内置默认数据")
        return _get_default_stats()

    result = {}

    for hero in heroes:
        hero_id = str(hero.get("id", ""))
        hero_name = hero.get("hero_name", f"hero_{hero_id}")
        stats = hero.get("1000", {})  # 高 MMR 段位

        if not stats:
            continue

        # 提取各时段推荐物品（按胜率排序）
        early_items = _extract_items_by_winrate(hero.get("early_items", []))
        mid_items = _extract_items_by_winrate(hero.get("mid_items", []))
        late_items = _extract_items_by_winrate(hero.get("late_items", []))

        result[hero_name] = {
            "id": hero_id,
            "win_rate": hero.get("win", 0) / max(hero.get("games_played", 1), 1),
            "pro_pick": hero.get("pro_pick", 0),
            "pro_ban": hero.get("pro_ban", 0),
            "early_items": early_items[:8],
            "mid_items": mid_items[:8],
            "late_items": late_items[:8],
            "neutral_item": hero.get("neutral_item", ""),
            "primary_attr": hero.get("primary_attr", "str"),
            "roles": hero.get("roles", []),
        }

    logger.info(f"[数据] 已处理 {len(result)} 个英雄")
    return result


def _extract_items_by_winrate(items: list) -> list:
    """从原始数据提取物品胜率"""
    if isinstance(items, list):
        return sorted(items, key=lambda x: x.get("win", 0) / max(x.get("games", 1), 1), reverse=True)
    return []


def _get_default_stats() -> Dict[str, Any]:
    """内置默认推荐（当网络不可用时）"""
    return {
        "npc_dota_hero_axe": {
            "id": "2", "win_rate": 0.50,
            "early_items": [
                {"name": "item_boots", "win_rate": 0.52}, {"name": "item_stout_shield", "win_rate": 0.53},
                {"name": "item_blink", "win_rate": 0.58}, {"name": "item_armlet", "win_rate": 0.56},
            ],
            "mid_items": [
                {"name": "item_blink", "win_rate": 0.58}, {"name": "item_armlet", "win_rate": 0.56},
                {"name": "item_crimson_guard", "win_rate": 0.54}, {"name": "item_blade_mail", "win_rate": 0.55},
                {"name": "item_heart", "win_rate": 0.52}, {"name": "item_shivas_guard", "win_rate": 0.53},
            ],
            "late_items": [
                {"name": "item_heart", "win_rate": 0.55}, {"name": "item_shivas_guard", "win_rate": 0.53},
                {"name": "item_satanic", "win_rate": 0.54},
            ],
        },
    }


def load_hero_item_stats() -> Dict[str, Any]:
    """加载本地缓存或构建新数据"""
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(STATS_FILE):
        age = time.time() - os.path.getmtime(STATS_FILE)
        if age < CACHE_TTL:
            try:
                with open(STATS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"[数据] 读取缓存失败: {e}")

    stats = build_hero_item_stats()
    try:
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        logger.info(f"[数据] 已保存至 {STATS_FILE}")
    except Exception as e:
        logger.warning(f"[数据] 保存失败: {e}")
    return stats


def refresh_stats():
    """强制刷新数据"""
    global _cache, _cache_time
    _cache.clear()
    _cache_time.clear()
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(STATS_FILE):
        os.remove(STATS_FILE)
    return load_hero_item_stats()
