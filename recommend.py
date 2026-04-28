"""推荐引擎：基于当前游戏状态输出选人建议和出装推荐"""
import logging
from typing import Dict, List, Any, Optional
from config import MIN_WIN_RATE, MIN_PICK_RATE
from hero_db import hero_display_name, item_display_name, get_primary_attr

logger = logging.getLogger("Recommend")

# ============== 内置克制关系表 ==============
# key: 被克制方 → value: 克制方列表（英雄名，不含 npc_dota_hero_ 前缀）
COUNTERS: Dict[str, List[str]] = {
    "antimage": ["axe", " Doom", "legion_commander", "slardar", "shadow_shaker"],
    "axe": ["luna", "gyrocopter", "phantom_assassin", "viper", "faceless_void"],
    "sniper": ["spirit_breaker", "pudge", "storm_spirit", "puck", "riki"],
    "pudge": ["lina", "lion", "zeus", "skywrath_mage", "tinker"],
    "morphling": ["axe", "nyx_assassin", "silencer", "doom", "earthshaker"],
    "spectre": ["zuus", "sniper", "shadow_fiend", "huskar", "lion"],
    "invoker": ["pudge", "riki", "spirit_breaker", "storm_spirit", "puck"],
    "faceless_void": ["silencer", "bane", "dazzle", "omniknight", "abaddon"],
    "phantom_assassin": ["legion_commander", "bristleback", "slardar", "axe", "centaur"],
    "sven": ["antimage", "pudge", "ursa", "huskar", "night_stalker"],
    "juggernaut": ["axe", "pudge", "legion_commander", "sniper", "shadow_fiend"],
    "void_spirit": ["pudge", "lion", "silencer", "skywrath_mage", "muerta"],
    "ember_spirit": ["pudge", "axe", "ember_spirit_counter", "earthshaker"],
    "storm_spirit": ["pudge", "anti_mage", "rhasta", "puck"],
    "medusa": ["antimage", "meepo", "ember_spirit", "urgency_natures_prophet"],
    "templar_assassin": ["nyx_assassin", "pudge", "viper", "huskar", "brewmaster"],
}

# 协同关系：key 英雄 → 配合效果好的队友列表
SYNERGIES: Dict[str, List[str]] = {
    "axe": ["crystal_maiden", "lich", "shadow_shaman", "disruptor", "witch_doctor"],
    "crystal_maiden": ["sven", "juggernaut", "phantom_assassin", "drow_ranger"],
    "pudge": ["暗影萨满", "lion", "bane", "lich"],
    "invoker": ["puck", "night_stalker", "spirit_breaker", "axe"],
    "spectre": ["witch_doctor", "lich", "crystal_maiden", "shadow_shaman"],
    "tidehunter": ["riki", "pudge", "sniper", "luna"],
    "legion_commander": ["lich", "shadow_shaman", "crystal_maiden", "dazzle"],
    "warlock": ["tidehunter", "magnus", "earthshaker", "sven"],
    "beastmaster": ["lich", "lion", "shadow_shaman", "crystal_maiden"],
    "omniknight": ["sven", "juggernaut", "phantom_assassin", "drow_ranger"],
    "tinker": ["beastmaster", "omniknight", "treant_protector"],
    "broodmother": ["lich", "crystal_maiden"],
}

# 物品克制：某类对手 → 推荐出的装备
ITEM_COUNTERS: Dict[str, List[str]] = {
    "heavy_magic": ["item_black_king_bar", "item_orchid", "item_bloodthorn", "item_nullifier"],
    "heavy_physical": ["item_blade_mail", "item_crimson_guard", "item_heart", "item_abyssal_blade"],
    "heavy_armor": ["item_desolator", "item_maelstrom", "item_orchid"],
    "heavy_heal": ["item_urn_of_shadows", "item_medallion_of_courage", "item_veil_of_discord", "itemspirit_vessel"],
    "roshan": ["item_smoke_of_deceit", "item_town_portal_scroll", "item_hand_of_mida"],
    "split_push": ["item_blink", "item_force_staff", "item_hurricane_pike", "item_dust"],
    "invisible": ["item_dust", "item_gem_of_true_sight", "item_sentry_ward"],
    "illusion": ["item_diffusal_blade", "item_maelstrom", "item_manta"],
    "armor_reduction": ["item_assault", "item_blade_mail", "item_heart"],
}


class RecommendEngine:
    def __init__(self, stats: Dict[str, Any]):
        self.stats = stats
        # 确保 data_fetcher 在 GSI server 之前初始化时 stats 不为 None
        if not stats:
            logger.warning("[推荐] 未加载统计数据，使用内置推荐逻辑")

    def get_phase(self, game_time: int) -> str:
        if game_time < 0: return "pregame"
        if game_time < 480: return "early"
        if game_time < 1500: return "mid"
        if game_time < 2700: return "late"
        return "endgame"

    # ============== 选人阶段推荐 ==============

    def recommend_picks(self, draft_picks: list, my_team: str, our_picks: list, their_picks: list) -> List[Dict]:
        """给定当前选人状态，推荐己方应选什么英雄"""
        our_picks_cn = [self._strip_hero(h) for h in our_picks]
        their_picks_cn = [self._strip_hero(h) for h in their_picks]
        suggestions = []

        # 1. 克制敌方英雄
        for enemy in their_picks_cn:
            counters = COUNTERS.get(enemy, [])
            for c in counters:
                if c not in our_picks_cn and c not in their_picks_cn:
                    suggestions.append({
                        "hero": c,
                        "reason": f"克制 {hero_display_name(f'npc_dota_hero_{enemy}')}",
                        "type": "counter",
                        "priority": 1 if len(their_picks_cn) <= 2 else 2,
                    })

        # 2. 与己方阵容协同
        for ally in our_picks_cn:
            syn = SYNERGIES.get(ally, [])
            for s in syn:
                if s not in our_picks_cn and s not in their_picks_cn:
                    suggestions.append({
                        "hero": s,
                        "reason": f"配合 {hero_display_name(f'npc_dota_hero_{ally}')}",
                        "type": "synergy",
                        "priority": 2,
                    })

        # 3. 补阵容缺陷
        roles = self._analyze_team_roles(our_picks_cn)
        needs = self._what_roles_needed(roles)
        for need in needs:
            suggestions.append({
                "hero": need,
                "reason": "补阵容短板",
                "type": "role",
                "priority": 3,
            })

        # 去重 + 按优先级排序
        seen = set()
        unique = []
        for s in suggestions:
            key = s["hero"]
            if key not in seen:
                seen.add(key)
                unique.append(s)
        unique.sort(key=lambda x: x["priority"])

        return unique[:10]

    def _analyze_team_roles(self, picks: list) -> Dict[str, int]:
        """分析阵容已有角色"""
        roles = {"tank": 0, "dps": 0, "support": 0, "initiator": 0, "nuker": 0, "pusher": 0}
        tanks = {"axe", "tidehunter", "chaos_knight", "sven", "centaur", "bristleback", "omniknight"}
        supports = {"crystal_maiden", "lich", "lion", "witch_doctor", "dazzle", "shadow_shaman", "disruptor"}
        initiators = {"axe", "tidehunter", "earthshaker", "faceless_void", "void_spirit", "puck"}
        for p in picks:
            if p in tanks: roles["tank"] += 1
            if p in supports: roles["support"] += 1
            if p in initiators: roles["initiator"] += 1
            roles["dps"] += 1
        return roles

    def _what_roles_needed(self, roles: Dict[str, int]) -> List[str]:
        needs = []
        if roles["support"] < 2:
            needs.extend(["lich", "crystal_maiden", "witch_doctor"])
        if roles["tank"] < 1:
            needs.extend(["axe", "omniknight", "tidehunter"])
        if roles["initiator"] < 1:
            needs.extend(["puck", "earthshaker", "faceless_void"])
        return needs

    # ============== 出装推荐 ==============

    def recommend_items(self, hero_name: str, owned_items: List[str], game_time: int,
                        net_worth: int, enemies: List[str], abilities: List[dict]) -> Dict[str, Any]:
        """核心推荐：根据当前状态推荐下一件装备"""
        if not hero_name:
            return {"recommendations": [], "phase": "none", "tips": []}

        hero_key = hero_name.replace("npc_dota_hero_", "")
        phase = self.get_phase(game_time)
        hero_data = self.stats.get(hero_name, {})
        hero_data_cn = self.stats.get(hero_key, {})

        # 获取当前已有的装备key
        owned_keys = set()
        for item in owned_items:
            key = item.replace("item_", "").strip()
            if key:
                owned_keys.add(key)

        # 融合多来源数据
        phase_items = hero_data.get(f"{phase}_items", []) or hero_data_cn.get(f"{phase}_items", [])
        if not phase_items:
            phase_items = self._default_items_for_hero(hero_key, phase)

        # 计算推荐
        recommendations = []
        for item in phase_items:
            item_name = item.get("name", "")
            item_key = item_name.replace("item_", "")
            win_rate = item.get("win_rate", 0.50)
            pick_rate = item.get("pick_rate", 0)
            priority_score = self._calc_priority(item_key, owned_keys, enemies, abilities)

            if win_rate >= MIN_WIN_RATE:
                recommendations.append({
                    "item": item_name,
                    "item_display": item_display_name(item_name),
                    "win_rate": round(win_rate, 3),
                    "priority_score": round(priority_score, 2),
                    "cost": self._get_item_cost(item_key),
                    "note": self._get_item_note(item_key),
                })

        # 按综合分数排序
        recommendations.sort(key=lambda x: x["priority_score"], reverse=True)

        # 反制装备
        counter_items = self._get_counter_items(enemies, owned_keys)
        tips = self._generate_tips(hero_key, phase, net_worth, abilities)

        return {
            "recommendations": recommendations[:8],
            "counter_items": counter_items,
            "phase": phase,
            "phase_display": self._phase_display(phase),
            "tips": tips,
            "net_worth_k": round(net_worth / 1000, 1),
        }

    def _calc_priority(self, item_key: str, owned: set, enemies: list, abilities: list) -> float:
        """计算物品优先级分数"""
        score = 0.5

        # 属性类装备基础分高
        core_items = {"blink", "black_king_bar", "heart", "assault", "manta", "satanic", "diffusal"}
        if item_key in core_items:
            score += 0.3

        # 辅助装备
        support_items = {"urn_of_shadows", "medallion_of_courage", "force_staff", "glimmer_cape", "mekansm"}
        if item_key in support_items:
            score += 0.2

        # 反沉默/反控制
        magic_items = {"black_king_bar", "orchid", "aether_lens", "lotus_orb"}
        if item_key in magic_items and any(a.get("silenced") or a.get("stunned") for a in abilities):
            score += 0.4

        # 推进装备
        push_items = {"desolator", "mjollnir", "assault"}
        if any("push" in str(e).lower() for e in enemies):
            if item_key in push_items:
                score += 0.3

        # 逃生装备
        escape_items = {"blink", "force_staff", "hurricane_pike", "ghost_scepter"}
        if item_key in escape_items:
            score += 0.2

        return min(score, 1.0)

    def _get_counter_items(self, enemies: list, owned: set) -> List[Dict]:
        """根据敌方阵容推荐反制装备"""
        result = []

        # 检测敌方是否有高魔法伤害
        magic_enemies = {"lina", "lion", "zeus", "skywrath_mage", "tinker", "invoker", "puck"}
        if any(e in magic_enemies for e in enemies):
            if "black_king_bar" not in owned:
                result.append({"item": "item_black_king_bar", "display": "BKB（魔法免疫）", "reason": "敌方魔法输出高", "priority": 1})

        # 检测沉默
        if any(e in {"silencer", "dazzle", "bane"} for e in enemies):
            if "orchid" not in owned and "black_king_bar" not in owned:
                result.append({"item": "item_orchid", "display": "紫苑（沉默）", "reason": "克制沉默", "priority": 1})

        # 检测治疗
        heal_enemies = {"necrolyte", "warlock", "witch_doctor", "enchantress", "heart"}
        if any(e in heal_enemies for e in enemies):
            result.append({"item": "item_urn_of_shadows", "display": "骨灰/死灵书", "reason": "重伤效果", "priority": 1})
            result.append({"item": "spirit_vessel", "display": "魂之灵瓮", "reason": "重伤+治疗增强", "priority": 2})

        # 逃生/隐身检测
        invisible_enemies = {"riki", "clinkz", "bounty_hunter", "invoker", "sand_king"}
        if any(e in invisible_enemies for e in enemies):
            if "dust" not in owned:
                result.append({"item": "item_dust", "display": "真眼/粉", "reason": "反隐", "priority": 2})

        return result[:4]

    def _generate_tips(self, hero_key: str, phase: str, net_worth: int, abilities: list) -> List[str]:
        tips = []
        gold = net_worth

        if phase == "early":
            tips.append("💡 前期优先控符，多买吃树和大药")
            if gold < 600:
                tips.append("💡 优先存钱出核心装，不要乱花")
        elif phase == "mid":
            tips.append("💡 中期抱团推塔，支援队友")
            if gold > 2000:
                tips.append("💡 经济领先，速出核心装滚雪球")
        elif phase == "late":
            tips.append("💡 后期注意站位，保护己方核心输出")
            if abilities:
                ulvl = sum(1 for a in abilities if a.get("ultimate") and a.get("level", 0) > 0)
                if ulvl == 0:
                    tips.append("⚠️ 大招未学，优先点大")

        return tips

    def _default_items_for_hero(self, hero_key: str, phase: str) -> list:
        """为常见英雄提供默认出装推荐"""
        defaults = {
            "axe": {
                "early": [
                    {"name": "item_stout_shield", "win_rate": 0.53},
                    {"name": "item_boots", "win_rate": 0.52},
                    {"name": "item_blink", "win_rate": 0.58},
                ],
                "mid": [
                    {"name": "item_blink", "win_rate": 0.58},
                    {"name": "item_armlet", "win_rate": 0.56},
                    {"name": "item_blade_mail", "win_rate": 0.55},
                ],
                "late": [
                    {"name": "item_heart", "win_rate": 0.55},
                    {"name": "item_shivas_guard", "win_rate": 0.53},
                    {"name": "item_satanic", "win_rate": 0.54},
                ],
            },
            "sniper": {
                "early": [{"name": "item_wraith_band", "win_rate": 0.53}, {"name": "item_power_treads", "win_rate": 0.52}],
                "mid": [{"name": "item_dragon_lance", "win_rate": 0.54}, {"name": "item_mkb", "win_rate": 0.55}],
                "late": [{"name": "item_butterfly", "win_rate": 0.56}, {"name": "item_satanic", "win_rate": 0.53}],
            },
            "juggernaut": {
                "early": [{"name": "item_phase_boots", "win_rate": 0.55}, {"name": "item_wraith_band", "win_rate": 0.52}],
                "mid": [{"name": "item_mask_of_madness", "win_rate": 0.58}, {"name": "item_diffusal_blade", "win_rate": 0.56}],
                "late": [{"name": "item_abyssal_blade", "win_rate": 0.55}, {"name": "item_satanic", "win_rate": 0.54}],
            },
            "invoker": {
                "early": [{"name": "item_boots", "win_rate": 0.52}, {"name": "item_null_talisman", "win_rate": 0.53}],
                "mid": [{"name": "item_orchid", "win_rate": 0.56}, {"name": "item_blink", "win_rate": 0.55}],
                "late": [{"name": "item_octarine_core", "win_rate": 0.57}, {"name": "item_refresher", "win_rate": 0.54}],
            },
            "pudge": {
                "early": [{"name": "item_boots", "win_rate": 0.52}, {"name": "item_magic_stick", "win_rate": 0.53}],
                "mid": [{"name": "item_blink", "win_rate": 0.57}, {"name": "item_heart", "win_rate": 0.52}],
                "late": [{"name": "item_heart", "win_rate": 0.54}, {"name": "item_shivas_guard", "win_rate": 0.53}],
            },
            "morphling": {
                "early": [{"name": "item_wraith_band", "win_rate": 0.54}, {"name": "item_power_treads", "win_rate": 0.53}],
                "mid": [{"name": "item_ethereal_blade", "win_rate": 0.58}, {"name": "item_diffusal_blade", "win_rate": 0.56}],
                "late": [{"name": "item_satanic", "win_rate": 0.55}, {"name": "item_octarine_core", "win_rate": 0.54}],
            },
            "phantom_assassin": {
                "early": [{"name": "item_wraith_band", "win_rate": 0.53}, {"name": "item_power_treads", "win_rate": 0.54}],
                "mid": [{"name": "item_battle_fury", "win_rate": 0.56}, {"name": "item_desolator", "win_rate": 0.58}],
                "late": [{"name": "item_black_king_bar", "win_rate": 0.55}, {"name": "item_abyssal_blade", "win_rate": 0.56}],
            },
        }

        hero_defaults = defaults.get(hero_key, {})
        return hero_defaults.get(phase, hero_defaults.get("mid", []))

    def _get_item_cost(self, item_key: str) -> int:
        costs = {
            "blink": 2250, "black_king_bar": 3975, "heart": 5200, "assault": 5250,
            "manta": 4700, "satanic": 5050, "desolator": 3500, "diffusal": 3850,
            "orchid": 3025, "abyssal_blade": 6400, "shivas_guard": 4750,
            "solar_crest": 2625, "vanguard": 1725, "blade_mail": 2200,
            "maelstrom": 2700, "mkb": 3500, "hurricane_pike": 4675,
            "lotus_orb": 3850, "hex": 3875, "gleipnir": 5200,
        }
        return costs.get(item_key, 0)

    def _get_item_note(self, item_key: str) -> str:
        notes = {
            "blink": "核心跳刀，先手必备",
            "black_king_bar": "魔法免疫，生存装",
            "heart": "高力量撑血，反制爆发",
            "assault": "全体护甲+攻速",
            "desolator": "减甲输出，推塔神器",
            "diffusal": "驱散+输出",
            "orchid": "沉默+魔法输出",
            "abyssal_blade": "眩晕+物理输出",
            "blade_mail": "反伤，克制物理",
            "satanic": "吸血+力量",
            "maelstrom": "连锁闪电Farm用",
            "mkb": "克制闪避",
            "vanguard": "前期撑血格挡",
            "crimson_guard": "团队护甲",
            "hurricane_pike": "远程英雄逃生/追击",
            "lotus_orb": "驱散+反弹技能",
        }
        return notes.get(item_key, "")

    def _phase_display(self, phase: str) -> str:
        return {"pregame": "等待开始", "early": "前期 0-8min", "mid": "中期 8-25min",
                "late": "后期 25-45min", "endgame": "大后期"}.get(phase, phase)

    def _strip_hero(self, hero: str) -> str:
        return hero.replace("npc_dota_hero_", "").strip()
