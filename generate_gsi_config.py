"""
GSI 配置文件生成器
自动为 Dota2 生成 gamestate_integration 配置文件，并提供启动项设置指引
"""
import os
import sys

# ============== 配置 ==============
GSI_TOKEN = "dota2advisor2026"
GSI_PORT = 3500
GSI_SERVER_URL = f"http://localhost:{GSI_PORT}/"

# Dota2 Steam 目录（常见路径）
STEAM_PATHS = [
    r"C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game\dota\cfg\gamestate_integration",
    r"C:\Program Files\Steam\steamapps\common\dota 2 beta\game\dota\cfg\gamestate_integration",
    os.path.expanduser(r"~\Steam\steamapps\common\dota 2 beta\game\dota\cfg\gamestate_integration"),
]

CONFIG_FILE_NAME = "gamestate_integration_dota2advisor.cfg"
CONFIG_CONTENT = f'''
"Dota2 Advisor Configuration"
{{
    "uri"           "{GSI_SERVER_URL}"
    "timeout"       "5.0"
    "buffer"        "0.1"
    "throttle"      "0.1"
    "heartbeat"     "30.0"
    "data"
    {{
        "provider"      "1"
        "map"           "1"
        "player"        "1"
        "hero"          "1"
        "abilities"     "1"
        "items"         "1"
        "draft"         "1"
        "buildings"     "1"
    }}
    "auth"
    {{
        "token"         "{GSI_TOKEN}"
    }}
}}
'''.strip()


def find_steam_path() -> str | None:
    for path in STEAM_PATHS:
        if os.path.exists(os.path.dirname(os.path.dirname(os.path.dirname(path)))):
            return path
    return None


def auto_detect_dota2_path() -> str | None:
    """尝试自动检测 Dota2 安装路径"""
    import winreg
    paths_to_try = [
        r"SOFTWARE\Valve\Steam",
        r"SOFTWARE\WOW6432Node\Valve\Steam",
    ]
    for subkey in paths_to_try:
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey)
            install_path, _ = winreg.QueryValueEx(key, "InstallPath")
            dota2_path = os.path.join(install_path, r"steamapps\common\dota 2 beta\game\dota\cfg\gamestate_integration")
            if os.path.exists(os.path.dirname(os.path.dirname(os.path.dirname(dota2_path)))):
                return dota2_path
        except Exception:
            pass
    return None


def generate_config():
    print("=" * 60)
    print("  Dota2 GSI 配置文件生成器")
    print("=" * 60)
    print()

    # 1. 查找/询问 Dota2 路径
    gsi_dir = auto_detect_dota2_path()

    if not gsi_dir:
        print("⚠️  无法自动找到 Dota2 安装路径")
        print("请手动找到 Dota2 安装目录下的 cfg 文件夹")
        print("通常路径是:")
        for p in STEAM_PATHS:
            print(f"  {p}")
        print()
        manual = input("请手动输入完整路径（直接回车使用第一个默认路径）:\n").strip()
        if manual:
            gsi_dir = manual
        else:
            gsi_dir = STEAM_PATHS[0]

    gsi_dir = gsi_dir.replace("/", "\\")
    if not gsi_dir.endswith("gamestate_integration"):
        gsi_dir = os.path.join(gsi_dir, "gamestate_integration")
    gsi_dir = gsi_dir.replace("gamestate_integration\\", "").replace("gamestate_integration", "")
    gsi_dir = os.path.join(gsi_dir, "gamestate_integration")

    print(f"📂 GSI 配置目录: {gsi_dir}")

    # 2. 创建目录
    try:
        os.makedirs(gsi_dir, exist_ok=True)
        print(f"✅ 目录已创建/存在")
    except Exception as e:
        print(f"❌ 无法创建目录: {e}")
        return False

    # 3. 写入配置文件
    config_path = os.path.join(gsi_dir, CONFIG_FILE_NAME)
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            f.write(CONFIG_CONTENT)
        print(f"✅ 配置文件已写入: {config_path}")
    except Exception as e:
        print(f"❌ 写入配置文件失败: {e}")
        return False

    print()
    print("=" * 60)
    print("  重要：设置 Dota2 启动项")
    print("=" * 60)
    print()
    print("⚠️  必须为 Dota2 添加 -gamestateintegration 启动参数")
    print()
    print("设置步骤:")
    print("  1. 在 Steam 库中右键点击 Dota 2 → 属性")
    print("  2. 点击『通用』选项卡")
    print("  3. 在『启动选项』中输入:  -gamestateintegration")
    print()
    print("=" * 60)
    print("  全部完成！请重启 Dota2 客户端")
    print("=" * 60)
    print()
    print("验证方法:")
    print("  1. 启动本工具: python run.py")
    print("  2. 打开 Dota2（已添加启动项）")
    print("  3. 开始一局游戏")
    print("  4. 查看悬浮窗和第二屏界面")
    print()
    return True


if __name__ == "__main__":
    generate_config()
