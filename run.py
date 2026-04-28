"""
Dota2 智能出装助手 - 主启动文件
用法: python run.py
启动顺序:
  1. GSI 服务器（Flask，监听 Dota2 推送）
  2. 数据加载（从 OpenDota API 拉取胜率数据）
  3. 推荐引擎初始化
  4. UI 界面启动（主窗口 + 悬浮窗）
"""
import sys
import os
import logging
import threading
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("Run")

# ============== 依赖检查 ==============
def check_deps():
    missing = []
    for pkg, imp in [
        ("flask", "flask"),
        ("flask-cors", "flask_cors"),
        ("requests", "requests"),
        ("pyqt5", "PyQt5"),
    ]:
        try:
            __import__(imp)
        except ImportError:
            missing.append(pkg)
    if missing:
        logger.error(f"缺少依赖: {missing}")
        logger.info("请运行: python install_deps.py")
        return False
    return True


def main():
    if not check_deps():
        input("按 Enter 退出...")
        return

    logger.info("=" * 50)
    logger.info("Dota2 智能出装助手 启动中...")
    logger.info("=" * 50)

    # ============== 1. 加载数据 ==============
    logger.info("[启动] 加载英雄/装备数据...")
    try:
        from data_fetcher import load_hero_item_stats
        stats = load_hero_item_stats()
        logger.info(f"[数据] 已加载 {len(stats)} 个英雄的统计数据")
    except Exception as e:
        logger.warning(f"[数据] 数据加载失败，使用内置推荐: {e}")
        stats = {}

    # ============== 2. 初始化推荐引擎 ==============
    from recommend import RecommendEngine
    engine = RecommendEngine(stats)
    logger.info("[推荐] 推荐引擎初始化完成")

    # ============== 3. 启动 GSI 服务器 ==============
    from gsi_server import run_gsi_server
    run_gsi_server()
    logger.info("[GSI] 游戏状态监听服务器已启动")

    # ============== 4. 启动 UI（子线程） ==============
    logger.info("[UI] 启动界面...")

    def launch_ui():
        from ui.main_window import run_main_window
        from ui.overlay import run_overlay
        import multiprocessing

        # 在 Windows 上使用 Process 而非 Thread（PyQt5 在子线程中可能出问题）
        if sys.platform == "win32":
            p_main = multiprocessing.Process(target=run_main_window, args=(engine,))
            p_overlay = multiprocessing.Process(target=run_overlay, args=(engine,))
            p_main.start()
            p_overlay.start()
            p_main.join()
            p_overlay.join()
        else:
            # macOS/Linux 直接在子线程运行
            t_main = threading.Thread(target=run_main_window, args=(engine,))
            t_overlay = threading.Thread(target=run_overlay, args=(engine,))
            t_main.start()
            t_overlay.start()
            t_main.join()
            t_overlay.join()

    ui_thread = threading.Thread(target=launch_ui, daemon=True)
    ui_thread.start()

    logger.info("=" * 50)
    logger.info("✅ 所有模块已启动！")
    logger.info("=" * 50)
    logger.info("📋 接下来请：")
    logger.info("   1. 运行 install_deps.py 安装依赖（如果尚未安装）")
    logger.info("   2. 运行 generate_gsi_config.py 生成 Dota2 GSI 配置文件")
    logger.info("   3. 重启 Dota2（确保已添加 -gamestateintegration 启动项）")
    logger.info("   4. 开始一局游戏，助手将自动检测并提供建议")
    logger.info("")
    logger.info("🖥️ 主界面（第二屏）: 完整阵容+出装分析")
    logger.info("🪟 悬浮窗（第一屏）: 实时出装提示")
    logger.info("")
    logger.info("按 Ctrl+C 退出")

    # 保持主线程存活
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        logger.info("收到退出信号，正在关闭...")
        sys.exit(0)


if __name__ == "__main__":
    main()
