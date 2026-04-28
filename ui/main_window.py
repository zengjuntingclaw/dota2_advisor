"""主界面（第二屏）：完整阵容分析 + 出装推荐页面"""
import sys
import requests
import threading
import time
import logging
from typing import Optional, Dict, Any

try:
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                                   QLabel, QScrollArea, QFrame, QTableWidget, QTableWidgetItem,
                                   QProgressBar, QGroupBox, QGridLayout, QTabWidget)
    from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal, QSize
    from PyQt5.QtGui import QFont, QPalette, QColor, QIcon, QPainter, QBrush, QPen
    PYQT5_AVAILABLE = True
except ImportError:
    PYQT5_AVAILABLE = False
    print("[警告] PyQt5 未安装，请运行 install_deps.py 安装依赖")

from config import GSI_HOST, GSI_PORT, MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT, MAIN_WINDOW_TITLE, UI_REFRESH_MS
from hero_db import hero_display_name, item_display_name
from recommend import RecommendEngine

logger = logging.getLogger("MainWindow")


# ============== 颜色主题 ==============
COLOR_BG = "#1a1a2e"
COLOR_CARD = "#16213e"
COLOR_ACCENT = "#e94560"
COLOR_TEXT = "#eaeaea"
COLOR_TEXT_DIM = "#8b8b9e"
COLOR_RADIANT = "#4caf50"
COLOR_DIRE = "#f44336"
COLOR_PHASE = "#2196f3"
COLOR_WINRATE_HIGH = "#4caf50"
COLOR_WINRATE_MID = "#ff9800"
COLOR_WINRATE_LOW = "#f44336"
COLOR_GOLD = "#ffd700"


class MainWindow(QMainWindow if PYQT5_AVAILABLE else object):
    """主界面（第二屏），全功能推荐展示"""

    def __init__(self, engine: Optional[RecommendEngine] = None):
        if not PYQT5_AVAILABLE:
            return
        super().__init__()
        self.engine = engine
        self.current_state: Dict[str, Any] = {}
        self.current_recommendation: Dict[str, Any] = {}
        self._setup_ui()
        self._setup_refresh()

    def _setup_ui(self):
        self.setWindowTitle(MAIN_WINDOW_TITLE)
        self.setGeometry(100, 100, MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT)
        self.setStyleSheet(f"background-color: {COLOR_BG}; color: {COLOR_TEXT};")
        self.setMinimumSize(MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # 左侧：游戏状态卡片
        left_panel = self._build_left_panel()
        main_layout.addWidget(left_panel, 2)

        # 右侧：推荐内容（分标签）
        self.right_tabs = self._build_right_tabs()
        main_layout.addWidget(self.right_tabs, 3)

    def _build_left_panel(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet(f"background-color: {COLOR_CARD}; border-radius: 12px; padding: 16px;")
        layout = QVBoxLayout(frame)
        layout.setSpacing(12)

        # 标题
        title = QLabel("🎮 当前对局状态")
        title.setFont(QFont("微软雅黑", 16, QFont.Bold))
        title.setStyleSheet(f"color: {COLOR_ACCENT};")
        layout.addWidget(title)

        self.status_labels = {}
        fields = [
            ("连接状态", "status"),
            ("游戏阶段", "phase"),
            ("英雄", "hero"),
            ("等级", "level"),
            ("KDA", "kda"),
            ("净资产", "net_worth"),
            ("当前金币", "gold"),
            ("游戏时间", "game_time"),
            ("防御塔", "towers"),
            ("Roshan", "roshan"),
        ]
        for label, key in fields:
            row = QHBoxLayout()
            lbl_name = QLabel(label)
            lbl_name.setFont(QFont("微软雅黑", 11))
            lbl_name.setStyleSheet(f"color: {COLOR_TEXT_DIM};")
            lbl_val = QLabel("—")
            lbl_val.setFont(QFont("微软雅黑", 12, QFont.Bold))
            lbl_val.setStyleSheet(f"color: {COLOR_TEXT};")
            self.status_labels[key] = lbl_val
            row.addWidget(lbl_name)
            row.addStretch()
            row.addWidget(lbl_val)
            layout.addLayout(row)

        # 当前装备
        equip_title = QLabel("📦 当前装备")
        equip_title.setFont(QFont("微软雅黑", 13, QFont.Bold))
        equip_title.setStyleSheet(f"color: {COLOR_TEXT};")
        layout.addWidget(equip_title)
        self.item_labels: list = []
        for i in range(6):
            lbl = QLabel("空")
            lbl.setFont(QFont("Consolas", 10))
            lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM}; background-color: #0d1321; border-radius: 4px; padding: 4px;")
            self.item_labels.append(lbl)
            layout.addWidget(lbl)

        # 技能
        skill_title = QLabel("⚡ 技能")
        skill_title.setFont(QFont("微软雅黑", 13, QFont.Bold))
        skill_title.setStyleSheet(f"color: {COLOR_TEXT};")
        layout.addWidget(skill_title)
        self.skill_labels: list = []
        for i in range(4):
            lbl = QLabel("—")
            lbl.setFont(QFont("Consolas", 10))
            lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM};")
            self.skill_labels.append(lbl)
            layout.addWidget(lbl)

        layout.addStretch()
        return frame

    def _build_right_tabs(self) -> QTabWidget:
        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane {{ background-color: {COLOR_CARD}; border-radius: 8px; }}
            QTabBar::tab {{ background: {COLOR_BG}; color: {COLOR_TEXT_DIM}; padding: 8px 16px; border-radius: 6px; margin: 2px; }}
            QTabBar::tab:selected {{ background: {COLOR_ACCENT}; color: white; }}
        """)

        tabs.addTab(self._build_item_tab(), "⚔️ 出装推荐")
        tabs.addTab(self._build_counter_tab(), "🎯 反制装备")
        tabs.addTab(self._build_draft_tab(), "📋 选人建议")
        tabs.addTab(self._build_tips_tab(), "💡 实战提示")

        return tabs

    def _build_item_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(8)

        self.phase_label = QLabel("阶段: 等待数据...")
        self.phase_label.setFont(QFont("微软雅黑", 14, QFont.Bold))
        self.phase_label.setStyleSheet(f"color: {COLOR_PHASE}; padding: 8px;")
        layout.addWidget(self.phase_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background-color: transparent; border: none;")

        self.item_list_widget = QWidget()
        self.item_list_layout = QVBoxLayout(self.item_list_widget)
        self.item_list_layout.setSpacing(6)
        scroll.setWidget(self.item_list_widget)
        layout.addWidget(scroll)

        return w

    def _build_counter_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        self.counter_label = QLabel("💊 反制装备建议（根据敌方阵容）")
        self.counter_label.setFont(QFont("微软雅黑", 13, QFont.Bold))
        self.counter_label.setStyleSheet(f"color: {COLOR_ACCENT};")
        layout.addWidget(self.counter_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background-color: transparent; border: none;")
        self.counter_list_widget = QWidget()
        self.counter_list_layout = QVBoxLayout(self.counter_list_widget)
        scroll.setWidget(self.counter_list_widget)
        layout.addWidget(scroll)
        return w

    def _build_draft_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        title = QLabel("🎯 当前选人阵容")
        title.setFont(QFont("微软雅黑", 14, QFont.Bold))
        title.setStyleSheet(f"color: {COLOR_ACCENT};")
        layout.addWidget(title)

        self.draft_info = QLabel("等待选人数据...")
        self.draft_info.setFont(QFont("微软雅黑", 11))
        self.draft_info.setStyleSheet(f"color: {COLOR_TEXT_DIM};")
        self.draft_info.setWordWrap(True)
        layout.addWidget(self.draft_info)

        self.pick_suggestions = QLabel("")
        self.pick_suggestions.setFont(QFont("微软雅黑", 12))
        self.pick_suggestions.setStyleSheet(f"color: {COLOR_GOLD};")
        self.pick_suggestions.setWordWrap(True)
        layout.addWidget(self.pick_suggestions)

        layout.addStretch()
        return w

    def _build_tips_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        title = QLabel("💡 实战提示")
        title.setFont(QFont("微软雅黑", 14, QFont.Bold))
        title.setStyleSheet(f"color: {COLOR_ACCENT};")
        layout.addWidget(title)
        self.tips_label = QLabel("")
        self.tips_label.setFont(QFont("微软雅黑", 12))
        self.tips_label.setStyleSheet(f"color: {COLOR_TEXT}; line-height: 180%;")
        self.tips_label.setWordWrap(True)
        layout.addWidget(self.tips_label)
        layout.addStretch()
        return w

    def _setup_refresh(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self._fetch_and_update)
        self.timer.start(UI_REFRESH_MS)

    def _fetch_and_update(self):
        try:
            r = requests.get(f"http://{GSI_HOST}:{GSI_PORT}/state", timeout=2)
            self.current_state = r.json()
            self._update_ui()
        except Exception as e:
            self._show_offline()

    def _show_offline(self):
        self.status_labels["status"].setText("❌ 未连接")
        self.status_labels["status"].setStyleSheet("color: #f44336;")

    def _update_ui(self):
        s = self.current_state
        if not s.get("connected"):
            self._show_offline()
            return

        # 状态标签
        self.status_labels["status"].setText("✅ 已连接")
        self.status_labels["status"].setStyleSheet(f"color: {COLOR_RADIANT};")

        phase_map = {"draft": "选人阶段", "early": "前期 0-8min", "mid": "中期 8-25min",
                     "late": "后期 25-45min", "endgame": "大后期", "pregame": "等待开始"}
        phase = s.get("phase", "pregame")
        self.status_labels["phase"].setText(phase_map.get(phase, phase))
        self.phase_label.setText(f"⚔️ 当前阶段: {phase_map.get(phase, phase)} | 净资产: {s.get('net_worth', 0) // 1000}K 金")

        self.status_labels["hero"].setText(s.get("hero_display", "—"))
        self.status_labels["level"].setText(f"Lv.{s.get('level', 1)}")
        k, d, a = s.get("kills", 0), s.get("deaths", 0), s.get("assists", 0)
        self.status_labels["kda"].setText(f"{k}/{d}/{a}")
        self.status_labels["net_worth"].setText(f"{s.get('net_worth', 0) // 1000}K")
        self.status_labels["gold"].setText(f"{s.get('gold', 0)}")
        gt = s.get("game_time", 0)
        mins = int(gt // 60)
        secs = int(gt % 60)
        self.status_labels["game_time"].setText(f"{mins}:{secs:02d}")
        self.status_labels["roshan"].setText(s.get("roshan_state", "未重生"))

        # 防御塔
        towers = s.get("buildings", {})
        r_t = sum(1 for k, v in towers.get("radiant", {}).items() if "tower" in k and v > 0)
        d_t = sum(1 for k, v in towers.get("dire", {}).items() if "tower" in k and v > 0)
        self.status_labels["towers"].setText(f"天辉 {r_t}/10  |  夜魇 {d_t}/10")

        # 装备
        items = s.get("items", [])
        for i in range(6):
            if i < len(items):
                item_name = items[i].get("name", "")
                self.item_labels[i].setText(f"  {item_display_name(item_name)}")
                self.item_labels[i].setStyleSheet(
                    f"color: {COLOR_GOLD}; background-color: #0d1321; border-radius: 4px; padding: 4px;")
            else:
                self.item_labels[i].setText("  空")
                self.item_labels[i].setStyleSheet(
                    f"color: #555; background-color: #0d1321; border-radius: 4px; padding: 4px;")

        # 技能
        abilities = s.get("abilities", [])
        for i in range(4):
            if i < len(abilities):
                ab = abilities[i]
                name = ab.get("name", "—").replace("special_bonus_", "")
                lvl = ab.get("level", 0)
                cd = ab.get("cooldown", 0)
                can = "✅" if ab.get("can_cast") else "❌"
                self.skill_labels[i].setText(f"  {can} [{lvl}] {name} {'CD:'+str(cd)+'s' if cd else ''}")
            else:
                self.skill_labels[i].setText("  —")

        # 生成推荐
        if self.engine and s.get("hero"):
            hero_name = s.get("hero")
            owned_items = [item.get("name", "") for item in s.get("items", [])]
            game_time = int(s.get("game_time", 0))
            net_worth = s.get("net_worth", 0)
            enemies = s.get("draft", {}).get("enemy_heroes", [])
            rec = self.engine.recommend_items(hero_name, owned_items, game_time, net_worth, enemies, abilities)
            self.current_recommendation = rec
            self._update_item_list(rec)
            self._update_counter_list(rec)
            self._update_tips(rec)

        # 选人阶段
        if phase == "draft":
            self._update_draft(s)

    def _update_item_list(self, rec: Dict):
        # 清空旧内容
        while self.item_list_layout.count():
            child = self.item_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        phase_display = rec.get("phase_display", "")
        net_worth_k = rec.get("net_worth_k", 0)

        phase_header = QLabel(f"📦 {phase_display} 推荐出装（净资产 {net_worth_k}K）")
        phase_header.setFont(QFont("微软雅黑", 12, QFont.Bold))
        phase_header.setStyleSheet(f"color: {COLOR_TEXT}; padding: 4px;")
        self.item_list_layout.addWidget(phase_header)

        for item in rec.get("recommendations", []):
            card = self._make_item_card(item)
            self.item_list_layout.addWidget(card)

        if not rec.get("recommendations"):
            no_rec = QLabel("⚠️ 暂无推荐数据，请等待英雄信息加载")
            no_rec.setStyleSheet(f"color: {COLOR_TEXT_DIM}; padding: 8px;")
            self.item_list_layout.addWidget(no_rec)

    def _make_item_card(self, item: Dict) -> QFrame:
        card = QFrame()
        card.setStyleSheet(f"""
            background-color: #0d1f3c; border-radius: 8px;
            border: 1px solid #1e3a5f; padding: 10px; margin: 2px;
        """)
        layout = QHBoxLayout(card)

        # 物品名
        name_lbl = QLabel(f"🛡️ {item.get('item_display', '')}")
        name_lbl.setFont(QFont("微软雅黑", 13, QFont.Bold))
        name_lbl.setStyleSheet(f"color: {COLOR_GOLD};")
        layout.addWidget(name_lbl)

        layout.addStretch()

        # 胜率
        wr = item.get("win_rate", 0)
        wr_color = COLOR_WINRATE_HIGH if wr > 0.54 else (COLOR_WINRATE_MID if wr > 0.50 else COLOR_WINRATE_LOW)
        wr_lbl = QLabel(f"胜率 {wr*100:.1f}%")
        wr_lbl.setFont(QFont("Consolas", 11))
        wr_lbl.setStyleSheet(f"color: {wr_color};")
        layout.addWidget(wr_lbl)

        # 价格
        cost = item.get("cost", 0)
        cost_lbl = QLabel(f"💰 {cost}G")
        cost_lbl.setFont(QFont("Consolas", 10))
        cost_lbl.setStyleSheet(f"color: {COLOR_TEXT_DIM};")
        layout.addWidget(cost_lbl)

        return card

    def _update_counter_list(self, rec: Dict):
        while self.counter_list_layout.count():
            child = self.counter_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        for citem in rec.get("counter_items", []):
            card = QFrame()
            card.setStyleSheet(f"background-color: #1a0d2e; border-radius: 8px; border: 1px solid #4a1a6b; padding: 10px; margin: 2px;")
            layout = QHBoxLayout(card)
            icon = QLabel("🎯")
            icon.setFont(QFont("", 16))
            name = QLabel(citem.get("display", ""))
            name.setFont(QFont("微软雅黑", 12, QFont.Bold))
            name.setStyleSheet(f"color: {COLOR_ACCENT};")
            reason = QLabel(citem.get("reason", ""))
            reason.setFont(QFont("微软雅黑", 10))
            reason.setStyleSheet(f"color: {COLOR_TEXT_DIM};")
            layout.addWidget(icon)
            layout.addWidget(name)
            layout.addWidget(reason)
            layout.addStretch()
            self.counter_list_layout.addWidget(card)

        if not rec.get("counter_items"):
            no_counter = QLabel("✅ 暂未检测到特定克制威胁")
            no_counter.setStyleSheet(f"color: {COLOR_RADIANT}; padding: 8px;")
            self.counter_list_layout.addWidget(no_counter)

    def _update_tips(self, rec: Dict):
        tips = rec.get("tips", [])
        if tips:
            self.tips_label.setText("\n".join(tips))
        else:
            self.tips_label.setText("💡 专注于当前出装，注意保持经济优势")

    def _update_draft(self, s: Dict):
        draft = s.get("draft", {})
        picks = draft.get("pick", [])
        bans = draft.get("ban", [])

        # 阵容展示
        radiant = [p for p in picks if p.get("team") == "radiant"]
        dire = [p for p in picks if p.get("team") == "dire"]

        lines = ["<b>天辉 Radiant:</b> " + " | ".join(p.get("hero_display", "") for p in radiant)]
        lines.append("<b>夜魇 Dire:  </b> " + " | ".join(p.get("hero_display", "") for p in dire))
        self.draft_info.setText("\n".join(lines))

        # 推荐选人
        if self.engine:
            our_picks = [p.get("hero", "") for p in radiant]
            their_picks = [p.get("hero", "") for p in dire]
            rec_picks = self.engine.recommend_picks(picks, "radiant", our_picks, their_picks)
            if rec_picks:
                suggestions = [f"{p['hero'].replace('_', ' ').title()} → {p['reason']}" for p in rec_picks[:5]]
                self.pick_suggestions.setText("推荐选人:\n" + "\n".join(f"  ➤ {s}" for s in suggestions))
            else:
                self.pick_suggestions.setText("等待更多阵容信息...")

    def showMaximized(self):
        self.show()
        # 尝试移动到第二屏幕
        try:
            screen_count = QApplication.desktop().screenCount()
            if screen_count >= 2:
                screen_geo = QApplication.desktop().screenGeometry(1)
                self.move(screen_geo.topLeft())
        except Exception:
            pass


def run_main_window(engine: Optional[RecommendEngine] = None):
    if not PYQT5_AVAILABLE:
        print("[错误] PyQt5 不可用")
        return
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    w = MainWindow(engine)
    w.showMaximized()
    app.exec_()
