"""GSI 服务器：接收 Dota2 推送的实时游戏状态"""
import json
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
import time
from typing import Optional
import logging

from config import GSI_HOST, GSI_PORT, GSI_TOKEN

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("GSI")

app = Flask(__name__)
CORS(app)

# ============== 全局游戏状态 ==============
class GameState:
    """单例：存储当前对局完整状态"""
    _lock = threading.Lock()
    _instance = None

    def __init__(self):
        self.provider: dict = {}
        self.map: dict = {}
        self.player: dict = {}
        self.hero: dict = {}
        self.items: dict = {}
        self.abilities: dict = {}
        self.draft: dict = {}
        self.buildings: dict = {}
        self.last_update: float = 0
        self.connected: bool = False
        self.prev_hero_state: dict = {}  # 上一次状态（用于变化检测）
        self.prev_items: dict = {}        # 上一次物品（用于物品变化事件）

    @classmethod
    def get_instance(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def update(self, data: dict):
        """更新游戏状态，触发变化事件"""
        # 记录前值
        self.prev_hero_state = dict(self.hero)
        self.prev_items = {k: dict(v) for k, v in self.items.items()}

        # 更新各模块
        if "provider" in data:
            self.provider = data["provider"]
            self.connected = True
        if "map" in data:
            self.map = data["map"]
        if "player" in data:
            self.player = data["player"]
        if "hero" in data:
            self.hero = data["hero"]
        if "items" in data:
            self.items = data["items"]
        if "abilities" in data:
            self.abilities = data["abilities"]
        if "draft" in data:
            self.draft = data["draft"]
        if "buildings" in data:
            self.buildings = data["buildings"]

        self.last_update = time.time()

    def is_connected(self) -> bool:
        return self.connected and (time.time() - self.last_update < 30)

    def get_my_hero_name(self) -> Optional[str]:
        """返回当前英雄控制台名称，如 'npc_dota_hero_axe'"""
        return self.hero.get("name")

    def get_my_items(self) -> list:
        """返回当前6格物品列表"""
        items = []
        for slot_key in sorted(self.items.keys()):
            item = self.items[slot_key]
            if item.get("name"):
                items.append({
                    "slot": slot_key,
                    "name": item["name"],
                    "charges": item.get("charges", 0),
                    "cooldown": item.get("cooldown", 0),
                })
        return items

    def get_game_phase(self) -> str:
        """根据游戏时间返回阶段：draft / early / mid / late / endgame"""
        if self.draft.get("activeteam"):
            return "draft"
        game_time = self.map.get("game_time", 0)
        if game_time < 0:
            return "pregame"
        if game_time < 480:   # 0-8min
            return "early"
        elif game_time < 1500:  # 8-25min
            return "mid"
        elif game_time < 2700:  # 25-45min
            return "late"
        else:
            return "endgame"

    def get_net_worth(self) -> int:
        return self.player.get("net_worth", 0)

    def get_gold(self) -> int:
        return self.player.get("gold", 0)

    def get_kda(self) -> tuple:
        k = self.player.get("kills", 0)
        d = self.player.get("deaths", 0)
        a = self.player.get("assists", 0)
        return k, d, a

    def get_enemy_heroes(self) -> list:
        """从 draft 中提取敌方英雄列表（选人阶段）"""
        heroes = []
        picks = self.draft.get("pick", [])
        our_team = self._get_my_team()
        for p in picks:
            if p.get("team") != our_team:
                heroes.append(p.get("hero"))
        return heroes

    def get_ally_heroes(self) -> list:
        """从 draft 中提取己方英雄列表"""
        heroes = []
        picks = self.draft.get("pick", [])
        our_team = self._get_my_team()
        for p in picks:
            if p.get("team") == our_team:
                heroes.append(p.get("hero"))
        return heroes

    def _get_my_team(self) -> Optional[str]:
        """判断己方阵营：radiant / dire"""
        hero_id = self.hero.get("id")
        if not hero_id:
            return None
        draft = self.draft
        for p in draft.get("pick", []):
            if p.get("hero") == hero_id:
                return p.get("team")
        return None

    def get_tower_status(self) -> dict:
        """返回双方防御塔状态"""
        towers = {}
        for key in ["radiant", "dire"]:
            towers[key] = {}
            bld = self.buildings.get(key, {})
            for bld_key, bld_data in bld.items():
                if "tower" in bld_key:
                    health = bld_data.get("health", 0)
                    max_hp = bld_data.get("max_health", 1)
                    towers[key][bld_key] = health / max_hp if max_hp > 0 else 0
        return towers

    def to_summary(self) -> dict:
        """返回摘要，用于前端展示"""
        return {
            "connected": self.is_connected(),
            "phase": self.get_game_phase(),
            "hero": self.get_my_hero_name(),
            "hero_display": self._hero_to_display(self.get_my_hero_name()),
            "items": self.get_my_items(),
            "game_time": self.map.get("game_time", 0),
            "clock_time": self.map.get("clock_time", 0),
            "gold": self.get_gold(),
            "net_worth": self.get_net_worth(),
            "kills": self.player.get("kills", 0),
            "deaths": self.player.get("deaths", 0),
            "assists": self.player.get("assists", 0),
            "level": self.hero.get("level", 1),
            "health": self.hero.get("health", 0),
            "max_health": self.hero.get("max_health", 1),
            "mana": self.hero.get("mana", 0),
            "max_mana": self.hero.get("max_mana", 1),
            "alive": self.hero.get("alive", True),
            "respawn_seconds": self.hero.get("respawn_seconds", 0),
            "stunned": self.hero.get("stunned", False),
            "silenced": self.hero.get("silenced", False),
            "magic_immune": self.hero.get("magic_immune", False),
            "talent_1": self.hero.get("talent_1", False),
            "talent_2": self.hero.get("talent_2", False),
            "talent_3": self.hero.get("talent_3", False),
            "talent_4": self.hero.get("talent_4", False),
            "talent_5": self.hero.get("talent_5", False),
            "talent_6": self.hero.get("talent_6", False),
            "talent_7": self.hero.get("talent_7", False),
            "talent_8": self.hero.get("talent_8", False),
            "abilities": self._format_abilities(),
            "draft": self._format_draft(),
            "buildings": self.get_tower_status(),
            "roshan_state": self.map.get("roshan_state", ""),
            "match_id": self.map.get("matchid", ""),
            "last_update": self.last_update,
        }

    def _hero_to_display(self, name: Optional[str]) -> str:
        if not name:
            return "未选中英雄"
        return name.replace("npc_dota_hero_", "").replace("_", " ").title()

    def _format_abilities(self) -> list:
        result = []
        for key, ab in sorted(self.abilities.items()):
            result.append({
                "key": key,
                "name": ab.get("name", ""),
                "level": ab.get("level", 0),
                "cooldown": ab.get("cooldown", 0),
                "can_cast": ab.get("can_cast", False),
                "ultimate": ab.get("ultimate", False),
            })
        return result

    def _format_draft(self) -> dict:
        """格式化选人阶段数据"""
        draft = dict(self.draft)
        picks = draft.get("pick", [])
        bans = draft.get("ban", [])
        formatted_picks = []
        for p in picks:
            hero_name = p.get("hero")
            if isinstance(hero_name, int):
                from hero_db import HERO_ID_TO_NAME
                hero_name = HERO_ID_TO_NAME.get(hero_name, f"hero_{hero_name}")
            formatted_picks.append({
                "team": p.get("team"),
                "hero": hero_name,
                "hero_display": self._hero_to_display(hero_name),
                "player": p.get("player"),
                "active": p.get("active", False),
            })
        formatted_bans = []
        for b in bans:
            hero_name = b.get("hero")
            if isinstance(hero_name, int):
                from hero_db import HERO_ID_TO_NAME
                hero_name = HERO_ID_TO_NAME.get(hero_name, f"hero_{hero_name}")
            formatted_bans.append({
                "team": b.get("team"),
                "hero": hero_name,
                "hero_display": self._hero_to_display(hero_name),
                "strong": b.get("strong", False),
            })
        return {
            "activeteam": draft.get("activeteam"),
            "pick": formatted_picks,
            "ban": formatted_bans,
            "active_step": draft.get("activeteam"),
        }


# ============== GSI 接收端点 ==============
@app.route("/", methods=["POST"])
def gsi_receive():
    """Dota2 推送游戏状态"""
    # Token 验证
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if GSI_TOKEN and token != GSI_TOKEN:
        return jsonify({"error": "unauthorized"}), 403

    try:
        data = request.get_json()
        if data:
            state = GameState.get_instance()
            state.update(data)
            logger.info(f"[GSI] 数据更新 | 英雄: {state.get_my_hero_name()} | 阶段: {state.get_game_phase()}")
        return jsonify({"status": "ok"})
    except Exception as e:
        logger.error(f"[GSI] 解析错误: {e}")
        return jsonify({"error": str(e)}), 400


@app.route("/state", methods=["GET"])
def get_state():
    """前端轮询获取当前状态"""
    state = GameState.get_instance()
    return jsonify(state.to_summary())


@app.route("/health", methods=["GET"])
def health():
    """健康检查"""
    return jsonify({
        "status": "running",
        "connected": GameState.get_instance().is_connected(),
        "uptime": time.time() - GameState.get_instance().last_update
    })


def run_gsi_server():
    """启动 GSI HTTP 服务器（非阻塞）"""
    import threading
    t = threading.Thread(
        target=lambda: app.run(host=GSI_HOST, port=GSI_PORT, debug=False, use_reloader=False),
        daemon=True
    )
    t.start()
    logger.info(f"[GSI] 服务器启动于 http://{GSI_HOST}:{GSI_PORT}")


if __name__ == "__main__":
    run_gsi_server()
    app.run(host=GSI_HOST, port=GSI_PORT)
