"""目录权限探测、修复与独立状态页（Windows）。

背景：宿主以管理员身份运行，它创建的目录在部分机器上会留下只允许提权进程
访问的 ACL，普通权限读取会报 `WinError 5`。上游遇到这种目录只打一条 warning
然后跳过，用户看不到。

这里负责：
1. 扫出受检目录（custom_teams / ok_import / 工坊缓存）的可读状态与不可读子目录；
2. 用 `takeown` + `icacls` 把继承权限还原（保留全部原有函数签名）；
3. 提供可复用的 `PermissionsTab` 子页与纯 CPU 绘制的表格 Delegate（零 `setCellWidget`）。
"""

import os
import subprocess
import sys
import threading
from pathlib import Path

import shiboken6
from PySide6.QtCore import QEvent, QObject, QRect, QRectF, QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QBrush, QColor, QDesktopServices, QFont, QFontMetrics, QPainter, QPen,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QStyle,
    QStyleOptionViewItem, QStyledItemDelegate, QTableWidgetItem, QVBoxLayout,
)

from ok.core.script_packager import get_ok_import_folder
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.components import NoticeBanner
from ok.ui.qt.kit.dialogs import confirm
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.table import SELECTION_ALPHA, Table, _TableItemDelegate
from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, rgba, theme
from ok.ui.qt.widget.CustomTab import CustomTab

from src.char.CustomCharLoader import get_custom_team_root

from .common import ChineseText, cache_dir, locale_name

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
PILL_TONE_ROLE = Qt.ItemDataRole.UserRole + 2
ACTIONS_ROLE = Qt.ItemDataRole.UserRole + 3


def _is_zh() -> bool:
    name = locale_name().lower()
    return not name or name.startswith("zh")


def _tr(zh: str, en: str) -> str:
    return zh if _is_zh() else en


def is_elevated() -> bool:
    """当前进程是否具备管理员权限 —— 改 ACL 的前提。"""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def can_list(path: Path) -> bool:
    """能否枚举目录内容 —— 比 os.access 更接近实际使用场景。"""
    try:
        next(path.iterdir(), None)
        return True
    except OSError:
        return False


def inspect_roots(roots) -> tuple:
    """扫描 [(label, Path)]，返回 (root_entries, denied_entries)。

    root_entries 每项描述一个受检根目录状态：ok / denied / missing。
    denied_entries 与 scan_roots 返回结构完全一致。
    """
    root_entries = []
    denied = []
    for label, raw_root in roots:
        if raw_root is None:
            root_entries.append({
                "label": str(label),
                "path": None,
                "status": "missing",
                "child_count": 0,
                "denied_count": 0,
                "reason": "路径未配置",
            })
            continue
        root = Path(raw_root)
        try:
            exists = root.exists()
        except OSError as error:
            denied.append({"path": root, "root": label, "reason": f"根目录不可访问（{error.strerror or error}）"})
            root_entries.append({
                "label": str(label),
                "path": root,
                "status": "denied",
                "child_count": 0,
                "denied_count": 1,
                "reason": "根目录本身不可读",
            })
            continue
        if not exists:
            root_entries.append({
                "label": str(label),
                "path": root,
                "status": "missing",
                "child_count": 0,
                "denied_count": 0,
                "reason": "目录尚未创建",
            })
            continue
        try:
            if not root.is_dir():
                root_entries.append({
                    "label": str(label),
                    "path": root,
                    "status": "missing",
                    "child_count": 0,
                    "denied_count": 0,
                    "reason": "路径不是目录",
                })
                continue
        except OSError:
            denied.append({"path": root, "root": label, "reason": "根目录本身不可读"})
            root_entries.append({
                "label": str(label),
                "path": root,
                "status": "denied",
                "child_count": 0,
                "denied_count": 1,
                "reason": "根目录本身不可读",
            })
            continue
        try:
            items = list(root.iterdir())
        except OSError:
            denied.append({"path": root, "root": label, "reason": "根目录本身不可读"})
            root_entries.append({
                "label": str(label),
                "path": root,
                "status": "denied",
                "child_count": 0,
                "denied_count": 1,
                "reason": "根目录本身不可读",
            })
            continue

        children = []
        denied_here = 0
        for item in items:
            try:
                is_dir = item.is_dir()
            except OSError:
                denied.append({"path": item, "root": label, "reason": "目录不可枚举（ACL 拒绝）"})
                denied_here += 1
                continue
            if is_dir:
                children.append(item)

        for child in children:
            if not can_list(child):
                denied.append({"path": child, "root": label, "reason": "目录不可枚举（ACL 拒绝）"})
                denied_here += 1

        root_entries.append({
            "label": str(label),
            "path": root,
            "status": "denied" if denied_here else "ok",
            "child_count": len(children),
            "denied_count": denied_here,
            "reason": (
                f"{denied_here} 个子目录不可读" if denied_here
                else f"可读（{len(children)} 个子目录）"
            ),
        })
    return root_entries, denied


def scan_roots(roots) -> list:
    """roots: [(label, Path)]，返回读不了的目录列表。"""
    _, denied = inspect_roots(roots)
    return denied


def _run(args, timeout: int = 60):
    # Windows 自带工具输出的是本地代码页（中文系统为 GBK），
    # 用 UTF-8 解码会在 reader 线程里抛 UnicodeDecodeError。
    encoding = "mbcs" if sys.platform == "win32" else "utf-8"
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        timeout=timeout,
        creationflags=CREATE_NO_WINDOW,
    )


def repair(path: Path) -> tuple:
    """把目录的所有权收回并把权限重置为继承。返回 (是否成功, 摘要)。"""
    if sys.platform != "win32":
        return False, "only windows"
    path = Path(path)
    if not path.exists():
        return False, "folder not found"
    if not is_elevated():
        return False, "not elevated: restart ok-ww as administrator"

    notes = []
    outputs = []
    try:
        taken = _run(["takeown", "/f", str(path), "/r", "/d", "y"])
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"takeown failed to start: {error}"
    outputs.append((taken.stdout or "") + (taken.stderr or ""))
    if taken.returncode != 0:
        notes.append("takeown rc=%d" % taken.returncode)

    # /reset 会删除显式 ACE，恢复从父目录继承 —— 比 /grant 更干净。
    try:
        reset = _run(["icacls", str(path), "/reset", "/t", "/c", "/q"])
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"icacls failed to start: {error}"
    outputs.append((reset.stdout or "") + (reset.stderr or ""))

    if reset.returncode != 0:
        user = os.environ.get("USERNAME", "")
        try:
            granted = _run(["icacls", str(path), "/grant", f"{user}:(OI)(CI)F", "/t", "/c", "/q"])
        except (OSError, subprocess.SubprocessError) as error:
            return False, f"icacls grant failed: {error}"
        outputs.append((granted.stdout or "") + (granted.stderr or ""))
        if granted.returncode != 0:
            return False, _tail(outputs) or f"icacls rc={granted.returncode}"
        notes.append("granted instead of reset")

    if can_list(path):
        return True, ", ".join(notes) or "ok"
    return False, _tail(outputs) or "still unreadable after repair"


def _tail(outputs, limit: int = 240) -> str:
    text = " ".join(part.strip() for part in outputs if part and part.strip())
    text = " ".join(text.split())
    return text[-limit:]


# ------------------------------------------------------------ UI Helpers


def _table_mono_font(base_font: QFont) -> QFont:
    font = QFont(base_font)
    families = [f.strip().strip("\"'") for f in MONO_FONT_FAMILY.split(",") if f.strip()]
    if families and hasattr(font, "setFamilies"):
        font.setFamilies(families)
    elif families:
        font.setFamily(families[0])
    font.setStyleHint(QFont.StyleHint.Monospace)
    if hasattr(QFont, "Tag") and hasattr(font, "setFeature"):
        font.setFeature(QFont.Tag("tnum"), 1)
    return font


def _pill_palette(tone: str):
    dark = theme.is_dark()
    if tone == "info":
        base = QColor("#479EF5" if dark else "#0F6CBD")
        fill, outline = QColor(base), QColor(base)
        fill.setAlphaF(0.14)
        outline.setAlphaF(0.35)
        fg = QColor("#6CB4FA" if dark else "#0F6CBD")
        return fill, outline, fg
    if tone == "neutral":
        return theme.color("control"), theme.color("border_strong"), theme.color("text_secondary")
    tone_map = {
        "accent": ("accent", 0.15, 0.58, "text"),
        "success": ("success", 0.12, 0.34, "success"),
        "warning": ("warning", 0.13, 0.38, "warning"),
        "danger": ("danger", 0.13, 0.46, "danger"),
    }
    key, fa, oa, fg_key = tone_map.get(tone, ("text_tertiary", 0.12, 0.34, "text_secondary"))
    base = theme.color(key)
    fill, outline = QColor(base), QColor(base)
    fill.setAlphaF(fa)
    outline.setAlphaF(oa)
    return fill, outline, theme.color(fg_key)


def _paint_table_cell_chrome(painter: QPainter, table: Table, opt: QStyleOptionViewItem, index):
    """Shared background + corner clip helper for pure-CPU painted delegates."""
    cell = QRect(opt.rect)
    clip = table._cell_clip(cell)
    if clip is not None:
        antialiasing = QPainter.RenderHint.Antialiasing
        was_antialiased = painter.testRenderHint(antialiasing)
        painter.setRenderHint(antialiasing)
        painter.setClipPath(clip, Qt.ClipOperation.IntersectClip)
        painter.setRenderHint(antialiasing, was_antialiased)

    state = QStyle.StateFlag
    features = QStyleOptionViewItem.ViewItemFeature
    if opt.state & state.State_Selected:
        bg = QColor(theme.accent())
        bg.setAlphaF(SELECTION_ALPHA)
        background = QBrush(bg)
    elif index.row() == table._hovered_row:
        background = QBrush(theme.color("control" if theme.is_dark() else "control_hover"))
    elif opt.backgroundBrush.style() != Qt.BrushStyle.NoBrush:
        background = opt.backgroundBrush
    elif opt.features & features.Alternate:
        background = opt.palette.alternateBase()
    else:
        background = None
    if background is not None:
        painter.fillRect(cell, background)
    return cell


def _paint_table_grid_lines(painter: QPainter, table: Table, cell: QRect, viewport: QRect, column: int):
    painter.setPen(theme.color("border"))
    if not table._is_last_column(column) and cell.right() < viewport.right():
        painter.drawLine(cell.topRight(), cell.bottomRight())
    if cell.bottom() < viewport.bottom():
        painter.drawLine(cell.bottomLeft(), cell.bottomRight())


class _PillCellDelegate(_TableItemDelegate):
    """在 Kit Table 单元格内自绘状态胶囊，尊重叠层滚动条 inset 与禁用态变暗。"""

    def sizeHint(self, option, index) -> QSize:
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        font = QFont(option.font)
        font.setPixelSize(12)
        font.setWeight(QFont.Weight.DemiBold)
        metrics = QFontMetrics(font)
        return QSize(metrics.horizontalAdvance(text) + 30, max(option.rect.height(), 32))

    def paint(self, painter: QPainter, option, index) -> None:
        table = self.parent()
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        viewport = table.viewport().rect()
        painter.save()
        cell = _paint_table_cell_chrome(painter, table, opt, index)

        inset = table._overlay_inset(cell)
        content_rect = cell.adjusted(0, 0, -inset, 0)
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        if text:
            tone = str(index.data(PILL_TONE_ROLE) or "neutral")
            fill, outline, fg = _pill_palette(tone)
            font = QFont(opt.font)
            font.setPixelSize(12)
            font.setWeight(QFont.Weight.Medium)
            painter.setFont(font)
            metrics = painter.fontMetrics()
            max_w = max(24.0, float(content_rect.width()) - 12.0)
            pill_w = min(max_w, float(metrics.horizontalAdvance(text) + 16))
            pill_h = min(22.0, max(16.0, float(content_rect.height()) - 10.0))
            pill_rect = QRectF(
                content_rect.x() + (content_rect.width() - pill_w) / 2.0,
                content_rect.y() + (content_rect.height() - pill_h) / 2.0,
                pill_w,
                pill_h,
            )
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            if not (opt.state & QStyle.StateFlag.State_Enabled):
                painter.setOpacity(0.55)
            painter.setBrush(fill)
            painter.setPen(QPen(outline, 1.0))
            painter.drawRoundedRect(pill_rect.adjusted(0.5, 0.5, -0.5, -0.5), 6.0, 6.0)
            painter.setPen(fg)
            painter.drawText(
                pill_rect.adjusted(4.0, 0.0, -4.0, 0.0),
                Qt.AlignmentFlag.AlignCenter,
                metrics.elidedText(text, Qt.TextElideMode.ElideRight, int(max(8.0, pill_w - 8.0))),
            )
            painter.restore()

        _paint_table_grid_lines(painter, table, cell, viewport, index.column())
        painter.restore()


class _ActionCellDelegate(_TableItemDelegate):
    """纯 CPU 自绘表格内操作按钮（零 setCellWidget），尊重 _overlay_inset 与悬浮/按压态。"""

    action_triggered = Signal(int, str)

    def __init__(self, table: Table, column: int):
        super().__init__(table)
        self._table = table
        self._column = column
        self._hover_target = None    # (row, key)
        self._press_target = None    # (row, key)
        self._watching_vp = False
        vp = table.viewport()
        if vp is not None:
            vp.installEventFilter(self)
            self._watching_vp = True

    @staticmethod
    def _button_font(base_font: QFont) -> QFont:
        font = QFont(base_font)
        font.setPixelSize(12)
        font.setWeight(QFont.Weight.DemiBold)
        return font

    def _compute_buttons(self, content_rect: QRect, actions: list, base_font: QFont) -> list:
        if not actions:
            return []
        font = self._button_font(base_font)
        metrics = QFontMetrics(font)
        gap = 6.0
        pad_x = 18.0
        btn_h = min(26.0, max(20.0, float(content_rect.height()) - 12.0))
        widths = [max(44.0, float(metrics.horizontalAdvance(str(a.get("text") or ""))) + pad_x) for a in actions]
        total_w = sum(widths) + gap * max(0, len(widths) - 1)
        avail_w = max(24.0, float(content_rect.width()) - 12.0)
        if total_w > avail_w and total_w > 0:
            scale = avail_w / total_w
            widths = [max(24.0, w * scale) for w in widths]
            total_w = sum(widths) + gap * max(0, len(widths) - 1)
        x = float(content_rect.x()) + max(6.0, (float(content_rect.width()) - total_w) / 2.0)
        y = float(content_rect.y()) + (float(content_rect.height()) - btn_h) / 2.0
        layout = []
        for action, w in zip(actions, widths):
            layout.append((action, QRectF(x, y, w, btn_h)))
            x += w + gap
        return layout

    def _cell_actions(self, index):
        raw = index.data(ACTIONS_ROLE)
        return raw if isinstance(raw, list) else []

    def _hit_test(self, pos) -> tuple:
        table = self._table
        if not shiboken6.isValid(table):
            return None, None
        index = table.indexAt(pos)
        if not index.isValid() or index.column() != self._column:
            return None, None
        actions = self._cell_actions(index)
        if not actions:
            return None, None
        cell = table.visualRect(index)
        inset = table._overlay_inset(cell)
        content_rect = cell.adjusted(0, 0, -inset, 0)
        for action, rect in self._compute_buttons(content_rect, actions, table.font()):
            if rect.contains(pos) and action.get("enabled", True):
                return (index.row(), str(action.get("key") or "")), rect
        return None, None

    def eventFilter(self, watched, event) -> bool:
        if not shiboken6.isValid(self._table) or watched is not self._table.viewport():
            return False
        etype = event.type()
        if etype == QEvent.Type.MouseMove:
            hit, _ = self._hit_test(event.position().toPoint())
            if hit != self._hover_target:
                self._hover_target = hit
                watched.setCursor(
                    Qt.CursorShape.PointingHandCursor if hit is not None else Qt.CursorShape.ArrowCursor
                )
                watched.update()
        elif etype == QEvent.Type.Leave:
            if self._hover_target is not None or self._press_target is not None:
                self._hover_target = None
                self._press_target = None
                watched.unsetCursor()
                watched.update()
        elif etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            hit, _ = self._hit_test(event.position().toPoint())
            if hit is not None:
                self._press_target = hit
                watched.update()
                return True
        elif etype == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            pressed = self._press_target
            self._press_target = None
            if pressed is not None:
                hit, _ = self._hit_test(event.position().toPoint())
                watched.update()
                if hit == pressed:
                    self.action_triggered.emit(hit[0], hit[1])
                return True
        return False

    def sizeHint(self, option, index) -> QSize:
        actions = self._cell_actions(index)
        font = self._button_font(option.font)
        metrics = QFontMetrics(font)
        width = sum(max(44, metrics.horizontalAdvance(str(a.get("text") or "")) + 18) for a in actions)
        width += 6 * max(0, len(actions) - 1) + 16
        return QSize(max(width, 64), max(option.rect.height(), 36))

    def paint(self, painter: QPainter, option, index) -> None:
        table = self.parent()
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        viewport = table.viewport().rect()
        painter.save()
        cell = _paint_table_cell_chrome(painter, table, opt, index)

        inset = table._overlay_inset(cell)
        content_rect = cell.adjusted(0, 0, -inset, 0)
        actions = self._cell_actions(index)
        if actions:
            font = self._button_font(opt.font)
            painter.setFont(font)
            metrics = painter.fontMetrics()
            row = index.row()
            row_enabled = bool(opt.state & QStyle.StateFlag.State_Enabled)
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            for action, rect in self._compute_buttons(content_rect, actions, opt.font):
                key = str(action.get("key") or "")
                variant = str(action.get("variant") or "secondary")
                enabled = row_enabled and bool(action.get("enabled", True))
                hovered = enabled and self._hover_target == (row, key)
                pressed = enabled and self._press_target == (row, key)

                if variant == "danger":
                    base = theme.color("danger")
                    fill = QColor(base)
                    fill.setAlphaF(0.24 if pressed else (0.17 if hovered else 0.10))
                    border = QColor(base)
                    border.setAlphaF(0.55 if (hovered or pressed) else 0.34)
                    fg = base
                elif variant == "primary":
                    base = theme.accent()
                    fill = QColor(base)
                    fill.setAlphaF(0.92 if pressed else (0.98 if hovered else 0.88))
                    border = QColor(base)
                    fg = theme.color("on_accent")
                else:
                    fill = theme.color("control_hover" if (hovered or pressed) else "control")
                    border = theme.color("border_strong")
                    fg = theme.color("text")

                if not enabled:
                    painter.save()
                    painter.setOpacity(0.45)
                painter.setBrush(fill)
                painter.setPen(QPen(border, 1.0))
                painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 6.0, 6.0)
                painter.setPen(fg)
                painter.drawText(
                    rect.adjusted(4.0, 0.0, -4.0, 0.0),
                    Qt.AlignmentFlag.AlignCenter,
                    metrics.elidedText(
                        str(action.get("text") or ""),
                        Qt.TextElideMode.ElideRight,
                        int(max(8.0, rect.width() - 8.0)),
                    ),
                )
                if not enabled:
                    painter.restore()
            painter.restore()

        _paint_table_grid_lines(painter, table, cell, viewport, index.column())
        painter.restore()


# ------------------------------------------------------------ Permissions Tab


class PermissionsTab(ChineseText, CustomTab):
    """独立目录权限页：异步巡检受检目录、非管理员提醒、打开目录与提权修复。"""

    _scan_done = Signal(int, object)
    _repair_progress = Signal(str)
    _repair_done = Signal(int, object)
    health_changed = Signal(object)
    repaired = Signal()

    def __init__(self, roots_provider=None):
        super().__init__()
        self._roots_provider = roots_provider
        self._root_entries = []
        self._denied = []
        self._scan_gen = 0
        self._has_scanned = False
        self._repairing = False
        self._elevated = is_elevated()
        self._scan_done.connect(self._on_scan_done)
        self._repair_progress.connect(self._on_repair_progress)
        self._repair_done.connect(self._on_repair_done)
        self._build_ui()
        self._apply_elevation(self._elevated)
        self.refresh()

    @property
    def name(self):
        return _tr("目录权限", "Permissions")

    @property
    def icon(self):
        # ok/ui/qt/kit/icons.py 内无 "shield"，使用 "check"。
        return icon("check")

    def _collect_roots(self) -> list:
        if callable(self._roots_provider):
            return list(self._roots_provider())
        return [
            (self.t("custom_teams"), Path(get_custom_team_root())),
            (self.t("ok_import"), Path(get_ok_import_folder())),
            (_tr("工坊缓存", "Workshop cache"), Path(cache_dir())),
        ]

    # ---------------------------------------------------------------- UI

    def _build_ui(self):
        # ---------- 1. 非管理员权限提醒条 ----------
        self.elevation_banner = NoticeBanner(
            "warning",
            _tr(
                "修复权限需要管理员身份。当前为普通权限运行，仅支持检测与打开目录；如需修复 ACL，请以管理员身份重启 ok-ww。",
                "Repairing permissions requires administrator rights. Running without elevation — scan and open folders only; restart ok-ww as administrator to repair ACLs.",
            ),
            self.view,
        )
        self.elevation_banner.setObjectName("permsElevationBanner")
        self.elevation_banner.hide()
        self.add_widget(self.elevation_banner)

        # ---------- 2. 巡检总览与动作卡 ----------
        top_card = Card(self.view)
        top_layout = QVBoxLayout(top_card)
        top_layout.setContentsMargins(20, 16, 20, 16)
        top_layout.setSpacing(12)

        head_row = QHBoxLayout()
        head_row.setSpacing(8)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(Label(_tr("目录权限检查", "Folder permissions"), "subtitle", top_card))
        title_box.addWidget(Label(
            _tr(
                "检查自定义队伍、插件与工坊缓存目录是否可读，并提供一键打开与 ACL 修复。",
                "Check readability of custom teams, plugin, and workshop cache folders with one-click open and ACL repair.",
            ),
            "secondary", top_card, word_wrap=True,
        ))
        head_row.addLayout(title_box, 1)

        self.refresh_button = Button(self.t("Refresh"), icon="refresh", parent=top_card)
        self.refresh_button.clicked.connect(self.refresh)
        self.repair_button = Button(
            self.t("Repair permissions"), icon="gear", variant="danger", parent=top_card,
        )
        self.repair_button.clicked.connect(self._repair_permissions)
        head_row.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignVCenter)
        head_row.addWidget(self.repair_button, 0, Qt.AlignmentFlag.AlignVCenter)
        top_layout.addLayout(head_row)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.health_pill = Pill(_tr("检查中…", "Checking..."), "neutral", top_card)
        self.status_label = Label("", "secondary", top_card, word_wrap=True)
        status_row.addWidget(self.health_pill)
        status_row.addWidget(self.status_label, 1)
        top_layout.addLayout(status_row)
        self.add_widget(top_card)

        # ---------- 3. 受检目录表 ----------
        roots_card = Card(self.view)
        roots_layout = QVBoxLayout(roots_card)
        roots_layout.setContentsMargins(18, 16, 18, 18)
        roots_layout.setSpacing(12)

        r_head = QHBoxLayout()
        r_head.setSpacing(8)
        r_head.addWidget(Label(_tr("受检目录", "Monitored folders"), "subtitle", roots_card))
        self.roots_count_chip = Label("0", "chip", roots_card, tabular=True)
        r_head.addWidget(self.roots_count_chip)
        r_head.addStretch(1)
        roots_layout.addLayout(r_head)

        self.roots_table = Table(0, 4, roots_card)
        self.roots_table.setHorizontalHeaderLabels([
            _tr("目录", "Folder"),
            _tr("路径", "Path"),
            _tr("状态", "Status"),
            _tr("操作", "Action"),
        ])
        self.roots_table.setAlternatingRowColors(True)
        self.roots_table.setWordWrap(False)
        self.roots_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.roots_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.roots_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.roots_table.verticalHeader().setVisible(False)
        self.roots_table.verticalHeader().setDefaultSectionSize(42)
        self.roots_table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.roots_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.roots_table.setColumnWidth(0, 128)
        self.roots_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col, width in ((2, 108), (3, 96)):
            self.roots_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.roots_table.setColumnWidth(col, width)
        self.roots_table.setMinimumHeight(176)
        self._roots_pill_delegate = _PillCellDelegate(self.roots_table)
        self._roots_action_delegate = _ActionCellDelegate(self.roots_table, column=3)
        self._roots_action_delegate.action_triggered.connect(self._on_root_action)
        self.roots_table.setItemDelegateForColumn(2, self._roots_pill_delegate)
        self.roots_table.setItemDelegateForColumn(3, self._roots_action_delegate)
        self.roots_table.cellDoubleClicked.connect(self._on_root_double_clicked)
        roots_layout.addWidget(self.roots_table)
        self.add_widget(roots_card)

        # ---------- 4. 不可读明细告警卡 ----------
        self._build_denied_card()

    def _build_denied_card(self):
        self.denied_card = Card(self.view)
        self.denied_card.setObjectName("deniedWarnCard")
        layout = QVBoxLayout(self.denied_card)
        layout.setContentsMargins(18, 14, 18, 16)
        layout.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(8)
        self._warn_icon = QLabel(self.denied_card)
        self._warn_icon.setFixedSize(18, 18)
        head.addWidget(self._warn_icon)
        head.addWidget(Label(self.t("Unreadable folders"), "subtitle", self.denied_card))
        head.addStretch(1)
        layout.addLayout(head)

        self.denied_label = Label("", "secondary", self.denied_card, word_wrap=True)
        layout.addWidget(self.denied_label)

        self.denied_table = Table(0, 3, self.denied_card)
        self.denied_table.setHorizontalHeaderLabels([
            self.t("Folder"), self.t("Location"), self.t("Reason"),
        ])
        self.denied_table.setAlternatingRowColors(True)
        self.denied_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.denied_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.denied_table.verticalHeader().setVisible(False)
        self.denied_table.verticalHeader().setDefaultSectionSize(36)
        self.denied_table.setMaximumHeight(200)
        self.denied_table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.denied_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 130), (2, 240)):
            self.denied_table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self.denied_table.setColumnWidth(column, width)
        layout.addWidget(self.denied_table)

        self.repair_status = Label("", "secondary", self.denied_card, word_wrap=True)
        layout.addWidget(self.repair_status)

        self._refresh_denied_style()
        theme.changed.connect(self._refresh_denied_style)
        self.denied_card.hide()
        self.add_widget(self.denied_card)

    def _refresh_denied_style(self):
        warning = QColor(theme.tokens()["warning"])
        self.denied_card.setStyleSheet(
            f"Card#deniedWarnCard, QFrame#deniedWarnCard {{"
            f" background: {rgba(warning, 0.12)};"
            f" border: 1px solid {rgba(warning, 0.35)};"
            f" border-radius: 14px;"
            f"}}"
        )
        self._warn_icon.setPixmap(icon("alert", "warning").pixmap(QSize(18, 18), self.devicePixelRatioF()))

    # ------------------------------------------------------------ data

    def _apply_elevation(self, elevated: bool):
        self._elevated = bool(elevated)
        self.elevation_banner.setVisible(not self._elevated)
        self._sync_repair_button()

    def _sync_repair_button(self):
        if not self._elevated:
            self.repair_button.setEnabled(False)
            self.repair_button.setToolTip(self.t("Repair needs administrator rights. Restart ok-ww as administrator."))
        elif self._repairing:
            self.repair_button.setEnabled(False)
            self.repair_button.setToolTip(_tr("正在修复权限…", "Repairing permissions..."))
        elif not self._denied:
            self.repair_button.setEnabled(False)
            self.repair_button.setToolTip(self.t("All folders are readable."))
        else:
            self.repair_button.setEnabled(True)
            self.repair_button.setToolTip(_tr(
                "还原不可读目录的继承权限（takeown + icacls /reset）。",
                "Restore inherited permissions on unreadable folders (takeown + icacls /reset).",
            ))

    def refresh(self):
        """异步扫描全部受检目录并更新权限状态。"""
        self._scan_gen += 1
        gen = self._scan_gen
        elevated = is_elevated()
        self._apply_elevation(elevated)
        roots = self._collect_roots()
        self.status_label.setText(_tr("正在扫描目录权限…", "Scanning folder permissions..."))

        def worker():
            try:
                root_entries, denied_entries = inspect_roots(roots)
                now_elevated = is_elevated()
                self._scan_done.emit(gen, {
                    "roots": root_entries,
                    "denied": denied_entries,
                    "elevated": now_elevated,
                })
            except RuntimeError:
                pass
            except Exception as error:
                try:
                    self._scan_done.emit(gen, {"error": str(error), "elevated": elevated})
                except RuntimeError:
                    pass

        threading.Thread(target=worker, name="toolbox_perms_scan", daemon=True).start()

    def _on_scan_done(self, gen: int, payload: object):
        if gen != self._scan_gen or not isinstance(payload, dict):
            return
        self._apply_elevation(bool(payload.get("elevated", is_elevated())))
        if "error" in payload:
            self.status_label.setText(str(payload["error"]))
            self.health_pill.setText(_tr("检查失败", "Scan failed"))
            self.health_pill.set_tone("danger")
            return
        self._has_scanned = True
        self._root_entries = list(payload.get("roots") or [])
        self._denied = list(payload.get("denied") or [])
        self._render_roots()
        self._render_denied()
        self.health_changed.emit(list(self._denied))

    def _render_roots(self):
        self.roots_table.setRowCount(len(self._root_entries))
        mono_font = _table_mono_font(self.roots_table.font())
        status_map = {
            "ok": (self.t("OK"), "success"),
            "denied": (self.t("Permission denied"), "danger"),
            "missing": (_tr("未创建", "Not created"), "neutral"),
        }
        for row, entry in enumerate(self._root_entries):
            label = str(entry.get("label") or "")
            path = entry.get("path")
            path_text = str(path) if path is not None else "-"
            status = str(entry.get("status") or "missing")
            status_text, status_tone = status_map.get(status, status_map["missing"])

            label_item = QTableWidgetItem(label)
            label_item.setToolTip(str(entry.get("reason") or label))
            self.roots_table.setItem(row, 0, label_item)

            path_item = QTableWidgetItem(path_text)
            path_item.setFont(mono_font)
            path_item.setToolTip(path_text)
            self.roots_table.setItem(row, 1, path_item)

            status_item = QTableWidgetItem(status_text)
            status_item.setData(PILL_TONE_ROLE, status_tone)
            status_item.setToolTip(str(entry.get("reason") or status_text))
            self.roots_table.setItem(row, 2, status_item)

            can_open = path is not None and status != "missing"
            action_item = QTableWidgetItem("")
            action_item.setData(ACTIONS_ROLE, [{
                "key": "open",
                "text": self.t("Open"),
                "variant": "secondary",
                "enabled": can_open,
            }])
            self.roots_table.setItem(row, 3, action_item)

        self.roots_count_chip.setText(str(len(self._root_entries)))

    def _render_denied(self):
        self.denied_table.setRowCount(len(self._denied))
        for row, entry in enumerate(self._denied):
            self.denied_table.setItem(row, 0, QTableWidgetItem(entry["path"].name))
            self.denied_table.setItem(row, 1, QTableWidgetItem(str(entry["root"])))
            self.denied_table.setItem(row, 2, QTableWidgetItem(str(entry["reason"])))

        if self._denied:
            count = len(self._denied)
            self.denied_label.setText(self.t(
                "{count} folder(s) cannot be read by normal tools. Repair restores inherited "
                "permissions (takeown + icacls /reset).").format(count=count))
            self.health_pill.setText(self.t("{count} folder(s) unreadable").format(count=count))
            self.health_pill.set_tone("warning")
            self.status_label.setText(_tr(
                f"发现 {count} 个不可读目录。" + ("" if self._elevated else " 修复需要管理员身份。"),
                f"Found {count} unreadable folder(s)." + ("" if self._elevated else " Administrator rights required to repair."),
            ))
            self.denied_card.show()
        else:
            self.denied_label.setText(self.t("All folders are readable."))
            self.health_pill.setText(self.t("Permissions healthy"))
            self.health_pill.set_tone("success")
            missing = sum(1 for entry in self._root_entries if entry.get("status") == "missing")
            if missing:
                self.status_label.setText(_tr(
                    f"已检查 {len(self._root_entries)} 个目录（{missing} 个未创建），无权限异常。",
                    f"Checked {len(self._root_entries)} folder(s) ({missing} not created), no permission issues.",
                ))
            else:
                self.status_label.setText(self.t("All custom team and plugin folders are readable."))
            self.denied_card.hide()
        self._sync_repair_button()

    # --------------------------------------------------------- actions

    def _on_root_action(self, row: int, key: str):
        if key == "open":
            self._open_root_row(row)

    def _on_root_double_clicked(self, row: int, _column: int):
        self._open_root_row(row)

    def _open_root_row(self, row: int):
        if row < 0 or row >= len(self._root_entries):
            return
        entry = self._root_entries[row]
        path = entry.get("path")
        if path is None or entry.get("status") == "missing":
            show_toast(
                self.window(),
                _tr("目录尚未创建，无法打开。", "Folder has not been created yet."),
                title=self.t("Permissions"),
                tone="neutral",
            )
            return
        opened = QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        if not opened:
            show_toast(
                self.window(),
                _tr(f"无法打开目录：{path}", f"Failed to open folder: {path}"),
                title=self.t("Permissions"),
                tone="danger",
            )

    def _repair_permissions(self):
        if not self._denied or self._repairing:
            return
        if not is_elevated():
            self._apply_elevation(False)
            self.repair_status.setText(self.t(
                "Repair needs administrator rights. Restart ok-ww as administrator."))
            show_toast(self.window(), self.t("Repair needs administrator rights."),
                       title=self.t("Permissions"), tone="danger")
            return
        targets = [entry["path"] for entry in self._denied]
        message = self.t("Restore inherited permissions for these {count} folder(s)?\n\n{list}").format(
            count=len(targets), list="\n".join(str(p) for p in targets[:8]))
        if not confirm(self.window(), self.t("Repair permissions"), message,
                       ok_text=self.t("Repair"), danger=True):
            return
        self._repairing = True
        self._sync_repair_button()

        def worker():
            done, failed = 0, []
            for path in targets:
                self._repair_progress.emit(self.t("Repairing {name} ...").format(name=path.name))
                ok, detail = repair(path)
                if ok:
                    done += 1
                else:
                    failed.append(f"{path.name}: {detail}")
            self._repair_done.emit(done, failed)

        threading.Thread(target=worker, name="toolbox_perms_repair", daemon=True).start()

    def _on_repair_progress(self, text: str):
        self.repair_status.setText(text)

    def _on_repair_done(self, done: int, failed: list):
        self._repairing = False
        self.repair_status.setText(self.t("Repaired {done}, failed {failed}.").format(
            done=done, failed=len(failed)))
        self.refresh()
        self.repaired.emit()
        show_toast(
            self.window(),
            failed[0] if failed else self.t("Repaired {count} folder(s).").format(count=done),
            title=self.t("Permissions"),
            tone="danger" if failed else "success",
        )
