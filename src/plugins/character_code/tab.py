"""角色代码页（本体内置版）：提供页面入口，并修复已失效的工坊数据源。

背景
----
上游 v3.7.16 把 `src.gui.CharacterCodeTab` 从 config.py 的 custom_tabs 里摘掉，
页面代码与依赖仍在。这里通过 `config.py` 的 `custom_tabs` 把它重新挂回界面
（早先用的是 `ok_import/` 外接插件，已收进本体，随 release 分发）。

工坊修复（2026-11 更新）
--------
上游把工坊写死在 `cfokwwchar.ok-script.com`，该域名早已 NXDOMAIN。
我们曾改指 `okwwcharcode.ok-script.com`，但该 Pages 站点与数据仓库
`ok-oldking/ok-ww-char-code` 在 2026-11 一并下线（404 / Not Found）。

社区于 2026-11-08 建立完整快照 `yamadafz/ok-ww-char-code`（50 队 / 72 配置），
索引与 zip 均走 raw.githubusercontent.com。这里改指新仓库；本机若连不上 raw，
由 `okww-toolbox` 的 GitHub contents API（base64）通道兜底。

数据契约：teams.json = {"teams": [{"team", "members", "codes": [...]}]}，
每个 code 带 downloadUrl（raw 直链）/ rawUrl。

多套预设（2026-11-17）
--------
同一支队伍可以留多套代码：导入 zip / 工坊拉取仍按原方式覆盖整队，插件在导入后
把这份代码存成一套预设（存在 `configs/team_presets/`，队伍目录被覆盖也不丢），
页面「队伍信息」左边多一个「预设」按钮，点开即可切换、另存、删除。切换走的是
上游 `_write_team_code()`（同时写 .py 与 .import.py，code_mode=import），
所以队伍状态、漂移判定、导出/上传的行为都不变。
"""

import src.gui.CharacterCodeTab as _upstream
from src.gui.CharacterCodeTab import CharacterCodeTab as _BuiltinTab

from collections import OrderedDict
from datetime import datetime
from pathlib import Path
import re
import threading

import shiboken6
from PySide6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QFontMetricsF, QKeySequence, QPainter, QPainterPath,
    QPen, QPixmap, QShortcut, QTextLayout,
)
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QSizePolicy, QSplitter, QStyle,
    QStyledItemDelegate, QStyleOptionViewItem, QTableWidgetItem, QTextEdit, QToolButton, QVBoxLayout, QWidget,
)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.components import SearchInput
from ok.ui.qt.kit.dialogs import Dialog, confirm
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.inputs import ComboBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import _CrossfadeBlender, _PageFadeDriver, _spec_for_duration, paint_rounded
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll
from ok.ui.qt.kit.spring import RectSpring, should_skip_motion
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import rgba, set_style_property, theme

from . import presets as team_presets

CODE_FADE_DURATION = 220
TEAM_INDICATOR_DURATION = 150
_DIFF_CACHE_MAX = 12
_TEAM_DRIFTED_ROLE = Qt.ItemDataRole.UserRole + 10
_TEAM_PRESET_COUNT_ROLE = Qt.ItemDataRole.UserRole + 11


def _compute_diff_hunks(diff_set: frozenset[int]) -> list[int]:
    if not diff_set:
        return []
    sorted_lines = sorted(diff_set)
    hunks = [sorted_lines[0]]
    for prev, cur in zip(sorted_lines, sorted_lines[1:]):
        if cur > prev + 1:
            hunks.append(cur)
    return hunks


def _compute_diff_lines_static(builtin_lines: list[str], current_text: str) -> frozenset[int]:
    current_lines = current_text.splitlines()
    changed = set()
    for tag, _i1, _i2, j1, j2 in _upstream.difflib.SequenceMatcher(
        None, builtin_lines, current_lines
    ).get_opcodes():
        if tag != "equal":
            changed.update(range(j1, max(j2, j1 + 1)))
    return frozenset(changed)


class _CodeStatePill(Pill):
    """Kit Pill extended with the theme's ``info`` semantic tone."""

    def __init__(self, text: str = "", tone: str = "neutral", parent=None):
        self._custom_tone = tone if tone == "info" else None
        super().__init__(text, "neutral" if tone == "info" else tone, parent)
        self.setObjectName("codeStatePill")
        if tone == "info":
            set_style_property(self, "tone", "info")

    def set_tone(self, tone: str) -> None:
        if tone == "info":
            self._custom_tone = "info"
            set_style_property(self, "tone", "info")
            self.update()
            return
        self._custom_tone = None
        super().set_tone(tone)

    def paintEvent(self, event) -> None:
        if self._custom_tone != "info":
            super().paintEvent(event)
            return
        info_color = theme.color("info")
        fill = QColor(info_color)
        outline = QColor(info_color)
        fill.setAlphaF(0.14 if theme.is_dark() else 0.12)
        outline.setAlphaF(0.38 if theme.is_dark() else 0.35)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(fill)
        painter.setPen(QPen(outline, 1))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6.0, 6.0)
        painter.end()
        QLabel.paintEvent(self, event)


class _TeamBadgeDelegate(QStyledItemDelegate):
    """绘制统一语义色状态圆点（import=info 蓝，builtin/none=中性灰）与漂移/预设微角标。"""

    _DOT_SIZE = 14
    _DOT_CORE = 8

    def paint(self, painter: QPainter, option, index) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text = opt.text or ""
        state = index.data(_upstream.TEAM_CODE_STATE_ROLE)
        drifted = bool(index.data(_TEAM_DRIFTED_ROLE))
        preset_count = int(index.data(_TEAM_PRESET_COUNT_ROLE) or 0)

        badges: list[tuple[str, str]] = []
        if drifted:
            badges.append(("漂移", "warning"))
        if preset_count > 0:
            badges.append((f"{preset_count}套", "neutral"))

        opt.text = ""
        opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasDecoration
        opt.state &= ~QStyle.StateFlag.State_HasFocus
        style = opt.widget.style() if opt.widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)

        rect = opt.rect
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        left_x = rect.x() + 10
        right_x = rect.right() - 8

        # 右侧微角标（从右向左排布）
        badge_font = QFont(opt.font)
        badge_font.setPixelSize(10)
        badge_font.setWeight(QFont.Weight.DemiBold)
        bfm = QFontMetrics(badge_font)
        dark = theme.is_dark()
        for label, tone in reversed(badges):
            bw = bfm.horizontalAdvance(label) + 10
            bh = 17
            bx = right_x - bw
            by = rect.y() + (rect.height() - bh) / 2.0
            brect = QRectF(bx, by, bw, bh)
            if tone == "warning":
                wc = theme.color("warning")
                bfill = QColor(wc)
                bfill.setAlphaF(0.18 if dark else 0.14)
                bline = QColor(wc)
                bline.setAlphaF(0.45 if dark else 0.38)
                bfg = wc
            else:
                bfill = theme.color("control")
                bline = theme.color("border")
                bfg = theme.color("text_secondary")
            painter.setBrush(bfill)
            painter.setPen(QPen(bline, 1.0))
            painter.drawRoundedRect(brect.adjusted(0.5, 0.5, -0.5, -0.5), 4.5, 4.5)
            painter.setFont(badge_font)
            painter.setPen(bfg)
            painter.drawText(brect, Qt.AlignmentFlag.AlignCenter, label)
            right_x = bx - 5

        # 左侧状态圆点（import=info 蓝，builtin/none=中性灰）
        if state is not None:
            dot_color = theme.color("info") if state == _upstream.TEAM_CODE_MODE_IMPORT else theme.color("text_tertiary")
            halo = QColor(dot_color)
            halo.setAlpha(60)
            cx = left_x + self._DOT_SIZE / 2.0
            cy = rect.y() + rect.height() / 2.0
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(QPointF(cx, cy), self._DOT_SIZE / 2.0, self._DOT_SIZE / 2.0)
            painter.setBrush(dot_color)
            painter.drawEllipse(QPointF(cx, cy), self._DOT_CORE / 2.0, self._DOT_CORE / 2.0)
            left_x += self._DOT_SIZE + 8

        # 队伍名（右侧预留给微角标，避免重叠）
        text_w = max(0, int(right_x - left_x))
        if text and text_w > 0:
            tfont = QFont(opt.font)
            if opt.state & QStyle.StateFlag.State_Selected:
                tfont.setWeight(QFont.Weight.DemiBold)
            painter.setFont(tfont)
            painter.setPen(theme.color("text"))
            elided = QFontMetrics(tfont).elidedText(text, Qt.TextElideMode.ElideRight, text_w)
            painter.drawText(
                QRect(int(left_x), rect.y(), text_w, rect.height()),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                elided,
            )
        painter.restore()


class _TeamListRowIndicator:
    """Velocity-continuous spring selection pill rendered behind QListWidget items."""

    def __init__(self, team_list):
        self._list = team_list
        self._current_row = -1
        self._last_painted: QRectF | None = None
        self._spring = RectSpring(
            _spec_for_duration(TEAM_INDICATOR_DURATION),
            on_update=self._on_step,
            on_rest=self._on_rest,
            owner=team_list,
        )
        team_list.currentRowChanged.connect(self._on_row_changed)
        team_list.verticalScrollBar().valueChanged.connect(self._sync_scroll)
        self._orig_paint = team_list.paintEvent
        team_list.paintEvent = self._paint_event
        self._viewport = team_list.viewport()
        theme.changed.connect(self._viewport.update)

    def _target_rect(self) -> QRectF | None:
        row = self._list.currentRow()
        if not 0 <= row < self._list.count():
            return None
        item = self._list.item(row)
        if item is None or item.isHidden():
            return None
        rect = self._list.visualItemRect(item)
        if rect.isEmpty():
            return None
        return QRectF(rect).adjusted(1.0, 1.0, -1.0, -1.0)

    def _invalidate(self, old_rect: QRectF | None, new_rect: QRectF | None) -> None:
        vp = self._list.viewport()
        dirty = QRectF()
        for r in (old_rect, new_rect, self._last_painted):
            if r is not None and not r.isEmpty():
                dirty = r if dirty.isEmpty() else dirty.united(r)
        self._last_painted = QRectF(new_rect) if new_rect is not None else None
        if dirty.isEmpty():
            vp.update()
        else:
            vp.update(dirty.adjusted(-6, -6, 6, 6).toAlignedRect())

    def _on_row_changed(self, row: int) -> None:
        prev = self._spring.rect() if self._spring.is_initialized() else None
        self._current_row = row
        target = self._target_rect()
        if target is None:
            self._spring.clear()
            self._invalidate(prev, None)
            return
        can_anim = (
            prev is not None
            and self._list.isVisible()
            and not should_skip_motion(self._list)
        )
        if can_anim:
            self._spring.set_target(target, animate=True)
        else:
            self._spring.snap(target)
        self._invalidate(prev, self._spring.rect())

    def _sync_scroll(self, *_args) -> None:
        self.sync(animate=False)

    def sync(self, *, animate: bool = False) -> None:
        prev = self._spring.rect() if self._spring.is_initialized() else None
        target = self._target_rect()
        if target is None:
            self._spring.clear()
            self._invalidate(prev, None)
            return
        if animate and prev is not None and self._list.isVisible() and not should_skip_motion(self._list):
            self._spring.set_target(target, animate=True)
        else:
            self._spring.snap(target)
        self._invalidate(prev, self._spring.rect())

    def _on_step(self, current: QRectF | None) -> None:
        self._invalidate(self._last_painted, current)

    def _on_rest(self) -> None:
        self._list.viewport().update()

    def current_rect(self) -> QRectF | None:
        target = self._target_rect()
        if target is None:
            self._spring.clear()
            return None
        if not self._spring.is_running():
            self._spring.snap(target)
            return target
        self._spring.set_target(target, animate=True)
        cur = self._spring.rect()
        if cur is None:
            return target
        vy = self._spring.velocity().y()
        sy = min(4.0, abs(vy) * 0.0028)
        if sy > 0.25:
            top = cur.top() - (sy * 0.35 if vy < 0 else 0.0)
            cur = QRectF(cur.left(), top, cur.width(), cur.height() + sy)
        return cur

    def _paint_event(self, event) -> None:
        rect = self.current_rect()
        if rect is not None and not rect.isEmpty():
            accent = theme.accent()
            dark = theme.is_dark()
            fill = QColor(accent)
            fill.setAlphaF(0.16 if dark else 0.13)
            border = QColor(accent)
            border.setAlphaF(0.42 if dark else 0.30)
            paint_rounded(self._list.viewport(), rect, 8.0, fill, border, specular=0.12 if dark else 0.45)
        self._orig_paint(event)


class _CodeCrossfadeOverlay(QWidget):
    """Mouse-transparent SIMD smoothstep crossfade overlay for the right code panel."""

    def __init__(self, host: QWidget):
        super().__init__(host)
        self._host = host
        self._blender = _CrossfadeBlender()
        self._out_pix: QPixmap | None = None
        self._in_pix: QPixmap | None = None
        self._progress = 1.0
        self._fade = _PageFadeDriver(
            CODE_FADE_DURATION,
            on_update=self._on_step,
            on_rest=self.clear,
            owner=self,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        host.installEventFilter(self)
        self.hide()

    def eventFilter(self, watched, event) -> bool:
        if watched is self._host and event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
            self.sync_geometry()
        return super().eventFilter(watched, event)

    def sync_geometry(self) -> None:
        rect = self._host.rect()
        if self.geometry() != rect:
            old_size = self.size()
            self.setGeometry(rect)
            if self.isVisible():
                if self._fade.is_running() and old_size != rect.size():
                    self.clear()
                else:
                    self.update()

    def is_animating(self) -> bool:
        return self._fade.is_running()

    def capture_host(self) -> QPixmap | None:
        if self._fade.is_running() and self._blender.ready():
            pix = self._blender.capture_pixmap(self._progress)
            if pix is not None:
                return pix
        if self.isVisible():
            self.hide()
        host = self._host
        w, h = host.width(), host.height()
        if w <= 0 or h <= 0:
            return None
        dpr = max(1.0, float(host.devicePixelRatioF() or 1.0))
        pix = QPixmap(max(1, round(w * dpr)), max(1, round(h * dpr)))
        pix.setDevicePixelRatio(dpr)
        pix.fill(theme.color("inset"))
        host.render(
            pix,
            host.rect().topLeft(),
            host.rect(),
            QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren,
        )
        return pix if not pix.isNull() else None

    def start(self, out_pix: QPixmap | None, in_pix: QPixmap | None) -> None:
        if out_pix is None or in_pix is None or out_pix.isNull() or in_pix.isNull():
            self.clear()
            return
        dpr = max(1.0, float(in_pix.devicePixelRatioF() or self.devicePixelRatioF() or 1.0))
        self._out_pix = out_pix
        self._in_pix = in_pix
        self._progress = 0.0
        self._blender.prepare(out_pix, in_pix, dpr=dpr)
        self.setGeometry(self._host.rect())
        self.show()
        self.raise_()
        self._fade.start(duration_ms=CODE_FADE_DURATION)
        self.update()

    def _on_step(self, value: float) -> None:
        self._progress = max(0.0, min(1.0, float(value)))
        self.update()

    def clear(self) -> None:
        self._fade.stop()
        self._blender.clear()
        self._out_pix = None
        self._in_pix = None
        self._progress = 1.0
        self.hide()

    def paintEvent(self, _event) -> None:
        if self._in_pix is None or self._in_pix.isNull():
            return
        painter = QPainter(self)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 10.5, 10.5)
        painter.setClipPath(path)
        blended = self._blender.render(self._progress)
        if blended is not None:
            painter.drawImage(0, 0, blended)
            return
        if self._out_pix is not None and not self._out_pix.isNull():
            painter.drawPixmap(0, 0, self._out_pix)
        painter.setOpacity(self._progress)
        painter.drawPixmap(0, 0, self._in_pix)

# 2026-11：原 Pages 站点与数据仓库均已下线。社区在 2026-11-08 建立了完整快照
# yamadafz/ok-ww-char-code（50 队 / 72 配置），索引与 zip 都走 raw.githubusercontent.com；
# 本机若连不上 raw，由 okww-toolbox 的 GitHub API 通道兜底。
WORKSHOP_REPO = "yamadafz/ok-ww-char-code"
WORKSHOP_BRANCH = "main"
WORKSHOP_ROOT = f"https://raw.githubusercontent.com/{WORKSHOP_REPO}/{WORKSHOP_BRANCH}"
WORKSHOP_ALL_TEAMS_URL = f"{WORKSHOP_ROOT}/teams.json"
WORKSHOP_TEAM_INDEX_URL = f"{WORKSHOP_ROOT}/teams/{{slug}}.json"
WORKSHOP_ARCHIVE_HOSTS = {
    "raw.githubusercontent.com", "api.github.com", "github.com",
    "okwwcharcode.ok-script.com",  # 保留旧主机，历史索引里的 URL 仍能通过白名单
}


def _patch_workshop_endpoints():
    """把上游的工坊常量指向仍可用的一方（幂等）。"""
    _upstream.WORKSHOP_TEAMS_ALL_URL = WORKSHOP_ALL_TEAMS_URL
    _upstream.WORKSHOP_TEAM_URL = WORKSHOP_TEAM_INDEX_URL
    _upstream.WORKSHOP_ARCHIVE_HOSTS = set(WORKSHOP_ARCHIVE_HOSTS)


_patch_workshop_endpoints()

# ---------------------------------------------------------------- 网络兜底
# 2026-11 实测：本机直连 raw.githubusercontent.com 会被重置
#   URLError [SSL: UNEXPECTED_EOF_WHILE_READING] / WinError 10054
# 而 api.github.com 通，且 contents API 支持 Accept: application/vnd.github.raw
# 直接回原文件字节（≤100 MB）。索引、队伍 json、zip 全走 urlopen，所以给
# urlopen 套一层：raw 失败 → 换成 API 链接重试，成功一次后记住 raw 不通。
import logging
from urllib.error import HTTPError
from urllib.parse import urlparse

RAW_HOST = "raw.githubusercontent.com"
API_CONTENTS = "https://api.github.com/repos/{repo}/contents/{path}?ref={branch}"
_api_state = {"raw_dead": False}
_original_urlopen = _upstream.urlopen


def _raw_to_api(request):
    """raw 直链 → contents API 直链（Accept: raw）。不是 raw 链接返回 None。"""
    try:
        parsed = urlparse(request.full_url)
    except Exception:
        return None
    if parsed.hostname != RAW_HOST:
        return None
    parts = parsed.path.lstrip("/").split("/", 3)
    if len(parts) < 4:
        return None
    owner, repo, branch, path = parts
    # 注意：urllib 失败过的 Request 里会留下 Host: raw.githubusercontent.com，
    # 原样带过去会让 API 返回 400 Bad Request（Host 与 API 域名不符）。
    headers = {name: value for name, value in request.header_items()
               if name.lower() not in ("host", "content-length")}
    headers["Accept"] = "application/vnd.github.raw"
    if not any(name.lower() == "user-agent" for name in headers):
        headers["User-Agent"] = "ok-ww"
    return _upstream.Request(
        API_CONTENTS.format(repo=f"{owner}/{repo}", path=path, branch=branch),
        headers=headers)


def _urlopen_with_api_fallback(request, *args, **kwargs):
    """raw 走不通就改走 GitHub contents API（失败时抛原始错误）。"""
    if _api_state["raw_dead"]:
        fallback = _raw_to_api(request)
        if fallback is not None:
            return _original_urlopen(fallback, *args, **kwargs)
    try:
        return _original_urlopen(request, *args, **kwargs)
    except HTTPError:
        raise  # 404 = 这个队没人传过，上游据此返回空列表
    except Exception:
        fallback = _raw_to_api(request)
        if fallback is None:
            raise
        _api_state["raw_dead"] = True
        logging.getLogger("ok").info(
            "character-code: raw.githubusercontent.com 不可用，改走 GitHub API 兜底")
        return _original_urlopen(fallback, *args, **kwargs)


if not getattr(_upstream, "_okww_api_fallback", False):
    _upstream.urlopen = _urlopen_with_api_fallback
    _upstream._okww_api_fallback = True

# 上游漏翻的角色名：po 里 5 种语言全都没有这些 msgid，
# 界面上只能原样回显英文名（看着像拼音）。中文名取自上游提交信息：
#   2026-08-20 "支持清霄"  /  2026-10-22 "支持锁瞑"  /  2026-11-14 "Add Lily automation"
# 对照方法（升级后自查）：把 po 的 msgid 与 `src/char/*.py` 的类名 + 
# `CHARACTER_DISPLAY_NAMES` 的英文名做差集，缺的补到这里。
#   Lili 是 char-lili 插件注册的旧类名，官方 v3.8 起用 Lily；两个都收，
#   免得插件还在时列表里两个名字一个中文一个英文。
EXTRA_ZH_NAMES = {
    "Suoming": "锁暝",
    "Qingxiao": "清霄",
    "Lily": "莉莉",
    "Lili": "莉莉",
    "Anna": "安娜",
}


def _chinese_ui() -> bool:
    """当前界面是否中文 —— 非中文时不动，保持原样。"""
    from ok import og

    app = getattr(og, "app", None)
    name = ""
    if app is not None:
        locale = getattr(app, "locale", None)
        if locale:
            name = locale.name() if hasattr(locale, "name") else str(locale)
        else:
            config = getattr(app, "config", None)
            if config:
                name = str(config.get("locale", "") or config.get("language", "") or "")
    return not name or str(name).lower().startswith("zh")


def _install_name_translations():
    """给 tr 套一层补充表。

    只包 tr，不去改 `CHARACTER_DISPLAY_NAMES`：那个映射也用于生成导出 zip 里
    team.json 的 `team` 字段，改成中文会破坏与旧包/工坊的互认。
    """
    if getattr(_upstream, "_okww_name_zh", False):
        return
    targets = [_upstream.CharacterCodeTab, getattr(_upstream, "TranslatedDialog", None)]
    for cls in targets:
        if cls is None:
            continue
        original = cls.tr
        if getattr(original, "_okww_name_zh", False):
            continue

        def tr(self, message, *args, _original=original, **kwargs):
            if not args and not kwargs and isinstance(message, str):
                replacement = EXTRA_ZH_NAMES.get(message)
                if replacement and _chinese_ui():
                    return replacement
            return _original(self, message, *args, **kwargs)

        tr._okww_name_zh = True
        cls.tr = tr
    _upstream._okww_name_zh = True


_install_name_translations()


_audit_state = {"done": False}


def _audit_missing_names():
    """把「中文界面下仍回显英文」的角色名写进 ok-ww 日志。

    每次大版本加新角色都会漏翻（Lily 就是 v3.8 这样漏的），而 po 是上游资源，
    升级时会被覆盖。这里只做提示、不改任何东西：看到日志里出现新名字，
    把中文名补进 EXTRA_ZH_NAMES 即可。任何异常都吞掉，不能影响插件加载。
    """
    if _audit_state["done"]:
        return
    try:
        from ok import og

        app = getattr(og, "app", None)
        if app is None or not _chinese_ui():
            return
        from src.char.CharFactory import char_dict
        from src.char.CustomCharLoader import get_english_char_name

        missing = set()
        for info in char_dict.values():
            cls = info.get("cls") if isinstance(info, dict) else None
            if cls is None:
                continue
            english = get_english_char_name(cls)
            if english in EXTRA_ZH_NAMES:
                continue
            translated = app.tr(english)
            if not translated or translated == english:
                missing.add(english)
        _audit_state["done"] = True
        if missing:
            import logging

            logging.getLogger("ok").info(
                "character-code: 这些角色名缺中文翻译 -> %s（补进 EXTRA_ZH_NAMES）",
                sorted(missing))
    except Exception:
        pass


_audit_missing_names()


# ---------------------------------------------------------------- 启动重载队伍代码
# 已应用（team.json 里 code_mode=import）的队伍代码在每次启动时重新载入一次：
# 清掉队伍类缓存 -> 按队伍目录里的 .py 重新编译。这样外部改过/上次没加载成功的
# 代码会在第一次战斗前就生效，不必再进页面手动切一遍「导入代码」。
RELOAD_TEAM_CODES_ON_START = True


def reload_applied_team_codes():
    """重载所有 import 模式的自定义队伍代码。

    返回 {"teams": [...], "fallback": [...], "blocked": [...]}：
      teams    —— (队伍, 已重载成员, 退回内置成员)
      fallback —— 有成员没能用上自定义代码（文件读不到 / 语法错 / 类没注册）
      drifted  —— 队伍目录里的 .py 与「已导入快照」不一致（当前生效的是 .py）
      blocked  —— 目录存在但连列举都被拒（提权程序改过 ACL），需要修权限
    任何单个队伍失败都不影响启动，只记日志。
    """
    import logging

    log = logging.getLogger("ok")
    from src.char import CustomCharLoader as loader

    teams, fallback, blocked, drifted = [], [], [], []
    try:
        listed = loader.list_custom_teams()
    except Exception as error:
        log.warning(f"character-code: 枚举自定义队伍失败 {error}")
        return {"teams": [], "fallback": [], "blocked": []}

    registry = loader._registered_char_classes()
    for team in listed:
        try:
            if loader.team_code_state(team) != loader.TEAM_CODE_MODE_IMPORT:
                continue
            # 旧版本可能留下半套导入副本，先补齐再重载（只补不覆盖）
            loader.normalize_team_code(team)
            names = loader.normalize_team(team)
            loader.clear_team_char_cache(names)
            reloaded, fell_back = [], []
            for name in names:
                builtin = registry.get(name)
                if builtin is None:
                    fell_back.append(name)
                    continue
                loaded = loader.load_team_char_class(builtin, names)
                if loaded is builtin:
                    fell_back.append(name)
                else:
                    reloaded.append(name)
            teams.append((names, reloaded, fell_back))
            if fell_back:
                fallback.append((names, fell_back))
            try:
                # 只报告不覆盖：漂移说明队伍目录里的 .py 与「已导入快照」不一致，
                # 当前生效的是 .py（用户手改过 / 上次切换没走完）。
                changed = loader.drifted_team_members(names)
                if changed:
                    drifted.append((names, changed))
            except Exception:
                pass
        except Exception as error:
            log.warning(f"character-code: 重载队伍 {team} 失败 {type(error).__name__}: {error}")
            fallback.append((team, [f"{type(error).__name__}: {error}"]))

    # 目录在、但 list_custom_teams() 都读不了（EPERM）：单独报出来，不然会以为
    # 「这个队伍没被重载」却找不到原因。
    try:
        root = loader.get_custom_team_root()
        known = {loader.get_team_key(team) for team in listed}
        if root.exists():
            for folder in root.iterdir():
                if not folder.is_dir() or folder.name in known:
                    continue
                try:
                    list(folder.iterdir())
                except OSError:
                    blocked.append(folder.name)
    except Exception:
        pass

    if teams:
        total = sum(len(reloaded) for _t, reloaded, _f in teams)
        log.info(f"character-code: 启动重载完成 —— {len(teams)} 支队伍 / {total} 个角色代码")
    for names, fell_back in fallback:
        log.warning(f"character-code: {names} 有成员没载入自定义代码（{', '.join(fell_back)}），"
                    f"已退回内置，详见上面的 CustomCharLoader 错误")
    for names, changed in drifted:
        log.warning(f"character-code: {names} 的 {', '.join(changed)} 与已导入快照不一致（漂移），"
                    f"现在生效的是队伍目录里的 .py；要回到快照就对该队切一次「导入代码」")
    for name in blocked:
        log.warning(f"character-code: 队伍目录无读取权限 -> {name}（可用工具箱的「修复权限」）")
    return {"teams": teams, "fallback": fallback, "blocked": blocked, "drifted": drifted}


if RELOAD_TEAM_CODES_ON_START:
    try:
        _reload_result = reload_applied_team_codes()
    except Exception as _reload_error:  # 绝不能让重载拖垮插件加载
        logging.getLogger("ok").warning(
            f"character-code: 启动重载队伍代码失败 {type(_reload_error).__name__}: {_reload_error}")


def _log(message, level="info"):
    getattr(logging.getLogger("ok"), level)(message)


def verify_team_code(team, tag=""):
    """逐成员报告这支队伍当前真正会加载的是自定义代码还是内置代码。

    导入/切换/重载后都打一条，用来判断「改完不生效」卡在哪一层：
    代码没写进去？写进去了但加载失败退回内置？还是加载对了但游戏里没换类。
    """
    try:
        from src.char import CustomCharLoader as loader

        names = loader.normalize_team(team)
        registry = loader._registered_char_classes()
        parts = []
        for name in names:
            builtin = registry.get(name)
            if builtin is None:
                parts.append(f"{name}=未注册")
                continue
            loaded = loader.load_team_char_class(builtin, names)
            parts.append(f"{name}={'自定义' if loaded is not builtin else '内置'}")
        text = f"character-code: {tag}生效校验 {' '.join(parts)}" if tag \
            else f"character-code: 生效校验 {' '.join(parts)}"
        _log(text)
        if "=内置" in text and "=自定义" not in text:
            _log("character-code: 这支队伍是 import 模式却全部退回内置 —— "
                 "多半是队伍目录读不到（WinError 5）或代码加载报错，见上一条 CustomCharLoader 日志",
                 "warning")
    except Exception as error:
        _log(f"character-code: 生效校验失败 {error}", "warning")


def _rounded_portrait(pixmap: QPixmap, size: int = 44, radius: float = 9.0, dpr: float = None) -> QPixmap:
    if pixmap is None or pixmap.isNull():
        return QPixmap()
    if dpr is None:
        dpr = pixmap.devicePixelRatioF() if hasattr(pixmap, "devicePixelRatioF") else 1.0
    dpr = max(1.0, float(dpr or 1.0))
    phys = max(1, round(size * dpr))
    scaled = pixmap.scaled(
        phys, phys,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    out = QPixmap(phys, phys)
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    path = QPainterPath()
    r = radius * dpr
    path.addRoundedRect(QRectF(0, 0, phys, phys), r, r)
    painter.setClipPath(path)
    sx = max(0, (scaled.width() - phys) // 2)
    sy = max(0, (scaled.height() - phys) // 2)
    painter.drawPixmap(0, 0, scaled, sx, sy, phys, phys)
    painter.end()
    out.setDevicePixelRatio(dpr)
    return out


def _patch_dialogs():
    """美化上游弹窗（不改 src/gui/CharacterCodeTab.py 源文件），与工作台保持同一套 Kit 规范。"""
    if getattr(_upstream, "_okww_dialogs_polished", False):
        return

    # 1. TranslatedDialog.add_field -> 左右对齐键值行
    def _add_field(self, label, value):
        row = QHBoxLayout()
        row.setContentsMargins(0, 2, 0, 2)
        row.setSpacing(12)
        label_widget = Label(label, "secondary", self.panel)
        label_widget.setMinimumWidth(84)
        value_widget = Label(str(value), "strong", self.panel, word_wrap=True)
        value_widget.setTextInteractionFlags(Qt.TextSelectableByMouse)
        row.addWidget(label_widget, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(value_widget, 1)
        self.body.addLayout(row)
        return value_widget

    _upstream.TranslatedDialog.add_field = _add_field

    # 2. ImportTeamDialog / ExportTeamDialog / TeamInfoDialog 样式与主题联动
    class _DialogBoxStyler(QObject):
        def __init__(self, dialog):
            super().__init__(dialog)
            self._dialog = dialog
            self.apply()
            theme.changed.connect(self.apply)
            dialog.destroyed.connect(self._disconnect)

        def _disconnect(self, *_args):
            try:
                theme.changed.disconnect(self.apply)
            except (TypeError, RuntimeError):
                pass

        def apply(self):
            dialog = self._dialog
            if not shiboken6.isValid(dialog):
                self._disconnect()
                return
            tokens = theme.tokens()
            for lbl in dialog.panel.findChildren(QLabel):
                if "#d13438" in (lbl.styleSheet() or "").lower():
                    lbl.setStyleSheet("")
                    lbl.setProperty("tone", "danger")
            for edit in dialog.panel.findChildren(QTextEdit):
                if edit.isReadOnly():
                    edit.setStyleSheet(
                        f"QTextEdit {{ background: {tokens['surface']}; border: 1px solid {tokens['border']}; "
                        f"border-radius: 10px; padding: 8px 10px; }}"
                    )
                else:
                    edit.setStyleSheet("QTextEdit { border-radius: 10px; padding: 8px 10px; }")

    def _polish_dialog_text_boxes(dialog):
        dialog.body.setSpacing(10)
        _DialogBoxStyler(dialog)

    for cls_name in ("ImportTeamDialog", "ExportTeamDialog", "TeamInfoDialog", "TeamSelectionDialog"):
        cls = getattr(_upstream, cls_name, None)
        if cls is None:
            continue
        orig_init = cls.__init__

        def _make_init(orig):
            def _wrapped_init(self, *args, **kwargs):
                orig(self, *args, **kwargs)
                _polish_dialog_text_boxes(self)
            return _wrapped_init

        cls.__init__ = _make_init(orig_init)

    # 3. WorkshopDialog 表格去网格线、隔行底色、搜索防抖、分栏预览工作台、筛选排序与自绘操作列/存在徽章
    _WORKSHOP_EXISTS_ROLE = Qt.ItemDataRole.UserRole + 21
    _WORKSHOP_SPLIT_BREAKPOINT = 880

    def _workshop_code_key(code) -> str:
        if not isinstance(code, dict):
            return str(id(code))
        for field in ("downloadUrl", "rawUrl", "filename"):
            val = code.get(field)
            if val:
                return str(val)
        return f"{code.get('team', '')}|{code.get('name', '')}|{code.get('author', '')}|{code.get('version', '')}"

    def _canon_member_name(name) -> str:
        raw = str(name or "").strip()
        if not raw:
            return ""
        try:
            eng = _upstream.get_english_char_name(raw)
            if eng:
                raw = str(eng).strip()
        except Exception:
            pass
        return raw.casefold()

    def _extract_team_key(team) -> frozenset[str]:
        if not team:
            return frozenset()
        if isinstance(team, str):
            items = [part for part in team.split(",") if part.strip()]
        else:
            try:
                items = list(team)
            except TypeError:
                return frozenset()
        return frozenset(k for k in (_canon_member_name(m) for m in items) if k)

    def _extract_code_members_key(code) -> frozenset[str]:
        if not isinstance(code, dict):
            return frozenset()
        raw_members = code.get("members")
        if isinstance(raw_members, (list, tuple)) and raw_members:
            return _extract_team_key(raw_members)
        return _extract_team_key(code.get("team", ""))

    def _load_local_team_keys() -> set[frozenset[str]]:
        keys: set[frozenset[str]] = set()
        try:
            for team in _upstream.list_custom_teams():
                k = _extract_team_key(team)
                if k:
                    keys.add(k)
        except Exception:
            pass
        return keys

    def _workshop_code_timestamp(code) -> float:
        if not isinstance(code, dict):
            return 0.0
        ts = code.get("timestamp")
        if ts not in (None, ""):
            try:
                return float(ts)
            except (TypeError, ValueError):
                pass
        modified_at = code.get("modifiedAt")
        if modified_at:
            try:
                return datetime.fromisoformat(str(modified_at).replace("Z", "+00:00")).timestamp()
            except (TypeError, ValueError):
                pass
        return 0.0

    class _WorkshopTeamDelegate(QStyledItemDelegate):
        """在队伍列右侧绘制轻量「已存在」微徽章，并自动省略队伍名避免重叠。"""

        def paint(self, painter: QPainter, option, index) -> None:
            opt = QStyleOptionViewItem(option)
            self.initStyleOption(opt, index)
            text = opt.text or ""
            exists = bool(index.data(_WORKSHOP_EXISTS_ROLE))

            opt.text = ""
            opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasDecoration
            opt.state &= ~QStyle.StateFlag.State_HasFocus
            widget = opt.widget
            style = widget.style() if widget is not None else QApplication.style()
            style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)

            rect = opt.rect
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

            left_x = rect.x() + 8
            right_x = rect.right() - 6
            if exists:
                badge_text = "已存在"
                bfont = QFont(opt.font)
                bfont.setPixelSize(10)
                bfont.setWeight(QFont.Weight.DemiBold)
                bfm = QFontMetrics(bfont)
                bw = bfm.horizontalAdvance(badge_text) + 10
                bh = 17
                bx = right_x - bw
                by = rect.y() + (rect.height() - bh) / 2.0
                if bx > left_x + 28:
                    brect = QRectF(bx, by, bw, bh)
                    info_c = theme.color("info")
                    dark = theme.is_dark()
                    bfill = QColor(info_c)
                    bfill.setAlphaF(0.16 if dark else 0.12)
                    bline = QColor(info_c)
                    bline.setAlphaF(0.42 if dark else 0.36)
                    painter.setBrush(bfill)
                    painter.setPen(QPen(bline, 1.0))
                    painter.drawRoundedRect(brect.adjusted(0.5, 0.5, -0.5, -0.5), 4.5, 4.5)
                    painter.setFont(bfont)
                    painter.setPen(info_c)
                    painter.drawText(brect, Qt.AlignmentFlag.AlignCenter, badge_text)
                    right_x = bx - 6

            text_w = max(0, int(right_x - left_x))
            if text and text_w > 0:
                tfont = QFont(opt.font)
                if opt.state & QStyle.StateFlag.State_Selected:
                    tfont.setWeight(QFont.Weight.DemiBold)
                painter.setFont(tfont)
                painter.setPen(theme.color("text"))
                elided = QFontMetrics(tfont).elidedText(text, Qt.TextElideMode.ElideRight, text_w)
                painter.drawText(
                    QRect(int(left_x), rect.y(), text_w, rect.height()),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    elided,
                )
            painter.restore()

    class _WorkshopActionDelegate(QStyledItemDelegate):
        def __init__(self, table, dialog):
            super().__init__(table)
            self._dialog = dialog
            self._hover_row = -1
            self._pressed_row = -1

        def button_rect(self, cell_rect: QRect, *, pressed: bool = False) -> QRectF:
            w = min(max(68.0, float(cell_rect.width()) - 18.0), 86.0)
            h = min(26.0, max(20.0, float(cell_rect.height()) - 14.0))
            x = cell_rect.x() + (cell_rect.width() - w) / 2.0
            y = cell_rect.y() + (cell_rect.height() - h) / 2.0 + (1.0 if pressed else 0.0)
            return QRectF(x, y, w, h)

        def sizeHint(self, option, index) -> QSize:
            return QSize(96, 42)

        def paint(self, painter: QPainter, option, index) -> None:
            opt = QStyleOptionViewItem(option)
            self.initStyleOption(opt, index)
            opt.text = ""
            opt.state &= ~QStyle.StateFlag.State_HasFocus
            widget = opt.widget
            style = widget.style() if widget is not None else None
            if style is not None:
                style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)

            row = index.row()
            state = self._dialog._row_action_state(row)
            downloading_any = self._dialog._is_downloading
            hovered = (row == self._hover_row) and not downloading_any
            pressed = (row == self._pressed_row) and not downloading_any
            pill = self.button_rect(option.rect, pressed=pressed)
            dark = theme.is_dark()
            accent = theme.accent()
            success = theme.color("success")

            if state == "downloading":
                text = "下载中…"
                fill = QColor(accent)
                fill.setAlphaF(0.22 if dark else 0.16)
                border = QColor(accent)
                border.setAlphaF(0.68)
                fg = theme.color("text")
            elif state == "imported":
                text = "已导入"
                fill = QColor(success)
                fill.setAlphaF(0.20 if hovered else 0.13)
                border = QColor(success)
                border.setAlphaF(0.55 if hovered else 0.40)
                fg = success
            else:
                text = "导入"
                fill = QColor(accent)
                fill.setAlphaF(0.24 if pressed else (0.22 if hovered else 0.14))
                border = QColor(accent)
                border.setAlphaF(0.68 if hovered else 0.56)
                fg = theme.color("text")

            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            if downloading_any and state != "downloading":
                painter.setOpacity(0.46)
            radius = pill.height() / 2.0
            painter.setBrush(fill)
            painter.setPen(QPen(border, 1.0))
            painter.drawRoundedRect(pill.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
            if pressed:
                shade = QColor(0, 0, 0, 42 if dark else 22)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(shade)
                painter.drawRoundedRect(pill.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
            font = QFont(option.font)
            font.setWeight(QFont.Weight.DemiBold)
            font.setPixelSize(12)
            painter.setFont(font)
            painter.setPen(fg)
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)
            painter.restore()

    class PolishedWorkshopDialog(_upstream.WorkshopDialog):
        def __init__(self, codes, team_name=None, parent=None, current_team=None, local_teams=None):
            self._is_downloading = False
            self._downloading_key = None
            self._imported_keys: set[str] = set()
            self._current_team_raw = current_team
            self._current_team_key = _extract_team_key(current_team)
            if local_teams is not None:
                self._local_team_keys = {k for k in (_extract_team_key(t) for t in local_teams) if k}
            else:
                self._local_team_keys = _load_local_team_keys()
            self._selected_code = None
            self._preview_visible: bool | None = None
            self._search_timer = None
            self._team_delegate = None
            self._action_delegate = None
            self.current_team_chip = None
            self.sort_combo = None
            self.preview_card = None
            self.preview_import_button = None
            self.preview_state_pill = None
            self._preview_seps: list[QFrame] = []
            super().__init__(codes, team_name, parent)
            self._width = 1160
            self.panel.setFixedWidth(self._width)
            self.panel.setMinimumHeight(600)
            self.search_edit.addAction(kit_icon("search", "text_tertiary"), QLineEdit.ActionPosition.LeadingPosition)
            try:
                self.search_edit.textChanged.disconnect(self._apply_filter)
            except (TypeError, RuntimeError):
                pass
            self._search_timer = QTimer(self)
            self._search_timer.setSingleShot(True)
            self._search_timer.setInterval(150)
            self._search_timer.timeout.connect(self._apply_filter)
            self.search_edit.textChanged.connect(self._schedule_filter)

            # 顶部筛选栏增强：「仅当前队伍」开关芯片 + 排序下拉
            self.char_filter_combo.setMinimumWidth(112)
            self.char_filter_combo.setSizeAdjustPolicy(
                self.char_filter_combo.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            self.char_filter_combo.setMinimumContentsLength(6)
            self.search_edit.setMinimumWidth(120)
            filter_layout = self.body.itemAt(0).layout() if self.body.count() > 0 else None
            if filter_layout is not None:
                filter_layout.setSpacing(8)
                self.current_team_chip = QToolButton(self.panel)
                self.current_team_chip.setObjectName("optionChip")
                self.current_team_chip.setText("仅当前队伍")
                self.current_team_chip.setCheckable(True)
                self.current_team_chip.setFixedHeight(36)
                self.current_team_chip.setCursor(Qt.CursorShape.PointingHandCursor)
                self.current_team_chip.setFocusPolicy(Qt.FocusPolicy.TabFocus)
                if self._current_team_key:
                    self.current_team_chip.setEnabled(True)
                    self.current_team_chip.setToolTip("仅显示与当前选中队伍成员一致的配置")
                else:
                    self.current_team_chip.setEnabled(False)
                    self.current_team_chip.setToolTip("请先在左侧选择一支队伍")
                self.current_team_chip.toggled.connect(self._apply_filter)

                self.sort_combo = ComboBox(parent=self.panel)
                self.sort_combo.setMinimumWidth(84)
                self.sort_combo.setToolTip("配置排序方式")
                self.sort_combo.addItem("最新", userData="latest")
                self.sort_combo.addItem("名称", userData="name")
                self.sort_combo.addItem("作者", userData="author")
                self.sort_combo.currentIndexChanged.connect(self._apply_filter)

                count_idx = filter_layout.indexOf(self.count_label)
                insert_at = count_idx if count_idx >= 0 else filter_layout.count()
                filter_layout.insertWidget(insert_at, self.current_team_chip)
                filter_layout.insertWidget(insert_at + 1, self.sort_combo)

            set_style_property(self.count_label, "role", "chip")
            self.table.setShowGrid(False)
            self.table.setAlternatingRowColors(True)
            self.table.setMouseTracking(True)
            self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.table.verticalHeader().setDefaultSectionSize(42)
            self.table.horizontalHeader().setMinimumSectionSize(52)
            self.table.setStyleSheet("")
            self._team_delegate = _WorkshopTeamDelegate(self.table)
            self.table.setItemDelegateForColumn(0, self._team_delegate)
            self._action_delegate = _WorkshopActionDelegate(self.table, self)
            self.table.setItemDelegateForColumn(5, self._action_delegate)
            self.table.viewport().installEventFilter(self)
            self.table.currentCellChanged.connect(self._on_current_cell_changed)
            self.table.itemSelectionChanged.connect(self._on_selection_changed)
            self.table.cellClicked.connect(self._on_cell_clicked)

            # 重排主体为左表格 + 右侧常驻详情预览栏（宽 >=880px 展开，窄宽隐藏保留双击兜底）
            self.body.removeWidget(self.table)
            self.body.removeWidget(self.empty_label)
            self._content_layout = QHBoxLayout()
            self._content_layout.setContentsMargins(0, 0, 0, 0)
            self._content_layout.setSpacing(12)

            left_col = QVBoxLayout()
            left_col.setContentsMargins(0, 0, 0, 0)
            left_col.setSpacing(0)
            left_col.addWidget(self.table, 1)
            left_col.addWidget(self.empty_label, 1)
            self._content_layout.addLayout(left_col, 1)

            self.preview_card = self._build_preview_panel()
            self._content_layout.addWidget(self.preview_card, 0)
            self.body.addLayout(self._content_layout, 1)

            # 关闭按钮降级为 secondary，确保整个弹窗最多只有 1 个 primary 主操作按钮
            self.ok_button.set_variant("secondary")

            self.download_status_label = Label("", "secondary", self.panel)
            self.download_status_label.hide()
            self._buttons.insertWidget(0, self.download_status_label)

            self._apply_workshop_theme()
            theme.changed.connect(self._apply_workshop_theme)
            self.destroyed.connect(self._disconnect_workshop_theme)

            self._sync_preview_layout(self._width)
            self._apply_filter()

        def _build_preview_panel(self) -> Card:
            card = Card(self.panel, look="inset")
            card.setObjectName("workshopPreviewCard")
            card.setFixedWidth(300)
            layout = QVBoxLayout(card)
            layout.setContentsMargins(14, 14, 14, 14)
            layout.setSpacing(10)

            self._preview_body = QWidget(card)
            pbl = QVBoxLayout(self._preview_body)
            pbl.setContentsMargins(0, 0, 0, 0)
            pbl.setSpacing(10)

            top_row = QHBoxLayout()
            top_row.setSpacing(8)
            top_row.addWidget(Label("详情预览", "section", self._preview_body))
            top_row.addStretch(1)
            self.preview_state_pill = _CodeStatePill("本地未存在", "neutral", self._preview_body)
            top_row.addWidget(self.preview_state_pill)
            pbl.addLayout(top_row)

            self.preview_name_label = Label("", "subtitle", self._preview_body, word_wrap=True)
            self.preview_name_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            pbl.addWidget(self.preview_name_label)

            self.preview_team_label = Label("", "secondary", self._preview_body, word_wrap=True)
            self.preview_team_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            pbl.addWidget(self.preview_team_label)

            sep1 = QFrame(self._preview_body)
            sep1.setObjectName("workshopPreviewSep")
            sep1.setFrameShape(QFrame.Shape.HLine)
            sep1.setFixedHeight(1)
            self._preview_seps.append(sep1)
            pbl.addWidget(sep1)

            def _meta_row(title: str, *, tabular: bool = False) -> Label:
                row = QHBoxLayout()
                row.setContentsMargins(0, 0, 0, 0)
                row.setSpacing(10)
                key_lbl = Label(title, "caption", self._preview_body)
                key_lbl.setMinimumWidth(52)
                val_lbl = Label("—", "strong", self._preview_body, word_wrap=True, tabular=tabular)
                val_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                row.addWidget(key_lbl, 0, Qt.AlignmentFlag.AlignTop)
                row.addWidget(val_lbl, 1)
                pbl.addLayout(row)
                return val_lbl

            self.preview_author_label = _meta_row("作者")
            self.preview_version_label = _meta_row("版本", tabular=True)
            self.preview_date_label = _meta_row("更新日期", tabular=True)

            sep2 = QFrame(self._preview_body)
            sep2.setObjectName("workshopPreviewSep")
            sep2.setFrameShape(QFrame.Shape.HLine)
            sep2.setFixedHeight(1)
            self._preview_seps.append(sep2)
            pbl.addWidget(sep2)

            pbl.addWidget(Label("配置说明", "section", self._preview_body))
            self.preview_desc_edit = QTextEdit(self._preview_body)
            self.preview_desc_edit.setObjectName("workshopPreviewDesc")
            self.preview_desc_edit.setReadOnly(True)
            self.preview_desc_edit.setFrameShape(QFrame.Shape.NoFrame)
            self.preview_desc_edit.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
            self.preview_desc_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.preview_desc_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            install_smooth_scroll(self.preview_desc_edit)
            pbl.addWidget(self.preview_desc_edit, 1)

            layout.addWidget(self._preview_body, 1)

            self.preview_empty_label = Label(
                "选择左侧配置以查看详情", "secondary", card, word_wrap=True
            )
            self.preview_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.preview_empty_label.hide()
            layout.addWidget(self.preview_empty_label, 1)

            self.preview_import_button = Button(
                "导入并覆盖本地", icon="download", variant="primary", parent=card
            )
            self.preview_import_button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            self.preview_import_button.setToolTip("下载并预览导入确认（点击行预览不会触发下载）")
            self.preview_import_button.clicked.connect(self._on_preview_import_clicked)
            self.preview_import_button.setEnabled(False)
            layout.addWidget(self.preview_import_button, 0)
            return card

        def _disconnect_workshop_theme(self, *_args) -> None:
            try:
                theme.changed.disconnect(self._apply_workshop_theme)
            except (TypeError, RuntimeError):
                pass

        def _apply_workshop_theme(self) -> None:
            if not shiboken6.isValid(self):
                self._disconnect_workshop_theme()
                return
            tokens = theme.tokens()
            if self.preview_card is not None and shiboken6.isValid(self.preview_card):
                self.preview_card.setStyleSheet(
                    f"""
QFrame#workshopPreviewCard {{
    background: {tokens.get('inset', tokens['surface_alt'])};
    border: 1px solid {tokens['border']};
    border-radius: 12px;
}}
QFrame#workshopPreviewSep {{
    background: {tokens['separator']};
    border: 0;
}}
QTextEdit#workshopPreviewDesc {{
    background: {tokens['surface']};
    border: 1px solid {tokens['border']};
    border-radius: 8px;
    padding: 8px 10px;
    color: {tokens['text']};
}}
"""
                )
            if hasattr(self, "table") and shiboken6.isValid(self.table):
                self.table.viewport().update()

        def _sync_table_column_widths(self, preview_visible: bool, panel_w: int) -> None:
            if preview_visible and panel_w < 1020:
                widths = (168, 84, 54, 84, 88)
            elif preview_visible:
                widths = (206, 108, 68, 96, 96)
            else:
                widths = (196, 112, 72, 102, 96)
            self.table.setColumnWidth(0, widths[0])
            self.table.setColumnWidth(2, widths[1])
            self.table.setColumnWidth(3, widths[2])
            self.table.setColumnWidth(4, widths[3])
            self.table.setColumnWidth(5, widths[4])

        def _sync_preview_layout(self, panel_w: int) -> None:
            if self.preview_card is None:
                return
            show_preview = int(panel_w) >= _WORKSHOP_SPLIT_BREAKPOINT
            if show_preview:
                preview_w = 300 if int(panel_w) >= 1020 else 280
                if self.preview_card.width() != preview_w or self.preview_card.maximumWidth() != preview_w:
                    self.preview_card.setFixedWidth(preview_w)
            if self._preview_visible != show_preview:
                self._preview_visible = show_preview
                self.preview_card.setVisible(show_preview)
            self._sync_table_column_widths(show_preview, int(panel_w))

        def _code_exists_locally(self, code) -> bool:
            if code is None:
                return False
            if _workshop_code_key(code) in self._imported_keys:
                return True
            key = _extract_code_members_key(code)
            return bool(key and key in self._local_team_keys)

        def _code_action_state(self, code) -> str:
            if code is None:
                return "idle"
            key = _workshop_code_key(code)
            if self._is_downloading and key == self._downloading_key:
                return "downloading"
            if key in self._imported_keys:
                return "imported"
            return "idle"

        def _sync_preview_action_state(self) -> None:
            if self.preview_card is None or self.preview_import_button is None:
                return
            code = self._selected_code
            if code is None:
                self.preview_state_pill.setText("未选择")
                self.preview_state_pill.set_tone("neutral")
                self.preview_import_button.setText("导入并覆盖本地")
                self.preview_import_button.set_variant("primary")
                self.preview_import_button.set_icon("download")
                self.preview_import_button.setEnabled(False)
                self.preview_import_button.setToolTip("请先选择一项配置")
                return
            state = self._code_action_state(code)
            exists_local = self._code_exists_locally(code)
            if state == "downloading":
                self.preview_state_pill.setText("下载中…")
                self.preview_state_pill.set_tone("info")
                self.preview_import_button.setText("下载中…")
                self.preview_import_button.set_variant("primary")
                self.preview_import_button.set_icon("download")
                self.preview_import_button.setEnabled(False)
                self.preview_import_button.setToolTip("正在下载当前配置，请稍候…")
            elif state == "imported":
                self.preview_state_pill.setText("已导入 · 本地已存在")
                self.preview_state_pill.set_tone("success")
                self.preview_import_button.setText("已导入")
                self.preview_import_button.set_variant("tonal")
                self.preview_import_button.set_icon("check")
                self.preview_import_button.setEnabled(not self._is_downloading)
                self.preview_import_button.setToolTip(
                    "正在下载其他配置，请稍候…" if self._is_downloading else "已导入（点击可重新导入并覆盖本地）"
                )
            else:
                if exists_local:
                    self.preview_state_pill.setText("本地已存在")
                    self.preview_state_pill.set_tone("info")
                else:
                    self.preview_state_pill.setText("本地未存在")
                    self.preview_state_pill.set_tone("neutral")
                self.preview_import_button.setText("导入并覆盖本地")
                self.preview_import_button.set_variant("primary")
                self.preview_import_button.set_icon("download")
                self.preview_import_button.setEnabled(not self._is_downloading)
                self.preview_import_button.setToolTip(
                    "正在下载其他配置，请稍候…" if self._is_downloading else "下载并预览导入确认（不会在选中行时自动下载）"
                )

        def _update_preview(self, code) -> None:
            self._selected_code = code
            if self.preview_card is None:
                return
            if code is None:
                self._preview_body.hide()
                self.preview_empty_label.show()
                self._sync_preview_action_state()
                return
            self.preview_empty_label.hide()
            self._preview_body.show()
            team_text = self._team_display_text(code) or "—"
            name_text = str(code.get("name") or "").strip() or team_text
            author_text = str(code.get("author") or "").strip() or "—"
            version_text = str(code.get("version") or "").strip() or "—"
            date_text = _upstream.format_workshop_local_time(code, date_only=False) or "—"
            desc_text = str(code.get("description") or "").strip() or "暂无说明"
            self.preview_name_label.setText(name_text)
            self.preview_team_label.setText(team_text)
            self.preview_author_label.setText(author_text)
            self.preview_version_label.setText(version_text)
            self.preview_date_label.setText(date_text)
            if self.preview_desc_edit.toPlainText() != desc_text:
                self.preview_desc_edit.setPlainText(desc_text)
                self.preview_desc_edit.verticalScrollBar().setValue(0)
            self._sync_preview_action_state()

        def _on_current_cell_changed(self, current_row: int, _col: int, _prev_row: int, _prev_col: int) -> None:
            if 0 <= current_row < len(self.filtered_codes):
                self._update_preview(self.filtered_codes[current_row])
            else:
                self._update_preview(None)

        def _on_selection_changed(self) -> None:
            row = self.table.currentRow()
            if 0 <= row < len(self.filtered_codes):
                code = self.filtered_codes[row]
                if self._selected_code is not code:
                    self._update_preview(code)
            elif not self.filtered_codes:
                self._update_preview(None)

        def _on_cell_clicked(self, row: int, _col: int) -> None:
            if 0 <= row < len(self.filtered_codes):
                self._update_preview(self.filtered_codes[row])

        def _on_preview_import_clicked(self) -> None:
            self._trigger_import_code(self._selected_code)

        def _schedule_filter(self, _text=None) -> None:
            if self._search_timer is not None:
                self._search_timer.start()

        def _sort_filtered_codes(self, codes: list) -> list:
            sort_mode = self.sort_combo.currentData() if self.sort_combo is not None else "latest"
            if sort_mode == "name":
                return sorted(
                    codes,
                    key=lambda c: (
                        (str(c.get("name") or "").strip() or self._team_display_text(c)).casefold(),
                        -_workshop_code_timestamp(c),
                    ),
                )
            if sort_mode == "author":
                return sorted(
                    codes,
                    key=lambda c: (
                        not bool(str(c.get("author") or "").strip()),
                        str(c.get("author") or "").strip().casefold(),
                        -_workshop_code_timestamp(c),
                        (str(c.get("name") or "").strip() or self._team_display_text(c)).casefold(),
                    ),
                )
            return sorted(
                codes,
                key=lambda c: (
                    -_workshop_code_timestamp(c),
                    (str(c.get("name") or "").strip() or self._team_display_text(c)).casefold(),
                ),
            )

        def _apply_filter(self):
            if self._search_timer is not None and self._search_timer.isActive():
                self._search_timer.stop()
            query = self.search_edit.text().strip().lower()
            selected_char = self.char_filter_combo.currentData()
            only_current = (
                self.current_team_chip is not None
                and self.current_team_chip.isEnabled()
                and self.current_team_chip.isChecked()
                and bool(self._current_team_key)
            )

            matched = []
            for code in self.all_codes:
                if only_current and _extract_code_members_key(code) != self._current_team_key:
                    continue
                if selected_char:
                    members = [str(m).casefold() for m in code.get("members", [])]
                    target_char = _canon_member_name(selected_char)
                    if selected_char.casefold() not in members and target_char not in {
                        _canon_member_name(m) for m in code.get("members", [])
                    }:
                        continue
                if query:
                    name = str(code.get("name", "")).lower()
                    author = str(code.get("author", "")).lower()
                    description = str(code.get("description", "")).lower()
                    raw_team = str(code.get("team", "")).lower()
                    display_team = self._team_display_text(code).lower()
                    member_names = " ".join(str(m).lower() for m in code.get("members", []))
                    search_target = f"{name} {author} {description} {raw_team} {display_team} {member_names}"
                    if query not in search_target:
                        continue
                matched.append(code)

            self.filtered_codes = self._sort_filtered_codes(matched)
            self._update_table()

        def _row_action_state(self, row: int) -> str:
            if not (0 <= row < len(self.filtered_codes)):
                return "idle"
            return self._code_action_state(self.filtered_codes[row])

        def set_downloading(self, code, active: bool) -> None:
            self._is_downloading = bool(active)
            self._downloading_key = _workshop_code_key(code) if (active and code is not None) else None
            if hasattr(self, "download_status_label"):
                if active and code is not None:
                    label = str(code.get("name") or self._team_display_text(code) or "").strip()
                    self.download_status_label.setText(f"下载中：{label}…" if label else "下载中…")
                    self.download_status_label.show()
                else:
                    self.download_status_label.clear()
                    self.download_status_label.hide()
            self._sync_action_tooltips()
            self._sync_preview_action_state()
            self.table.viewport().update()

        def mark_imported(self, code) -> None:
            if code is None:
                return
            self._imported_keys.add(_workshop_code_key(code))
            member_key = _extract_code_members_key(code)
            if member_key:
                self._local_team_keys.add(member_key)
                for row, row_code in enumerate(self.filtered_codes):
                    item = self.table.item(row, 0)
                    if item is not None and _extract_code_members_key(row_code) == member_key:
                        item.setData(_WORKSHOP_EXISTS_ROLE, True)
            self._sync_action_tooltips()
            self._sync_preview_action_state()
            self.table.viewport().update()

        def _sync_action_tooltips(self) -> None:
            for row in range(self.table.rowCount()):
                item = self.table.item(row, 5)
                if item is None:
                    continue
                state = self._row_action_state(row)
                if state == "downloading":
                    item.setToolTip("下载中…")
                elif state == "imported":
                    item.setToolTip("已导入（点击可重新导入）")
                elif self._is_downloading:
                    item.setToolTip("正在下载其他配置，请稍候…")
                else:
                    item.setToolTip("导入此配置")

        def _hit_action_row(self, pos) -> int:
            if self._action_delegate is None:
                return -1
            idx = self.table.indexAt(pos)
            if not idx.isValid() or idx.column() != 5:
                return -1
            rect = self.table.visualRect(idx)
            if self._action_delegate.button_rect(rect).contains(pos):
                return idx.row()
            return -1

        def _update_action_row(self, row: int) -> None:
            if row < 0 or row >= self.table.rowCount():
                return
            idx = self.table.model().index(row, 5)
            rect = self.table.visualRect(idx)
            if not rect.isEmpty():
                self.table.viewport().update(rect.adjusted(-2, -2, 2, 2))

        def _trigger_import_code(self, code) -> None:
            if code is None:
                return
            if self._is_downloading:
                show_toast(self, "正在下载配置，请稍候…", title=self.tr("Workshop"),
                           tone="warning", duration=1800)
                return
            self.import_requested.emit(code)

        def _trigger_row_import(self, row: int) -> None:
            if self._is_downloading:
                show_toast(self, "正在下载配置，请稍候…", title=self.tr("Workshop"),
                           tone="warning", duration=1800)
                return
            if 0 <= row < len(self.filtered_codes):
                self.import_requested.emit(self.filtered_codes[row])

        def eventFilter(self, watched, event) -> bool:
            if watched is self.table.viewport() and self._action_delegate is not None:
                etype = event.type()
                if etype == QEvent.Type.MouseMove:
                    pos = event.position().toPoint()
                    hit = self._hit_action_row(pos)
                    prev = self._action_delegate._hover_row
                    if hit != prev:
                        self._action_delegate._hover_row = hit
                        self._update_action_row(prev)
                        self._update_action_row(hit)
                        if hit >= 0:
                            self.table.viewport().setCursor(
                                Qt.CursorShape.ArrowCursor if self._is_downloading else Qt.CursorShape.PointingHandCursor
                            )
                        else:
                            self.table.viewport().unsetCursor()
                elif etype == QEvent.Type.Leave:
                    prev_h = self._action_delegate._hover_row
                    prev_p = self._action_delegate._pressed_row
                    self._action_delegate._hover_row = -1
                    self._action_delegate._pressed_row = -1
                    self._update_action_row(prev_h)
                    self._update_action_row(prev_p)
                    self.table.viewport().unsetCursor()
                elif etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                    hit = self._hit_action_row(event.position().toPoint())
                    if hit >= 0:
                        prev_p = self._action_delegate._pressed_row
                        self._action_delegate._pressed_row = hit
                        self._update_action_row(prev_p)
                        self._update_action_row(hit)
                        return True
                elif etype == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                    pressed = self._action_delegate._pressed_row
                    if pressed >= 0:
                        hit = self._hit_action_row(event.position().toPoint())
                        self._action_delegate._pressed_row = -1
                        self._update_action_row(pressed)
                        if hit == pressed:
                            self._trigger_row_import(hit)
                        return True
                elif etype == QEvent.Type.MouseButtonDblClick and event.button() == Qt.MouseButton.LeftButton:
                    if self._hit_action_row(event.position().toPoint()) >= 0:
                        return True
            return super().eventFilter(watched, event)

        def resizeEvent(self, event) -> None:
            super().resizeEvent(event)
            if self.parentWidget() is None:
                self._sync_preview_layout(self.width())

        def _fit(self) -> None:
            parent = self.parentWidget()
            if parent is None:
                self._sync_preview_layout(self.width())
                return
            self.setGeometry(parent.rect())
            margin_x = 16
            margin_y = 20
            max_width = min(self._width, max(680, self.width() - 2 * margin_x))
            self.panel.setFixedWidth(max_width)
            self._sync_preview_layout(max_width)
            # 按窗口高度自适应撑开面板高度，默认 1200×800 下留出充足表格可视行
            target_height = min(700, max(480, self.height() - 2 * margin_y))
            self.panel.setMinimumHeight(target_height)
            self.panel.setMaximumHeight(max(target_height, self.height() - 2 * margin_y))
            self.panel.adjustSize()
            self.panel.move(
                (self.width() - self.panel.width()) // 2,
                max(margin_y, (self.height() - self.panel.height()) // 2),
            )
            self._target_panel_y = self.panel.y()

        def _update_table(self):
            codes = self.filtered_codes
            prev_key = _workshop_code_key(self._selected_code) if self._selected_code is not None else None
            count_text = self.tr("{count} configurations").format(count=len(codes))
            self.count_label.setText(count_text)
            if not codes:
                self.table.blockSignals(True)
                self.table.setRowCount(0)
                self.table.blockSignals(False)
                self.table.hide()
                self.empty_label.show()
                self._update_preview(None)
                return
            self.empty_label.hide()
            self.table.show()
            target_row = 0
            self.table.blockSignals(True)
            self.table.setUpdatesEnabled(False)
            try:
                self.table.setRowCount(len(codes))
                for row, code in enumerate(codes):
                    key = _workshop_code_key(code)
                    if prev_key is not None and key == prev_key:
                        target_row = row
                    display_team = self._team_display_text(code)
                    raw_desc = str(code.get("description", "") or "")
                    lines = [line.strip() for line in raw_desc.splitlines() if line.strip()]
                    desc = lines[0] if lines else ""
                    values = (
                        display_team,
                        desc,
                        code.get("author", ""),
                        code.get("version", ""),
                        _upstream.format_workshop_local_time(code, date_only=True),
                    )
                    for column, value in enumerate(values):
                        item = self.table.item(row, column)
                        text = str(value)
                        if item is None:
                            item = QTableWidgetItem(text)
                            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                            self.table.setItem(row, column, item)
                        elif item.text() != text:
                            item.setText(text)
                        if column == 0:
                            exists_local = self._code_exists_locally(code)
                            item.setData(_WORKSHOP_EXISTS_ROLE, exists_local)
                            item.setToolTip(f"{display_team}（本地已存在）" if exists_local else display_team)
                        elif column == 1:
                            item.setToolTip(raw_desc)
                    act_item = self.table.item(row, 5)
                    if act_item is None:
                        act_item = QTableWidgetItem("")
                        act_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                        self.table.setItem(row, 5, act_item)
                    act_item.setData(Qt.ItemDataRole.UserRole, key)
                self._sync_action_tooltips()
                self.table.selectRow(target_row)
            finally:
                self.table.setUpdatesEnabled(True)
                self.table.blockSignals(False)
            self._update_preview(codes[target_row])

    _upstream.WorkshopDialog = PolishedWorkshopDialog
    _upstream._okww_dialogs_polished = True


_patch_dialogs()


class CharacterCodeTab(_BuiltinTab):
    """上游页面的薄包装。

    保留子类而非直接复用上游类，是为了给后续补丁留一个稳定的落点：
    上游改了什么，只需在这里覆盖，不必动 `src/gui/CharacterCodeTab.py`。
    在此层重排视觉结构为左右双 Kit 卡片工作台（队伍侧栏卡 + 代码编辑卡），
    保留所有上游核心业务逻辑与信号交互。
    """

    _diff_ready = Signal(int, tuple, object, object)

    def __init__(self):
        # 上游若已在某次更新里把域名改对，这里的赋值也是幂等的。
        _patch_workshop_endpoints()
        self._ui_ready = False
        self._diff_count = 0
        self._diff_line_set: frozenset[int] = frozenset()
        self._diff_hunks: list[int] = []
        self._diff_gen = 0
        self._defer_diff = False
        self._diff_timer = None
        self._diff_cache: OrderedDict[tuple, frozenset[int]] = OrderedDict()
        self._builtin_code_cache: dict[str, list[str]] = {}
        self._builtin_code_text_cache: dict[str, str] = {}
        self._last_import_ok = False
        self._in_code_transition = False
        self._team_indicator = None
        self._code_overlay = None
        self._last_filter_sig = None
        self._team_filter_mode = "all"
        self._find_matches: list[tuple[int, int]] = []
        self._find_index = -1
        self._right_compact: bool | None = None
        self._right_card: Card | None = None
        self._team_info_label = "队伍信息"
        self._ask_ai_label = "问 AI"
        self._copy_code_label = "复制代码"
        super().__init__()
        self._diff_ready.connect(self._on_diff_ready)
        self.setProperty("transition_style", "fade")
        self._diff_timer = QTimer(self)
        self._diff_timer.setSingleShot(True)
        self._diff_timer.setInterval(280)
        self._diff_timer.timeout.connect(self._run_deferred_diff)
        self._buttons_aligned = True
        # 插件导入时 og.app 可能还没建好，页面真正创建时再补一次（只跑一次）。
        _audit_missing_names()
        self._install_preset_button()
        self._restructure_ui()
        self._ui_ready = True
        self._rebuild_member_tabs()
        self._apply_studio_qss()
        theme.changed.connect(self._apply_studio_qss)
        self._refresh_team_item_badges()
        self._sync_right_responsive(force=True)
        self._sync_studio_chrome()
        if getattr(self, "current_char_cls", None) is not None:
            self._highlight_changed_lines()

    # ------------------------------------------------------------ UI 现代化重构

    def _restructure_ui(self):
        """把上游裸排的 Splitter / 4 行按钮 / ComboBox 切人重组为双 Kit Card 现代工作台。"""
        self.vBoxLayout.setContentsMargins(16, 12, 16, 16)
        self.vBoxLayout.setSpacing(12)
        splitter = self.findChild(QSplitter)
        if splitter is None or splitter.count() < 2:
            return
        old_left = splitter.widget(0)
        old_right = splitter.widget(1)
        splitter.setHandleWidth(12)
        splitter.setStyleSheet("QSplitter::handle { background: transparent; }")

        # ---------- 左栏：队伍管理卡 ----------
        left_card = Card()
        left_card.setObjectName("teamSidebarCard")
        left_card.setMinimumWidth(264)
        left_card.setMaximumWidth(350)
        ll = QVBoxLayout(left_card)
        ll.setContentsMargins(14, 14, 14, 14)
        ll.setSpacing(10)

        lhead = QHBoxLayout()
        lhead.setSpacing(8)
        lhead.addWidget(Label(self.tr("Teams"), "subtitle"))
        lhead.addStretch(1)
        self.team_count_chip = Label("0", "chip")
        lhead.addWidget(self.team_count_chip)
        ll.addLayout(lhead)

        self.team_search = QLineEdit()
        self.team_search.setPlaceholderText("筛选队伍或角色…")
        self.team_search.setClearButtonEnabled(True)
        self.team_search.addAction(kit_icon("search", "text_tertiary"), QLineEdit.ActionPosition.LeadingPosition)
        self.team_search.textChanged.connect(self._filter_team_list)
        ll.addWidget(self.team_search)

        self.team_filter_tabs = TabStrip("pill", left_card)
        self.team_filter_tabs.add_tab("all", "全部")
        self.team_filter_tabs.add_tab("import", "导入")
        self.team_filter_tabs.add_tab("drifted", "漂移")
        self.team_filter_tabs.set_current("all")
        self.team_filter_tabs.current_changed.connect(self._on_team_filter_changed)
        ll.addWidget(self.team_filter_tabs)

        self.team_list.setParent(left_card)
        self.team_list.setObjectName("teamSidebarList")
        self.team_list.setMinimumWidth(0)
        self.team_list.setMaximumWidth(16777215)
        self.team_list.setSpacing(2)
        self.team_list.setItemDelegate(_TeamBadgeDelegate(self.team_list))
        self._team_indicator = _TeamListRowIndicator(self.team_list)
        ll.addWidget(self.team_list, 1)

        self.team_empty_hint = QWidget(left_card)
        eh = QVBoxLayout(self.team_empty_hint)
        eh.setContentsMargins(12, 24, 12, 24)
        eh.setSpacing(8)
        eh.addStretch(1)
        self.team_empty_label = Label("没有匹配的队伍", "secondary", self.team_empty_hint, word_wrap=True)
        self.team_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        eh.addWidget(self.team_empty_label)
        self.team_empty_reset = Button("重置筛选", variant="subtle", size="small", parent=self.team_empty_hint)
        self.team_empty_reset.clicked.connect(self._reset_team_filters)
        eh.addWidget(self.team_empty_reset, 0, Qt.AlignmentFlag.AlignHCenter)
        eh.addStretch(1)
        self.team_empty_hint.hide()
        ll.addWidget(self.team_empty_hint, 1)

        # 全切状态按钮兼作蓝/灰圆点图例，独立占一行保证文字不截断
        self.switch_all_button.setParent(left_card)
        self.switch_all_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        ll.addWidget(self.switch_all_button)

        # 高频操作行：创建队伍 + 创意工坊（均降级为 tonal，全页仅保存按钮为 primary）
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.create_team_button.setParent(left_card)
        self.create_team_button.set_variant("tonal")
        self.create_team_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.workshop_button.setParent(left_card)
        self.workshop_button.set_variant("tonal")
        self.workshop_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        row1.addWidget(self.create_team_button, 1)
        row1.addWidget(self.workshop_button, 1)
        ll.addLayout(row1)

        # 次级操作行：导入 + 更多菜单（导出/当前导出/上传/删除）
        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.import_team_button.setParent(left_card)
        self.import_team_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        row2.addWidget(self.import_team_button, 1)

        self.more_actions_button = Button("更多", icon="more")
        self.more_actions_button.setToolTip("导出、上传或删除选中队伍")
        self.more_actions_menu = QMenu(self)
        self.more_actions_menu.setToolTipsVisible(True)
        self._act_export = self.more_actions_menu.addAction(
            kit_icon("export", "text"), self.tr("Export Selected"), self.export_team_button.click)
        self._act_export_cur = None
        if self.export_current_button is not None:
            self._act_export_cur = self.more_actions_menu.addAction(
                kit_icon("export", "text"), self.tr("Export Current"), self.export_current_button.click)
        self._act_upload = self.more_actions_menu.addAction(
            kit_icon("github", "text"), self.tr("Upload Team"), self.upload_team_button.click)
        self.more_actions_menu.addSeparator()
        self._act_delete = self.more_actions_menu.addAction(
            kit_icon("trash", "danger"), self.tr("Delete Team"), self.delete_team_button.click)
        self.more_actions_menu.aboutToShow.connect(self._sync_more_menu)
        self.more_actions_button.clicked.connect(
            lambda: self.more_actions_menu.exec(
                self.more_actions_button.mapToGlobal(self.more_actions_button.rect().bottomLeft())))
        row2.addWidget(self.more_actions_button)
        ll.addLayout(row2)

        # 保留隐藏原按钮确保父类任何状态同步不出错
        self._hidden_host = QWidget(left_card)
        self._hidden_host.hide()
        for btn in (self.delete_team_button, self.export_team_button,
                    self.upload_team_button, self.export_current_button):
            if btn is not None:
                btn.setParent(self._hidden_host)

        # ---------- 右栏：代码工作台卡 ----------
        right_card = Card()
        right_card.setObjectName("codeStudioCard")
        self._right_card = right_card
        right_card.installEventFilter(self)
        rl = QVBoxLayout(right_card)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(10)
        self.char_portrait_frame = QWidget(right_card)
        self.char_portrait_frame.setObjectName("charPortraitFrame")
        self.char_portrait_frame.setFixedSize(46, 46)
        pf = QVBoxLayout(self.char_portrait_frame)
        pf.setContentsMargins(1, 1, 1, 1)
        self.char_image_label.setParent(self.char_portrait_frame)
        self.char_image_label.setFixedSize(44, 44)
        pf.addWidget(self.char_image_label)
        top.addWidget(self.char_portrait_frame)

        # 三人切换分段条（代替两步 ComboBox；member_combo 隐藏但双向同步）
        self.member_tabs = TabStrip("pill", right_card)
        self.member_tabs.current_changed.connect(self._on_member_tab_clicked)
        top.addWidget(self.member_tabs)

        self.member_combo.setParent(self._hidden_host)

        self.code_state_pill = _CodeStatePill("", "neutral", right_card)
        top.addWidget(self.code_state_pill)

        top.addStretch(1)

        if getattr(self, "preset_button", None) is not None:
            self.preset_button.setParent(right_card)
            self.preset_button.set_variant("tonal")
            self.preset_button.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
            top.addWidget(self.preset_button)
        self.team_info_button.setParent(right_card)
        self.team_info_button.set_variant("subtle")
        self._team_info_label = self.team_info_button.text() or "队伍信息"
        self.team_info_button.show()
        top.addWidget(self.team_info_button)
        self.ask_ai_button.setParent(right_card)
        self.ask_ai_button.set_variant("secondary")
        self._ask_ai_label = self.ask_ai_button.text() or "问 AI"
        self.ask_ai_button.setToolTip(self._ask_ai_label)
        top.addWidget(self.ask_ai_button)
        rl.addLayout(top)

        # 嵌合代码编辑卡片（#codeEditorHeader + 可选查找条 + CodeEditor）
        self.editor_frame = Card(look="inset")
        self.editor_frame.setObjectName("editorFrame")
        efl = QVBoxLayout(self.editor_frame)
        efl.setContentsMargins(0, 0, 0, 0)
        efl.setSpacing(0)

        editor_header = QWidget(self.editor_frame)
        editor_header.setObjectName("codeEditorHeader")
        ehl = QHBoxLayout(editor_header)
        ehl.setContentsMargins(14, 6, 10, 6)
        ehl.setSpacing(6)
        self.editor_file_label = Label("未选择角色", "mono", editor_header)
        ehl.addWidget(self.editor_file_label)
        ehl.addStretch(1)
        self.editor_diff_label = Label("", "caption", editor_header, tabular=True)
        ehl.addWidget(self.editor_diff_label)
        self.diff_prev_button = Button("", icon="chevron-up", variant="subtle", size="small", parent=editor_header)
        self.diff_prev_button.setToolTip("上一处差异")
        self.diff_prev_button.setEnabled(False)
        self.diff_prev_button.clicked.connect(lambda: self._jump_diff(-1))
        self.diff_next_button = Button("", icon="chevron-down", variant="subtle", size="small", parent=editor_header)
        self.diff_next_button.setToolTip("下一处差异")
        self.diff_next_button.setEnabled(False)
        self.diff_next_button.clicked.connect(lambda: self._jump_diff(1))
        self.find_toggle_button = Button("", icon="search", variant="subtle", size="small", parent=editor_header)
        self.find_toggle_button.setToolTip("查找代码 (Ctrl+F)")
        self.find_toggle_button.clicked.connect(self._open_find_bar)
        self.copy_code_button = Button(self._copy_code_label, icon="file", variant="subtle", size="small", parent=editor_header)
        self.copy_code_button.setToolTip("复制当前代码")
        self.copy_code_button.clicked.connect(self._copy_editor_code)
        ehl.addWidget(self.diff_prev_button)
        ehl.addWidget(self.diff_next_button)
        ehl.addWidget(self.find_toggle_button)
        ehl.addWidget(self.copy_code_button)
        efl.addWidget(editor_header)

        self.editor_find_bar = QWidget(self.editor_frame)
        self.editor_find_bar.setObjectName("codeEditorFindBar")
        fbl = QHBoxLayout(self.editor_find_bar)
        fbl.setContentsMargins(12, 6, 10, 6)
        fbl.setSpacing(6)
        self.find_input = SearchInput("查找代码…", debounce_ms=80, parent=self.editor_find_bar)
        self.find_input.setFixedHeight(30)
        self.find_input.query_changed.connect(self._on_find_query_changed)
        self.find_input.line_edit.installEventFilter(self)
        self.find_count_label = Label("", "caption", self.editor_find_bar, tabular=True)
        self.find_count_label.setMinimumWidth(44)
        self.find_count_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.find_prev_button = Button("", icon="chevron-up", variant="subtle", size="small", parent=self.editor_find_bar)
        self.find_prev_button.setToolTip("上一个匹配 (Shift+Enter)")
        self.find_prev_button.setEnabled(False)
        self.find_prev_button.clicked.connect(lambda: self._step_find_match(-1))
        self.find_next_button = Button("", icon="chevron-down", variant="subtle", size="small", parent=self.editor_find_bar)
        self.find_next_button.setToolTip("下一个匹配 (Enter)")
        self.find_next_button.setEnabled(False)
        self.find_next_button.clicked.connect(lambda: self._step_find_match(1))
        self.find_close_button = Button("", icon="x", variant="subtle", size="small", parent=self.editor_find_bar)
        self.find_close_button.setToolTip("关闭查找 (Esc)")
        self.find_close_button.clicked.connect(self._close_find_bar)
        fbl.addWidget(self.find_input, 1)
        fbl.addWidget(self.find_count_label)
        fbl.addWidget(self.find_prev_button)
        fbl.addWidget(self.find_next_button)
        fbl.addWidget(self.find_close_button)
        self.editor_find_bar.hide()
        efl.addWidget(self.editor_find_bar)

        self.editor.setParent(self.editor_frame)
        self.editor.installEventFilter(self)
        mono = QFont()
        mono.setFamily("Cascadia Mono")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPointSize(10)
        self.editor.setFont(mono)
        efl.addWidget(self.editor, 1)
        self.editor.verticalScrollBar().valueChanged.connect(self._sync_visible_diff_selections)
        self.editor.viewport().installEventFilter(self)  # 视口变高: 新露出的行也要补差异高亮
        theme.changed.connect(self._on_diff_theme_changed)
        self.editor.updateRequest.connect(self._on_editor_update_request)
        self._code_overlay = _CodeCrossfadeOverlay(self.editor_frame)
        rl.addWidget(self.editor_frame, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        self.status_label.setParent(right_card)
        self.status_label.setObjectName("editorStatusLabel")
        self.reset_button.setParent(right_card)
        self.save_button.setParent(right_card)
        self.save_button.set_hint("Ctrl+S")
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._save_shortcut.activated.connect(self.save_button.click)
        self._find_shortcut = QShortcut(QKeySequence.StandardKey.Find, self)
        self._find_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._find_shortcut.activated.connect(self._open_find_bar)
        bottom.addWidget(self.status_label, 1)
        bottom.addWidget(self.reset_button)
        bottom.addWidget(self.save_button)
        rl.addLayout(bottom)

        # 替换 splitter 内原裸控件并释放旧壳
        splitter.insertWidget(0, left_card)
        splitter.insertWidget(1, right_card)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([288, 912])
        old_left.hide()
        old_left.setParent(None)
        old_left.deleteLater()
        old_right.hide()
        old_right.setParent(None)
        old_right.deleteLater()

    def _apply_studio_qss(self):
        if not self._ui_ready:
            return
        accent = theme.accent()
        tokens = theme.tokens()
        dark = theme.is_dark()
        left_card = self.findChild(Card, "teamSidebarCard")
        right_card = self.findChild(Card, "codeStudioCard")
        spec_line = "rgba(255, 255, 255, 24)" if dark else tokens["border"]
        sidebar_qss = f'''
QListWidget#teamSidebarList {{
    background: transparent;
    border: 0;
    outline: 0;
}}
QListWidget#teamSidebarList::item {{
    min-height: 32px;
    padding: 4px 10px;
    margin-bottom: 2px;
    border-radius: 8px;
    border: 1px solid transparent;
    color: {tokens['text']};
}}
QListWidget#teamSidebarList::item:hover {{ background: {tokens['control_hover']}; }}
QListWidget#teamSidebarList::item:selected {{
    background: transparent;
    border: 1px solid transparent;
    color: {tokens['text']};
    font-weight: 600;
}}
'''
        studio_qss = f'''
QWidget#charPortraitFrame {{
    background: {tokens.get('inset', tokens['surface_alt'])};
    border: 1px solid {tokens['border']};
    border-top: 1px solid {spec_line};
    border-radius: 11px;
}}
QFrame#editorFrame {{
    background: {tokens.get('inset', tokens['surface_alt'])};
    border: 1px solid {tokens['border']};
    border-radius: 11px;
}}
QFrame#editorFrame[focused="true"] {{
    border-color: {accent.name()};
}}
QWidget#codeEditorHeader {{
    background: {tokens['surface']};
    border-bottom: 1px solid {tokens['separator']};
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
}}
QWidget#codeEditorFindBar {{
    background: {tokens['surface_alt']};
    border-bottom: 1px solid {tokens['separator']};
}}
QLabel#editorStatusLabel {{
    color: {tokens['text_secondary']};
    font-size: 12.5px;
}}
'''
        if left_card is not None:
            left_card.setStyleSheet(sidebar_qss)
        if right_card is not None:
            right_card.setStyleSheet(studio_qss)
        self._update_switch_all_button()
        self._update_code_mode_button()

    @staticmethod
    def _set_switch_icon(button, target_mode):
        """统一语义色：导入=info 蓝，内置/未导入=中性灰（不再把内置标红）。"""
        color = theme.color("info") if target_mode == _upstream.TEAM_CODE_MODE_IMPORT else theme.color("text_secondary")
        button.setIcon(kit_icon("refresh", color))

    def _is_right_compact(self) -> bool:
        rc = getattr(self, "_right_card", None)
        return rc is not None and rc.width() > 0 and rc.width() < 760

    def _sync_right_responsive(self, *, force: bool = False):
        if not getattr(self, "_ui_ready", False):
            return
        compact = self._is_right_compact()
        if not force and compact == self._right_compact:
            return
        self._right_compact = compact
        if hasattr(self, "team_info_button"):
            self.team_info_button.setText("" if compact else self._team_info_label)
        if hasattr(self, "ask_ai_button"):
            self.ask_ai_button.setText("" if compact else self._ask_ai_label)
        if hasattr(self, "copy_code_button"):
            self.copy_code_button.setText("" if compact else self._copy_code_label)
        self._update_preset_button()

    def _update_team_info_button(self):
        """保留按钮占位并用禁用态替代隐藏，防止右栏工具条横向跳动。"""
        btn = getattr(self, "team_info_button", None)
        if btn is None:
            return
        has_team = self.current_team is not None
        state = getattr(self, "current_code_state", None)
        enabled = has_team and state != _upstream.TEAM_CODE_MODE_BUILTIN
        if enabled:
            try:
                enabled = bool(str(_upstream.read_team_manifest(self.current_team).get("description") or "").strip())
            except Exception:
                enabled = False
        btn.setVisible(True)
        btn.setEnabled(enabled)
        if enabled:
            btn.setToolTip(self._team_info_label)
        elif not has_team:
            btn.setToolTip("先选一支队伍")
        elif state == _upstream.TEAM_CODE_MODE_BUILTIN:
            btn.setToolTip("内置代码模式下无导入队伍说明")
        else:
            btn.setToolTip("当前队伍暂无作者说明")

    def _on_diff_theme_changed(self):
        if (self._diff_line_set or self._find_matches) and hasattr(self, "editor"):
            self._sync_visible_diff_selections()

    def eventFilter(self, watched, event):
        editor = getattr(self, "editor", None)
        if (editor is not None and event.type() == QEvent.Type.Resize
                and (self._diff_line_set or self._find_matches)
                and watched is editor.viewport()):
            QTimer.singleShot(0, self._sync_visible_diff_selections)
        if watched is getattr(self, "_right_card", None) and event.type() in (
            QEvent.Type.Resize, QEvent.Type.Show
        ):
            self._sync_right_responsive()
        if hasattr(self, "find_input") and watched is self.find_input.line_edit:
            if event.type() == QEvent.Type.KeyPress:
                key = event.key()
                if key == Qt.Key.Key_Escape:
                    self._close_find_bar()
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    step = -1 if (event.modifiers() & Qt.KeyboardModifier.ShiftModifier) else 1
                    self._step_find_match(step)
                    return True
        if watched is editor and hasattr(self, "editor_frame"):
            if event.type() == QEvent.Type.FocusIn:
                set_style_property(self.editor_frame, "focused", True)
            elif event.type() == QEvent.Type.FocusOut:
                set_style_property(self.editor_frame, "focused", False)
        return super().eventFilter(watched, event)

    def _on_team_filter_changed(self, key: str):
        self._team_filter_mode = key or "all"
        self._filter_team_list(self.team_search.text() if hasattr(self, "team_search") else "")

    def _reset_team_filters(self):
        if hasattr(self, "team_search"):
            self.team_search.clear()
        if hasattr(self, "team_filter_tabs"):
            self.team_filter_tabs.set_current("all")
        else:
            self._on_team_filter_changed("all")

    def _refresh_team_item_badges(self):
        for row in range(self.team_list.count()):
            item = self.team_list.item(row)
            if item is None:
                continue
            team = item.data(Qt.ItemDataRole.UserRole)
            if not team:
                continue
            self._apply_team_item_meta(item, team)
        self.team_list.viewport().update()

    def _apply_team_item_meta(self, item, team):
        state = item.data(_upstream.TEAM_CODE_STATE_ROLE)
        try:
            drifted = bool(_upstream.drifted_team_members(team))
        except Exception:
            drifted = False
        try:
            preset_count = len(team_presets.list_presets(team))
        except Exception:
            preset_count = 0
        item.setData(_TEAM_DRIFTED_ROLE, drifted)
        item.setData(_TEAM_PRESET_COUNT_ROLE, preset_count)
        if state == _upstream.TEAM_CODE_MODE_IMPORT:
            parts = ["导入代码生效中"]
        elif state == _upstream.TEAM_CODE_MODE_BUILTIN:
            parts = ["内置代码生效中"]
        else:
            parts = ["未导入（内置）"]
        if drifted:
            parts.append("代码已漂移")
        if preset_count:
            parts.append(f"{preset_count} 套预设")
        item.setToolTip(" · ".join(parts))

    def _filter_team_list(self, text):
        q = (text or "").strip().casefold()
        mode = getattr(self, "_team_filter_mode", "all")
        visible_count = 0
        hidden_flags = []
        total = self.team_list.count()
        for row in range(total):
            item = self.team_list.item(row)
            team = item.data(Qt.ItemDataRole.UserRole) or ()
            haystack = " ".join([item.text()] + [str(n) for n in team]).casefold()
            text_ok = not q or all(tok in haystack for tok in q.split())
            if mode == "import":
                mode_ok = item.data(_upstream.TEAM_CODE_STATE_ROLE) == _upstream.TEAM_CODE_MODE_IMPORT
            elif mode == "drifted":
                mode_ok = bool(item.data(_TEAM_DRIFTED_ROLE))
            else:
                mode_ok = True
            matched = text_ok and mode_ok
            is_hidden = not matched
            if item.isHidden() != is_hidden:
                item.setHidden(is_hidden)
            hidden_flags.append(is_hidden)
            if matched:
                visible_count += 1
        filtered = bool(q or mode != "all")
        if hasattr(self, "team_count_chip"):
            self.team_count_chip.setText(f"{visible_count}/{total}" if filtered else f"{total} 支")
        if hasattr(self, "team_empty_hint"):
            empty = visible_count == 0
            self.team_list.setVisible(not empty)
            self.team_empty_hint.setVisible(empty)
            if empty:
                if total == 0:
                    self.team_empty_label.setText("暂无自定义队伍")
                    self.team_empty_reset.hide()
                elif q:
                    self.team_empty_label.setText(f"没有符合「{text.strip()}」的队伍")
                    self.team_empty_reset.show()
                elif mode == "drifted":
                    self.team_empty_label.setText("当前没有代码漂移的队伍")
                    self.team_empty_reset.show()
                elif mode == "import":
                    self.team_empty_label.setText("当前没有已导入代码的队伍")
                    self.team_empty_reset.show()
                else:
                    self.team_empty_label.setText("没有匹配的队伍")
                    self.team_empty_reset.show()
        sig = (q, mode, tuple(hidden_flags))
        if sig != self._last_filter_sig:
            self._last_filter_sig = sig
            if self._team_indicator is not None:
                self._team_indicator.sync(animate=False)

    def _sync_more_menu(self):
        self._act_export.setEnabled(self.export_team_button.isEnabled())
        self._act_upload.setEnabled(self.upload_team_button.isEnabled())
        self._act_delete.setEnabled(self.delete_team_button.isEnabled())
        if self._act_export_cur is not None and self.export_current_button is not None:
            self._act_export_cur.setEnabled(self.export_current_button.isEnabled())

    def _rebuild_member_tabs(self):
        if not hasattr(self, "member_tabs"):
            return
        self.member_tabs.blockSignals(True)
        self.member_tabs.clear()
        for i in range(self.member_combo.count()):
            text = self.member_combo.itemText(i)
            key = str(self.member_combo.itemData(i) or i)
            self.member_tabs.add_tab(key, text)
        idx = self.member_combo.currentIndex()
        if 0 <= idx < self.member_combo.count():
            self.member_tabs.set_current(str(self.member_combo.itemData(idx) or idx))
        self.member_tabs.blockSignals(False)
        self.member_tabs.setVisible(self.member_combo.count() > 0)
        self.member_tabs.updateGeometry()
        self.member_tabs.adjustSize()

    def _sync_member_tab_selection(self):
        if not hasattr(self, "member_tabs"):
            return
        idx = self.member_combo.currentIndex()
        if 0 <= idx < self.member_combo.count():
            key = str(self.member_combo.itemData(idx) or idx)
            if key not in self.member_tabs.keys():
                self._rebuild_member_tabs()
                return
            if self.member_tabs.current_key() != key:
                self.member_tabs.blockSignals(True)
                self.member_tabs.set_current(key)
                self.member_tabs.blockSignals(False)

    def _on_member_tab_clicked(self, key):
        for i in range(self.member_combo.count()):
            if str(self.member_combo.itemData(i) or i) == key:
                self.member_combo.setCurrentIndex(i)
                # 如果被未保存弹框拦截回退，把分段条同步回实际索引
                self._sync_member_tab_selection()
                return

    def _sync_studio_chrome(self):
        if not self._ui_ready:
            return
        if hasattr(self, "team_count_chip"):
            self._filter_team_list(self.team_search.text() if hasattr(self, "team_search") else "")
        cls = getattr(self, "current_char_cls", None)
        has_team = self.current_team is not None and cls is not None
        dirty = self._has_unsaved_changes() if has_team else False
        state = getattr(self, "current_code_state", None)
        if hasattr(self, "editor_file_label"):
            if not has_team:
                self.editor_file_label.setText("未选择角色")
                self.editor_diff_label.setText("")
            else:
                self.editor_file_label.setText(f"{cls.__name__}.py")
                if self._diff_count > 0:
                    self.editor_diff_label.setText(f"与内置代码差异 {self._diff_count} 行")
                else:
                    self.editor_diff_label.setText("与内置代码一致")
        has_hunks = bool(self._diff_hunks) and has_team
        if hasattr(self, "diff_prev_button"):
            self.diff_prev_button.setEnabled(has_hunks)
            self.diff_next_button.setEnabled(has_hunks)
        if hasattr(self, "copy_code_button"):
            self.copy_code_button.setEnabled(has_team and bool(self.editor.toPlainText()))
        if hasattr(self, "code_state_pill"):
            if self.current_team is None:
                self.code_state_pill.setText("未选队伍")
                self.code_state_pill.set_tone("neutral")
            elif dirty:
                self.code_state_pill.setText("未保存更改")
                self.code_state_pill.set_tone("warning")
            elif state == _upstream.TEAM_CODE_MODE_IMPORT:
                self.code_state_pill.setText("导入代码生效中")
                self.code_state_pill.set_tone("info")
            elif state == _upstream.TEAM_CODE_MODE_BUILTIN:
                self.code_state_pill.setText("内置代码生效中")
                self.code_state_pill.set_tone("neutral")
            else:
                self.code_state_pill.setText("未导入（内置）")
                self.code_state_pill.set_tone("neutral")
        if hasattr(self, "save_button"):
            self.save_button.set_hint("Ctrl+S")
            self.save_button.setEnabled(dirty)
            if has_team and state == _upstream.TEAM_CODE_MODE_BUILTIN:
                self.save_button.setText("保存并切为导入")
            else:
                self.save_button.setText(self.tr("Save"))

    def _update_char_image(self):
        cls = getattr(self, "current_char_cls", None)
        if cls is None or not getattr(self, "show_char_feature_image", False):
            self.char_image_label.clear()
            return
        pixmap = None
        head_path = Path("assets") / "char_heads" / f"{cls.__name__}.png"
        if head_path.is_file():
            cache = getattr(self, "_full_head_cache", None)
            if cache is None:
                cache = {}
                self._full_head_cache = cache
            pixmap = cache.get(cls.__name__)
            if pixmap is None:
                loaded = QPixmap(str(head_path))
                if not loaded.isNull():
                    pixmap = loaded
                    cache[cls.__name__] = pixmap
        if pixmap is None or pixmap.isNull():
            super()._update_char_image()
            pixmap = self.char_image_label.pixmap()
        if pixmap is not None and not pixmap.isNull():
            self.char_image_label.setPixmap(
                _rounded_portrait(pixmap, 44, 8.0, dpr=self.devicePixelRatioF())
            )
        else:
            self.char_image_label.clear()

    def _run_deferred_diff(self):
        self._defer_diff = False
        if not self._ui_ready:
            return
        self._highlight_changed_lines()

    def _on_editor_update_request(self, _rect, dy):
        if dy and (self._diff_line_set or self._find_matches):
            self._sync_visible_diff_selections()

    def _sync_visible_diff_selections(self, *_args):
        diff_set = self._diff_line_set
        find_matches = self._find_matches
        if not diff_set and not find_matches:
            if self.editor.extraSelections():
                self.editor.setExtraSelections([])
            return
        selections = []
        vp_h = self.editor.viewport().height()
        offset = self.editor.contentOffset()
        if diff_set:
            highlight = QColor(245, 184, 61, 36 if theme.is_dark() else 55)
            block = self.editor.firstVisibleBlock()
            while block.isValid():
                geom = self.editor.blockBoundingGeometry(block).translated(offset)
                if geom.top() > vp_h + 24:
                    break
                if block.isVisible() and geom.bottom() >= -24 and block.blockNumber() in diff_set:
                    sel = QTextEdit.ExtraSelection()
                    sel.cursor = _upstream.QTextCursor(block)
                    sel.format.setBackground(highlight)
                    sel.format.setProperty(_upstream.QTextFormat.FullWidthSelection, True)
                    selections.append(sel)
                block = block.next()
        if find_matches:
            accent = theme.accent()
            match_bg = QColor(accent)
            match_bg.setAlpha(68 if theme.is_dark() else 46)
            active_bg = QColor(accent)
            active_bg.setAlpha(155 if theme.is_dark() else 120)
            active_fg = QColor("#FFFFFF") if theme.is_dark() else theme.color("text")
            doc = self.editor.document()
            first_block = self.editor.firstVisibleBlock()
            vis_start = first_block.position()
            vis_end = vis_start
            blk = first_block
            while blk.isValid():
                geom = self.editor.blockBoundingGeometry(blk).translated(offset)
                if geom.top() > vp_h + 24:
                    break
                vis_end = blk.position() + blk.length()
                blk = blk.next()
            for idx, (start, end) in enumerate(find_matches):
                if end < vis_start and idx != self._find_index:
                    continue
                if start > vis_end and idx != self._find_index:
                    break
                cursor = _upstream.QTextCursor(doc)
                cursor.setPosition(start)
                cursor.setPosition(end, _upstream.QTextCursor.MoveMode.KeepAnchor)
                sel = QTextEdit.ExtraSelection()
                sel.cursor = cursor
                if idx == self._find_index:
                    sel.format.setBackground(active_bg)
                    sel.format.setForeground(active_fg)
                else:
                    sel.format.setBackground(match_bg)
                selections.append(sel)
        self.editor.setExtraSelections(selections)

    def _apply_diff_lines(self, changed_lines):
        # Viewport-only ExtraSelections: ~40 visible blocks (<0.5ms) even on 3,000+ line diffs.
        self._diff_line_set = changed_lines if isinstance(changed_lines, frozenset) else frozenset(changed_lines)
        self._diff_count = len(self._diff_line_set)
        self._diff_hunks = _compute_diff_hunks(self._diff_line_set)
        self._sync_visible_diff_selections()
        self._sync_studio_chrome()

    def _jump_diff(self, direction: int):
        hunks = self._diff_hunks
        if not hunks:
            return
        cur_line = self.editor.textCursor().blockNumber()
        if direction > 0:
            target = next((ln for ln in hunks if ln > cur_line), hunks[0])
        else:
            target = next((ln for ln in reversed(hunks) if ln < cur_line), hunks[-1])
        block = self.editor.document().findBlockByNumber(target)
        if not block.isValid():
            return
        cursor = _upstream.QTextCursor(block)
        self.editor.setTextCursor(cursor)
        self.editor.centerCursor()
        self.editor.setFocus()

    def _copy_editor_code(self):
        text = self.editor.toPlainText()
        if not text:
            return
        QApplication.clipboard().setText(text)
        show_toast(self.window(), "已复制当前代码", title="角色代码", tone="success", duration=1600)

    def _open_find_bar(self):
        if not hasattr(self, "editor_find_bar"):
            return
        selected = self.editor.textCursor().selectedText()
        if selected and "\u2029" not in selected and "\n" not in selected:
            self.find_input.setText(selected)
        self.editor_find_bar.show()
        self.find_input.line_edit.setFocus()
        self.find_input.line_edit.selectAll()
        self._run_find(self.find_input.text(), jump=False)

    def _close_find_bar(self):
        if not hasattr(self, "editor_find_bar"):
            return
        self.editor_find_bar.hide()
        self._find_matches = []
        self._find_index = -1
        self.find_count_label.setText("")
        self.find_prev_button.setEnabled(False)
        self.find_next_button.setEnabled(False)
        self._sync_visible_diff_selections()
        self.editor.setFocus()

    def _on_find_query_changed(self, query: str):
        self._run_find(query, jump=True)

    def _run_find(self, query: str, *, jump: bool = False):
        if not hasattr(self, "editor_find_bar") or not self.editor_find_bar.isVisible():
            return
        needle = (query or "").casefold()
        if not needle:
            self._find_matches = []
            self._find_index = -1
            self.find_count_label.setText("")
            self.find_prev_button.setEnabled(False)
            self.find_next_button.setEnabled(False)
            self._sync_visible_diff_selections()
            return
        haystack = self.editor.toPlainText().casefold()
        matches: list[tuple[int, int]] = []
        start = 0
        nlen = len(needle)
        while len(matches) < 2000:
            pos = haystack.find(needle, start)
            if pos < 0:
                break
            matches.append((pos, pos + nlen))
            start = pos + max(1, nlen)
        self._find_matches = matches
        has = bool(matches)
        self.find_prev_button.setEnabled(has)
        self.find_next_button.setEnabled(has)
        if not has:
            self._find_index = -1
            self.find_count_label.setText("0 项")
            self._sync_visible_diff_selections()
            return
        cur_pos = self.editor.textCursor().selectionStart()
        idx = next((i for i, (s, _e) in enumerate(matches) if s >= cur_pos), 0)
        self._find_index = idx
        suffix = "+" if len(matches) >= 2000 else ""
        self.find_count_label.setText(f"{idx + 1}/{len(matches)}{suffix}")
        if jump:
            self._reveal_find_match(idx)
        self._sync_visible_diff_selections()

    def _step_find_match(self, step: int):
        matches = self._find_matches
        if not matches:
            return
        self._find_index = (self._find_index + step) % len(matches)
        suffix = "+" if len(matches) >= 2000 else ""
        self.find_count_label.setText(f"{self._find_index + 1}/{len(matches)}{suffix}")
        self._reveal_find_match(self._find_index)
        self._sync_visible_diff_selections()

    def _reveal_find_match(self, idx: int):
        start, end = self._find_matches[idx]
        cursor = _upstream.QTextCursor(self.editor.document())
        cursor.setPosition(start)
        cursor.setPosition(end, _upstream.QTextCursor.MoveMode.KeepAnchor)
        self.editor.setTextCursor(cursor)
        self.editor.centerCursor()

    def _compute_diff_lines(self, cls, current_text):
        key = (cls.__name__, hash(current_text), len(current_text))
        cached = self._diff_cache.get(key)
        if cached is not None:
            self._diff_cache.move_to_end(key)
            return cached
        builtin_lines = self._builtin_code_cache.get(cls.__name__)
        if builtin_lines is None:
            raw_text = _upstream.read_builtin_char_code(cls)
            self._builtin_code_text_cache[cls.__name__] = raw_text
            builtin_lines = raw_text.splitlines()
            self._builtin_code_cache[cls.__name__] = builtin_lines
        lines = _compute_diff_lines_static(builtin_lines, current_text)
        self._store_diff_cache(key, lines)
        return lines

    def _store_diff_cache(self, key: tuple, lines: frozenset[int]):
        self._diff_cache[key] = lines
        self._diff_cache.move_to_end(key)
        while len(self._diff_cache) > _DIFF_CACHE_MAX:
            self._diff_cache.popitem(last=False)

    def _on_diff_ready(self, gen: int, cache_key: tuple, lines: object, builtin_raw: object):
        cls_name = cache_key[0]
        if isinstance(builtin_raw, str):
            self._builtin_code_text_cache[cls_name] = builtin_raw
            self._builtin_code_cache[cls_name] = builtin_raw.splitlines()
        if isinstance(lines, frozenset):
            self._store_diff_cache(cache_key, lines)
        if gen != self._diff_gen:
            return
        self._apply_diff_lines(lines if isinstance(lines, frozenset) else frozenset())

    def _highlight_changed_lines(self):
        if not self._ui_ready:
            return
        cls = getattr(self, "current_char_cls", None)
        if cls is None:
            self._diff_gen += 1
            if self._diff_timer is not None:
                self._diff_timer.stop()
            self._diff_line_set = frozenset()
            self._diff_hunks = []
            self._diff_count = 0
            self._sync_visible_diff_selections()
            self._sync_studio_chrome()
            return
        current_text = self.editor.toPlainText()
        cache_key = (cls.__name__, hash(current_text), len(current_text))
        if cache_key in self._diff_cache:
            self._diff_gen += 1
            cached = self._diff_cache[cache_key]
            self._diff_cache.move_to_end(cache_key)
            if self._diff_timer is not None:
                self._diff_timer.stop()
            self._apply_diff_lines(cached)
            return
        if getattr(self, "_defer_diff", False) and self._diff_timer is not None:
            self._diff_timer.start()
            return
        if self._diff_timer is not None:
            self._diff_timer.stop()
        self._diff_gen += 1
        gen = self._diff_gen
        builtin_lines = self._builtin_code_cache.get(cls.__name__)

        def worker():
            raw_text = None
            base_lines = builtin_lines
            if base_lines is None:
                try:
                    raw_text = _upstream.read_builtin_char_code(cls)
                    base_lines = raw_text.splitlines()
                except Exception:
                    raw_text = ""
                    base_lines = []
            lines = _compute_diff_lines_static(base_lines, current_text)
            try:
                self._diff_ready.emit(gen, cache_key, lines, raw_text)
            except RuntimeError:
                pass

        threading.Thread(target=worker, name="char_code_diff", daemon=True).start()

    def _load_editor_code(self):
        super()._load_editor_code()
        if getattr(self, "editor_find_bar", None) is not None and self.editor_find_bar.isVisible():
            self._run_find(self.find_input.text(), jump=False)
        self._sync_studio_chrome()

    def _editor_text_changed(self):
        prev_defer = self._defer_diff
        self._defer_diff = True
        try:
            super()._editor_text_changed()
        finally:
            self._defer_diff = prev_defer
        self._sync_studio_chrome()

    def _update_code_mode_button(self):
        super()._update_code_mode_button()
        self._sync_studio_chrome()

    def _update_reset_enabled(self):
        if self.current_team is None or self.current_char_cls is None:
            return
        enabled = True
        if self.current_code_state == _upstream.TEAM_CODE_STATE_NONE:
            cls = self.current_char_cls
            name = cls.__name__
            cached_text = self._builtin_code_text_cache.get(name)
            if cached_text is None:
                cached_lines = self._builtin_code_cache.get(name)
                if cached_lines is not None:
                    self.reset_button.setEnabled(self.editor.toPlainText().splitlines() != cached_lines)
                    return
                cached_text = _upstream.read_builtin_char_code(cls)
                self._builtin_code_text_cache[name] = cached_text
                self._builtin_code_cache[name] = cached_text.splitlines()
            enabled = self.editor.toPlainText() != cached_text
        self.reset_button.setEnabled(enabled)

    def _run_code_crossfade(self, action):
        overlay = getattr(self, "_code_overlay", None)
        can_fade = (
            self._ui_ready
            and not self._in_code_transition
            and overlay is not None
            and self.isVisible()
            and not should_skip_motion(self)
            and self.editor_frame.width() > 0
            and self.editor_frame.height() > 0
        )
        if not can_fade:
            action()
            return
        prev_state = (getattr(self, "current_team", None), getattr(self, "current_char_cls", None))
        out_pix = overlay.capture_host()
        self._in_code_transition = True
        prev_defer = self._defer_diff
        self._defer_diff = True
        try:
            action()
        finally:
            self._defer_diff = prev_defer
            self._in_code_transition = False
        next_state = (getattr(self, "current_team", None), getattr(self, "current_char_cls", None))
        if prev_state == next_state or out_pix is None:
            if not overlay.isVisible() and overlay.is_animating():
                overlay.clear()
            return
        if self.editor_frame.layout() is not None:
            self.editor_frame.layout().activate()
        in_pix = overlay.capture_host()
        overlay.start(out_pix, in_pix)

    def _member_selected(self, index):
        def _do():
            super(CharacterCodeTab, self)._member_selected(index)
            self._sync_member_tab_selection()
            self._sync_studio_chrome()
        self._run_code_crossfade(_do)

    # ------------------------------------------------------------ 代码预设

    def _install_preset_button(self):
        """在「队伍信息」左边插入预设按钮（上游没有这个入口，只能加控件）。"""
        try:
            right = self.editor.parentWidget()
            layout = right.layout() if right is not None else None
            top = layout.itemAt(0).layout() if layout is not None and layout.count() else None
            if top is None:
                return
            self.preset_button = Button("预设", icon="layers")
            self.preset_button.setToolTip("切换这支队伍的不同代码版本（不影响导入）")
            self.preset_button.clicked.connect(self._open_preset_menu)
            index = top.indexOf(self.team_info_button)
            top.insertWidget(index if index >= 0 else max(top.count() - 1, 0), self.preset_button)
            self._update_preset_button()
        except Exception as error:
            logging.getLogger("ok").warning(f"character-code: 预设按钮插入失败 {error}")

    def _update_preset_button(self):
        button = getattr(self, "preset_button", None)
        if button is None:
            return
        team = getattr(self, "current_team", None)
        if team is None:
            button.setText("预设")
            button.setEnabled(False)
            button.setToolTip("先选一支队伍")
            return
        try:
            items = team_presets.list_presets(team)
            active = team_presets.active_preset(team)
        except Exception:
            items, active = [], None
        button.setEnabled(True)
        current = next((str(item.get("label") or "").strip() for item in items if item.get("id") == active), None)
        if current:
            short_label = re.sub(r"\s*\(\d{2}-\d{2}\s+\d{2}:\d{2}\)\s*$", "", current).strip() or current
            max_px = 76 if self._is_right_compact() else 124
            elided = QFontMetrics(button.font()).elidedText(short_label, Qt.TextElideMode.ElideRight, max_px)
            button.setText(elided)
            button.setToolTip(f"当前预设：{current}")
        elif items:
            button.setText(f"预设 ({len(items)})")
            button.setToolTip("点这里保存/切换这支队伍的多套代码（不影响导入）")
        else:
            button.setText("预设")
            button.setToolTip("点这里保存/切换这支队伍的多套代码（不影响导入）")
        if hasattr(self, "team_list"):
            for row in range(self.team_list.count()):
                item = self.team_list.item(row)
                if item is not None and item.data(Qt.ItemDataRole.UserRole) == list(team):
                    self._apply_team_item_meta(item, team)
                    self.team_list.viewport().update()
                    break

    def _open_preset_menu(self):
        team = getattr(self, "current_team", None)
        if team is None:
            return
        try:
            team_presets.ensure_preset(team)
            items = team_presets.list_presets(team)
            active = team_presets.active_preset(team)
        except Exception as error:
            show_toast(self.window(), f"读取预设失败：{error}", title="代码预设", tone="danger")
            return
        menu = QMenu(self)
        for item in items:
            action = menu.addAction(str(item.get("label") or item.get("id")))
            action.setCheckable(True)
            action.setChecked(item.get("id") == active)
            action.triggered.connect(
                lambda _checked=False, preset_id=item.get("id"): self._apply_preset(preset_id))
        menu.addSeparator()
        save_action = menu.addAction("把当前代码存为新预设…")
        save_action.triggered.connect(self._save_current_as_preset)
        reload_action = menu.addAction("重新载入这支队伍（应用到运行中的任务）")
        reload_action.triggered.connect(self._reload_current_team)
        if items:
            delete_menu = menu.addMenu("删除预设")
            for item in items:
                action = delete_menu.addAction(str(item.get("label") or item.get("id")))
                action.triggered.connect(
                    lambda _checked=False, preset_id=item.get("id"): self._delete_preset(preset_id))
        menu.exec(self.preset_button.mapToGlobal(self.preset_button.rect().bottomLeft()))

    def _apply_preset(self, preset_id):
        team = getattr(self, "current_team", None)
        if team is None or not preset_id:
            return
        if not self._guard_unsaved_changes():
            return
        try:
            meta = team_presets.switch_preset(team, preset_id)
            self._refresh_team_list(team)
            self._load_editor_code()
            self._update_team_info_button()
            reloaded = self._safe_reload_live(team)
            verify_team_code(team, f"切换到「{meta.get('label')}」后")
            suffix = f"，运行中任务已替换 {reloaded} 个角色" if reloaded else ""
            show_toast(self.window(), f"已切换：{meta.get('label')}{suffix}", title="代码预设")
        except Exception as error:
            show_toast(self.window(), f"切换失败：{error}", title="代码预设", tone="danger")

    def _ask_preset_name(self, team):
        """用 ok-ww 自己的 Dialog 问名字（QInputDialog 不走应用主题，会黑成一团）。"""
        default = ""
        try:
            manifest = _upstream.read_team_manifest(team)
            parts = [str(manifest.get("name") or "").strip(),
                     str(manifest.get("version") or "").strip()]
            default = " ".join(part for part in parts if part)
        except Exception:
            default = ""
        if not default:
            default = "当前代码"
        dialog = Dialog(self.window(), "保存为预设",
                        "给这套代码起个名字，之后在「预设」菜单里用它区分不同版本：",
                        ok_text="保存", cancel_text="取消")
        edit = QLineEdit(dialog.panel)
        edit.setText(default)
        edit.selectAll()
        edit.returnPressed.connect(dialog.accept)
        dialog.body.addWidget(edit)
        if not dialog.exec():
            return None
        return (edit.text() or "").strip() or default

    def _save_current_as_preset(self):
        team = getattr(self, "current_team", None)
        if team is None:
            return
        label = self._ask_preset_name(team)
        if label is None:      # 取消
            return
        try:
            unsaved = self._has_unsaved_changes()
            cls = getattr(self, "current_char_cls", None)
            if unsaved and cls is not None:
                meta = team_presets.save_preset(team, label=label,
                                                source="manual", dedupe=False)
                folder = team_presets._preset_dir(team, meta["id"])
                char_name = _upstream.get_english_char_name(cls) if hasattr(_upstream, "get_english_char_name") else cls.__name__
                (folder / f"{char_name}.py").write_text(self.editor.toPlainText(), encoding="utf-8")
            else:
                meta = team_presets.save_preset(team, label=label,
                                                source="manual", dedupe=True)
            self._update_preset_button()
            show_toast(self.window(), f"已保存预设：{meta.get('label')}", title="代码预设")
        except Exception as error:
            show_toast(self.window(), f"保存失败：{error}", title="代码预设", tone="danger")

    def _reload_current_team(self):
        team = getattr(self, "current_team", None)
        if team is None:
            return
        if not self._guard_unsaved_changes():
            return
        try:
            from src.char import CustomCharLoader as loader
            loader.clear_team_char_cache(loader.normalize_team(team))
        except Exception:
            pass
        reloaded = self._safe_reload_live(team)
        self._refresh_team_list(team)
        verify_team_code(team, "手动重载后")
        show_toast(self.window(),
                   f"已重新载入" + (f"，替换 {reloaded} 个角色" if reloaded else ""),
                   title="代码预设")

    def _delete_preset(self, preset_id):
        team = getattr(self, "current_team", None)
        if team is None or not preset_id:
            return
        try:
            items = team_presets.list_presets(team)
            label = next((str(item.get("label") or preset_id) for item in items if item.get("id") == preset_id), str(preset_id))
        except Exception:
            label = str(preset_id)
        if not confirm(
            self.window(),
            "删除预设",
            f"确定要删除预设「{label}」吗？删除后无法恢复。",
            ok_text="删除",
            danger=True,
        ):
            return
        try:
            team_presets.delete_preset(team, preset_id)
            self._update_preset_button()
            show_toast(self.window(), "预设已删除", title="代码预设")
        except Exception as error:
            show_toast(self.window(), f"删除失败：{error}", title="代码预设", tone="danger")

    # ---- 上游钩子：列表/选中/导入/删除后同步预设状态 ----

    def _refresh_team_list(self, selected_team=None):
        super()._refresh_team_list(selected_team)
        self._refresh_team_item_badges()
        self._rebuild_member_tabs()
        self._update_preset_button()
        self._sync_studio_chrome()
        if self._team_indicator is not None:
            self._team_indicator.sync(animate=False)

    def _refresh_team_state_marker(self):
        super()._refresh_team_state_marker()
        team = getattr(self, "current_team", None)
        if team is not None and hasattr(self, "team_list"):
            for row in range(self.team_list.count()):
                item = self.team_list.item(row)
                if item is not None and item.data(Qt.ItemDataRole.UserRole) == list(team):
                    self._apply_team_item_meta(item, team)
                    self.team_list.viewport().update()
                    break
        self._sync_studio_chrome()

    def _team_selected(self, row):
        def _do():
            super(CharacterCodeTab, self)._team_selected(row)
            self._rebuild_member_tabs()
            self._update_preset_button()
            self._sync_studio_chrome()
        self._run_code_crossfade(_do)

    def _on_workshop_index_ready(self, result):
        self._workshop_loading = False
        self.workshop_button.setEnabled(True)
        kind, payload = result
        if kind != "ok":
            _upstream.show_info_bar(self.window(), payload, title=self.tr("Workshop Error"), error=True)
            return
        dialog = _upstream.WorkshopDialog(
            payload,
            parent=self.window(),
            current_team=getattr(self, "current_team", None),
        )
        dialog.import_requested.connect(lambda code: self._import_workshop_code(code, dialog))
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def _import_workshop_code(self, code, parent):
        if self._workshop_downloading:
            target = parent if (parent is not None and shiboken6.isValid(parent)) else self.window()
            show_toast(target, "正在下载配置，请稍候…", title=self.tr("Workshop"),
                       tone="warning", duration=1800)
            return
        if parent is not None and shiboken6.isValid(parent) and hasattr(parent, "set_downloading"):
            parent.set_downloading(code, True)
        self._last_import_ok = False
        try:
            super()._import_workshop_code(code, parent)
        finally:
            if not self._workshop_downloading and parent is not None and shiboken6.isValid(parent):
                if hasattr(parent, "set_downloading"):
                    parent.set_downloading(None, False)
                if self._last_import_ok and hasattr(parent, "mark_imported"):
                    parent.mark_imported(code)

    def _on_workshop_archive_ready(self, result, parent, code):
        self._last_import_ok = False
        try:
            super()._on_workshop_archive_ready(result, parent, code)
        finally:
            if parent is not None and shiboken6.isValid(parent):
                if hasattr(parent, "set_downloading"):
                    parent.set_downloading(None, False)
                if self._last_import_ok and hasattr(parent, "mark_imported"):
                    parent.mark_imported(code)

    def _preview_and_import_archive(self, archive_path, expected_team=None):
        """导入成功后额外存一套预设：导入方式（zip/工坊）保持原样。"""
        info = None
        try:
            info = _upstream.inspect_team_archive(archive_path)
        except Exception:
            info = None
        imported = super()._preview_and_import_archive(archive_path, expected_team=expected_team)
        self._last_import_ok = bool(imported)
        if imported and info:
            try:
                meta = team_presets.save_preset(info["team"], source="import",
                                                manifest=info.get("manifest") or {})
                self._update_preset_button()
                _log(f"character-code: 导入已存为预设「{meta.get('label')}」")
            except Exception as error:
                _log(f"character-code: 导入后保存预设失败 {error}", "warning")
            verify_team_code(info["team"], "导入后")
            self._safe_reload_live(info["team"])
        return imported

    def _safe_reload_live(self, team):
        """把新类套到正在运行的战斗任务上（上游导入后也会做，切换预设时需要补）。"""
        try:
            return int(self._reload_live_team_code(team) or 0)
        except Exception as error:
            _log(f"character-code: 替换运行中任务失败 {error}", "warning")
            return 0

    def _delete_team(self):
        team = getattr(self, "current_team", None)
        super()._delete_team()
        if team is None:
            return
        try:
            if team not in _upstream.list_custom_teams():
                team_presets.purge_team(team)
        except Exception:
            pass

    def showEvent(self, event):
        # 等控件完成 polish 之后再量尺寸，sizeHint 才包含样式表的 padding。
        super().showEvent(event)
        if not self._buttons_aligned:
            self._buttons_aligned = True
            align_team_buttons(self)


BUTTON_NAMES = (
    "create_team_button", "delete_team_button", "workshop_button",
    "import_team_button", "export_team_button", "upload_team_button",
)


def align_team_buttons(tab):
    """把左侧 3 行 × 2 列按钮对齐成规整网格。

    上游用三个独立 QHBoxLayout 摆放，每行各按自身文字宽度居中，于是
    行首缩进分别是 17 / 30 / 0，右边缘也参差。这里按**列**取最大宽度统一，
    并给每行补一个 stretch 把内容顶到左边；总宽放不下时保持原样，避免重叠。
    """
    buttons = {getattr(tab, name, None) for name in BUTTON_NAMES}
    buttons.discard(None)
    anchor = getattr(tab, "team_list", None)
    if len(buttons) < 2 or anchor is None:
        return
    parent = anchor.parentWidget()
    if parent is None or parent.layout() is None:
        return

    rows = []

    def walk(layout):
        for index in range(layout.count()):
            sub = layout.itemAt(index).layout()
            if sub is None:
                continue
            widgets = [sub.itemAt(i).widget() for i in range(sub.count())]
            widgets = [w for w in widgets if w is not None]
            if any(w in buttons for w in widgets):
                rows.append((sub, widgets))
            else:
                walk(sub)

    walk(parent.layout())
    if not rows:
        return

    column_width = {}
    for _row, widgets in rows:
        for index, widget in enumerate(widgets):
            column_width[index] = max(column_width.get(index, 0), widget.sizeHint().width())

    spacing = max(row.spacing() for row, _ in rows)
    total = sum(column_width.values()) + spacing * max(len(column_width) - 1, 0)
    if total > parent.width():
        return

    for row, widgets in rows:
        for index, widget in enumerate(widgets):
            widget.setFixedWidth(column_width[index])
        last = row.itemAt(row.count() - 1)
        if last is None or last.spacerItem() is None:
            row.addStretch(1)
