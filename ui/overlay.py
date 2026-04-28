"""悬浮窗（第一屏）：游戏上方半透明紧凑提示"""
import sys
import requests
import logging
from typing import Optional, Dict, Any

try:
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                                   QLabel, QFrame)
    from PyQt5.QtCore import QTimer, Qt, QPoint, pyqtSignal, QSize
    from PyQt5.QtGui import QFont, QPalette, QColor, QPainter, QBrush, QPen, QCursor
    PYQT5_AVAILABLE = True
except ImportError:
    PYQT5_AVAILABLE = False

from config import GSI_HOST, GSI_PORT, OVERLAY_WIDTH, OVERLAY_HEIGHT, OVERLAY_POS_X, OVERLAY_POS_Y, UI_REFRESH_MS
from hero_db import hero_display_name, item_display_name

logger = logging.getLogger("Overlay")


# ============== 颜色 ==============
C_BG = "#cc1a1a2e"       # 半透明深蓝背景
C_CARD = "#cc16213e"
C_ACCENT = "#e94560"
C_TEXT = "#eaeaea"
C_DIM = "#8b8b9e"
C_GOLD = "#ffd700"
C_RADIANT = "#4caf50"
C_DIRE = "#f44336"
C_PHASE = "#2196f3"


class OverlayWindow(QMainWindow if PYQT5_AVAILABLE else object):
    """游戏悬浮窗 - 置顶半透明紧凑显示"""

    def __init__(self, engine=None):
        if not PYQT5_AVAILABLE:
            return
        super().__init__()
        self.engine = engine
        self.state: Dict[str, Any] = {}
        self.rec: Dict[str, Any] = {}
        self.dragging = False
        self.drag_offset = QPoint()
        self._setup_ui()
        self._setup_refresh()

    def _setup_ui(self):
        # 窗口配置
        self.setFixedSize(OVERLAY_WIDTH, OVERLAY_HEIGHT)
        self.move(OVERLAY_POS_X, OVERLAY_POS_Y)
        self.setWindowFlags(
            Qt.FramelessWindowHint |      # 无边框
            Qt.WindowStaysOnTopHint |     # 始终置顶
            Qt.Tool |                      # 不出现在任务栏
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)  # 透明背景
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)  # 不抢焦点
        self.setMouseTracking(True)

        central = QWidget()
        central.setObjectName("overlay_central")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # 标题栏（可拖动提示）
        title_bar = self._build_title_bar()
        layout.addWidget(title_bar)

        # 英雄信息
        self.hero_frame = self._build_hero_info()
        layout.addWidget(self.hero_frame)

        # 阶段标签
        self.phase_label = QLabel("等待连接...")
        self.phase_label.setFont(QFont("微软雅黑", 11, QFont.Bold))
        self.phase_label.setStyleSheet(f"color: {C_PHASE}; background: transparent;")
        self.phase_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.phase_label)

        # 当前装备条
        self.items_label = QLabel("📦 装备: — — — — — —")
        self.items_label.setFont(QFont("Consolas", 9))
        self.items_label.setStyleSheet(f"color: {C_DIM}; background: transparent;")
        layout.addWidget(self.items_label)

        # 下一件推荐
        self.next_item_label = QLabel("⬆️ 下一件: 等待分析...")
        self.next_item_label.setFont(QFont("微软雅黑", 12, QFont.Bold))
        self.next_item_label.setStyleSheet(f"color: {C_GOLD}; background: transparent; padding: 4px; border-radius: 4px;")
        self.next_item_label.setWordWrap(True)
        layout.addWidget(self.next_item_label)

        # 胜率指示
        self.winrate_bar = QLabel("胜率: —")
        self.winrate_bar.setFont(QFont("Consolas", 10))
        self.winrate_bar.setStyleSheet(f"color: {C_RADIANT}; background: transparent;")
        layout.addWidget(self.winrate_bar)

        # KDA条
        self.kda_label = QLabel("KDA: —/—/—")
        self.kda_label.setFont(QFont("微软雅黑", 10))
        self.kda_label.setStyleSheet(f"color: {C_TEXT}; background: transparent;")
        layout.addWidget(self.kda_label)

        # 反制提示
        self.counter_label = QLabel("")
        self.counter_label.setFont(QFont("微软雅黑", 9))
        self.counter_label.setStyleSheet(f"color: {C_ACCENT}; background: transparent;")
        self.counter_label.setWordWrap(True)
        layout.addWidget(self.counter_label)

        # 实战提示
        self.tips_label = QLabel("")
        self.tips_label.setFont(QFont("微软雅黑", 9))
        self.tips_label.setStyleSheet(f"color: {C_DIM}; background: transparent;")
        self.tips_label.setWordWrap(True)
        layout.addWidget(self.tips_label)

        layout.addStretch()

    def _build_title_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("title_bar")
        bar.setStyleSheet("""
            #title_bar {
                background-color: #1a1a2e;
                border-radius: 6px;
                border: 1px solid #2a2a4e;
                padding: 4px 8px;
            }
        """)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(6, 2, 6, 2)

        title = QLabel("⚔️ Dota2 助手")
        title.setFont(QFont("微软雅黑", 10, QFont.Bold))
        title.setStyleSheet(f"color: {C_ACCENT};")
        layout.addWidget(title)

        layout.addStretch()

        self.status_dot = QLabel("●")
        self.status_dot.setFont(QFont("", 10))
        self.status_dot.setStyleSheet("color: #555;")
        layout.addWidget(self.status_dot)

        close_btn = QLabel("✕")
        close_btn.setFont(QFont("", 10))
        close_btn.setStyleSheet("color: #888; padding: 0 2px;")
        close_btn.setCursor(QCursor(Qt.PointingHandCursor))
        close_btn.mousePressEvent = lambda e: self.hide()
        layout.addWidget(close_btn)

        return bar

    def _build_hero_info(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("hero_frame")
        frame.setStyleSheet("""
            #hero_frame {
                background-color: #0d1a30;
                border-radius: 8px;
                border: 1px solid #1e3a5f;
                padding: 8px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(4, 4, 4, 4)

        self.hero_name_label = QLabel("未选择英雄")
        self.hero_name_label.setFont(QFont("微软雅黑", 14, QFont.Bold))
        self.hero_name_label.setStyleSheet(f"color: {C_GOLD};")
        self.hero_name_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hero_name_label)

        self.hero_detail_label = QLabel("Lv.1 | — — —")
        self.hero_detail_label.setFont(QFont("Consolas", 10))
        self.hero_detail_label.setStyleSheet(f"color: {C_DIM};")
        self.hero_detail_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hero_detail_label)

        return frame

    def _setup_refresh(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self._fetch_and_update)
        self.timer.start(UI_REFRESH_MS)

    def _fetch_and_update(self):
        try:
            r = requests.get(f"http://{GSI_HOST}:{GSI_PORT}/state", timeout=1.5)
            self.state = r.json()
            self._update()
        except Exception:
            self._show_offline()

    def _show_offline(self):
        self.status_dot.setStyleSheet("color: #555;")
        self.phase_label.setText("❌ 未连接 Dota2")
        self.next_item_label.setText("⬆️ 启动 Dota2 并开启 GSI")

    def _update(self):
        s = self.state
        connected = s.get("connected", False)

        if not connected:
            self._show_offline()
            return

        self.status_dot.setStyleSheet("color: #4caf50;")

        # 英雄信息
        hero_name = s.get("hero_display", "未知英雄")
        self.hero_name_label.setText(f"⚔️ {hero_name}")
        lvl = s.get("level", 1)
        gt = s.get("game_time", 0)
        mins = int(gt // 60)
        secs = int(gt % 60)
        hp = s.get("health", 0)
        max_hp = s.get("max_health", 1)
        hp_pct = int(hp / max_hp * 100) if max_hp > 0 else 0
        self.hero_detail_label.setText(f"Lv.{lvl} | {mins}:{secs:02d} | HP {hp_pct}%")

        # 阶段
        phase_map = {"draft": "📋 选人阶段", "early": "🌅 前期 0-8min", "mid": "⚔️ 中期 8-25min",
                     "late": "🔥 后期 25-45min", "endgame": "💀 大后期", "pregame": "⏳ 等待"}
        phase = s.get("phase", "pregame")
        self.phase_label.setText(phase_map.get(phase, phase))

        # 装备
        items = s.get("items", [])
        owned_keys = [item.get("name", "") for item in items]
        item_strs = [item_display_name(n) for n in owned_keys if n]
        while len(item_strs) < 6:
            item_strs.append("—")
        self.items_label.setText(f"📦 装备: {' | '.join(item_strs[:6])}")

        # 生成推荐
        if self.engine and hero_name != "未知英雄":
            rec = self.engine.recommend_items(
                s.get("hero"), owned_keys, int(gt), s.get("net_worth", 0),
                s.get("draft", {}).get("enemy_heroes", []), s.get("abilities", [])
            )
            self.rec = rec

            # 第一推荐
            recs = rec.get("recommendations", [])
            if recs:
                top = recs[0]
                cost = top.get("cost", 0)
                wr = top.get("win_rate", 0)
                note = top.get("note", "")
                gold = s.get("gold", 0)
                need = cost - gold
                if need > 0:
                    status_str = f"⬆️ {top.get('item_display', '')} | 胜率{wr*100:.0f}% | 还需{need}G"
                else:
                    status_str = f"✅ {top.get('item_display', '')} | 胜率{wr*100:.0f}% | 金币足够!"
                self.next_item_label.setText(status_str)
                # 胜率
                self.winrate_bar.setText(f"📈 推荐胜率: {wr*100:.1f}%")

            # 反制装备
            counter = rec.get("counter_items", [])
            if counter:
                c = counter[0]
                self.counter_label.setText(f"🎯 反制: {c.get('display', '')} | {c.get('reason', '')}")
            else:
                self.counter_label.setText("✅ 暂无敌方明显克制威胁")

            # 提示
            tips = rec.get("tips", [])
            if tips:
                self.tips_label.setText(tips[0])
        else:
            self.next_item_label.setText("⬆️ 等待英雄数据...")

        # KDA
        k, d, a = s.get("kills", 0), s.get("deaths", 0), s.get("assists", 0)
        self.kda_label.setText(f"KDA: {k} / {d} / {a}")

    # ============== 拖动支持 ==============
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.dragging:
            self.move(event.globalPos() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.dragging = False

    # 滚轮隐藏/显示
    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.show()
        else:
            self.hide()


def run_overlay(engine=None):
    if not PYQT5_AVAILABLE:
        print("[错误] PyQt5 不可用")
        return
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    w = OverlayWindow(engine)
    w.show()
    app.exec_()
