"""Dota2 英雄数据库（精简版，包含主流英雄）"""

# 英雄控制台名称（npc_dota_hero_xxx）→ 中文名
HERO_CN = {
    "antimage": "敌法师", "axe": "斧王", "bane": "祸乱之源", "bloodseeker": "血魔",
    "crystal_maiden": "水晶室女", "dark_seer": "黑暗贤者", "dawnbreaker": "破晓辰星",
    "dazzle": "暗影萨满", "earthshaker": "撼地者", "juggernaut": "主宰", "mirana": "米拉娜",
    "morphling": "变体精灵", "nevermore": "影魔", "night_stalker": "夜魔", "furion": "先知",
    "phantom_lancer": "幻影长矛手", "puck": "帕克", "pudge": "屠夫", "razor": "冥界亚龙",
    "sand_king": "沙王", "storm_spirit": "蓝猫", "sven": "流浪剑客", "tiny": "小小",
    "vengefulspirit": "复仇之魂", "windrunner": "风行者", "zuus": "宙斯", "kunkka": "昆卡",
    "lina": "火女", "lich": "巫妖", "lion": "莱恩", "shadow_shaman": "暗影萨满",
    "slardar": "鱼人守卫", "tidehunter": "潮汐猎人", "witch_doctor": "巫医",
    "riki": "隐形刺客", "enigma": "谜团", "tinker": "修补匠", "sniper": "火枪",
    "necrolyte": "死灵法师", "warlock": "术士", "beastmaster": "兽王",
    "queenofpain": "痛苦女王", "venomancer": "剧毒", "faceless_void": "虚空假面",
    "skeleton_king": "骷髅王", "death_prophet": "死亡先知", "phantom_assassin": "幻刺",
    "templar_assassin": "圣堂刺客", "viper": "冥界亚龙", "luna": "月骑",
    "dragon_knight": "龙骑士", "leshrac": "拉席克", "life_stealer": "小狗",
    "clinkz": "骨弓", "omniknight": "全能骑士", "enchantress": "小鹿",
    "huskar": "哈斯卡", "broodmother": "蜘蛛", "chaos_knight": "混沌骑士",
    "spectre": "幽鬼", "ancient_apparition": "冰魂", "ogre_magi": "蓝胖",
    "shadow_demon": "暗影恶魔", "lone_druid": "德鲁伊", "meepo": "地卜师",
    "nyx_assassin": "Nyx", "naga_siren": "娜迦海妖", "chen": "陈",
    "techies": "炸弹人", "rubick": "拉比克", "disruptor": "干扰者",
    "brewmaster": "酒仙", "invoker": "卡尔", "silencer": "沉默术士",
    "bristleback": "刚背兽", "skywrath_mage": "天怒法师", "abaddon": "亚巴顿",
    "elder_titan": "上古巨神", "legion_commander": "军团指挥官", "ember_spirit": "灰烬之灵",
    "earth_spirit": "土猫", "void_spirit": "虚空假面", "winter_wyvern": "寒冬飞龙",
    "underlord": "深渊领主", "abyssal_underlord": "深渊领主",
}

# 物品控制台名称（item_xxx）→ 中文名
ITEM_CN = {
    "item_blink": "跳刀", "item_shivas_guard": "希瓦", "item_black_king_bar": "BKB",
    "item_blade_mail": "刃甲", "item_heart": "强袭胸甲", "item_maelstrom": "雷锤",
    "item_desolator": "黯灭", "item_armlet": "臂章", "item_sange_and_yasha": "散失",
    "item_assault": "强袭", "item_butterfly": "蝴蝶", "item_diffusal_blade": "散失",
    "item_abyssal_blade": "大晕锤", "item_vanguard": "先锋", "item_crimson_guard": "血棘",
    "item_radiance": "辉耀", "item_mask_of_madness": "魔棒", "item_desolator": "黯灭",
    "item_urn_of_shadows": "骨灰", "item_medallion_of_courage": "勋章",
    "item_solar_crest": "银月之晶", "item_hand_of_midas": "点金手", "item_travel_boots": "飞鞋",
    "item_power_treads": "假腿", "item_phase_boots": "相位", "item_boots_of_travel": "飞鞋",
    "item_arcane_boots": "秘法鞋", "item_guardian_greaves": "护甲", "item_mekansm": "梅肯",
    "item_glimmer_cape": "微光", "item_aether_lens": "以太透镜",
    "item_force_staff": "推杖", "item_hurricane_pike": "风杖", "item_orchid": "紫苑",
    "item_bloodthorn": "血棘", "item_soul_ring": "魂戒", "item_arcane_ring": "秘法戒",
    "item_veil_of_discord": "纷争", "item_pipe": "笛子", "item_heavens_halberd": "天堂",
    "item_mjollnir": "大雷锤", "item_satanic": "撒旦", "item_skadi": "冰眼",
    "item_octarine_core": "蓝杖", "item_ethereal_blade": "虚无",
    "item_ghost_scepter": "微光", "item_lotus_orb": "莲花",
    "item_manta": "分身", "item_necronomicon": "死灵书",
    "item_rod_of_atos": "阿托斯", "item_iron_talon": "铁意",
}


def hero_display_name(hero_name: str) -> str:
    """返回英雄中文名或英文名"""
    if not hero_name:
        return "未知"
    key = hero_name.replace("npc_dota_hero_", "")
    return HERO_CN.get(key, key.replace("_", " ").title())


def item_display_name(item_name: str) -> str:
    """返回物品中文名或英文名"""
    if not item_name:
        return "空"
    key = item_name.replace("item_", "")
    return ITEM_CN.get(key, key.replace("_", " ").title())


# 英雄属性类型
HERO_PRIMARY_ATTR = {
    "antimage": "agi", "axe": "str", "bane": "int", "bloodseeker": "agi",
    "crystal_maiden": "int", "dark_seer": "int", "dawnbreaker": "str",
    "dazzle": "int", "earthshaker": "str", "juggernaut": "agi", "mirana": "agi",
    "morphling": "agi", "nevermore": "agi", "night_stalker": "str",
    "phantom_lancer": "agi", "puck": "int", "pudge": "str", "razor": "agi",
    "sand_king": "str", "storm_spirit": "int", "sven": "str", "tiny": "str",
    "windrunner": "agi", "zuus": "int", "lina": "int", "lich": "int",
    "lion": "int", "shadow_shaman": "int", "slardar": "str", "tidehunter": "str",
    "witch_doctor": "int", "enigma": "int", "tinker": "int", "sniper": "agi",
    "necrolyte": "int", "warlock": "int", "beastmaster": "str",
    "queenofpain": "int", "venomancer": "agi", "faceless_void": "agi",
    "skeleton_king": "str", "death_prophet": "int", "phantom_assassin": "agi",
    "pugna": "int", "templar_assassin": "agi", "viper": "agi", "luna": "agi",
    "dragon_knight": "str", "leshrac": "int", "life_stealer": "str",
    "clinkz": "agi", "omniknight": "str", "enchantress": "int", "huskar": "str",
    "chaos_knight": "str", "spectre": "agi", "invoker": "int",
    "legion_commander": "str", "ember_spirit": "agi", "skywrath_mage": "int",
    "bristleback": "str", "abaddon": "str", "rubick": "int", "disruptor": "int",
}

def get_primary_attr(hero_name: str) -> str:
    key = hero_name.replace("npc_dota_hero_", "")
    return HERO_PRIMARY_ATTR.get(key, "str")
