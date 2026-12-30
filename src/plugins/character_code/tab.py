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
from pathlib import Path

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QMenu, QSizePolicy, QSplitter, QTextEdit, QVBoxLayout, QWidget,
)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.feedback import show_toast
from ok.ui.qt.kit.icons import icon as kit_icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import _CrossfadeBlender, _PageFadeDriver, _spec_for_duration, paint_rounded
from ok.ui.qt.kit.spring import RectSpring, should_skip_motion
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, rgba, set_style_property, theme

from . import presets as team_presets

CODE_FADE_DURATION = 220
TEAM_INDICATOR_DURATION = 150
_DIFF_CACHE_MAX = 12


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
        theme.changed.connect(lambda: team_list.viewport().update())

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
        self.hide()

    def is_animating(self) -> bool:
        return self._fade.is_running()

    def capture_host(self) -> QPixmap | None:
        if self._fade.is_running() and self._blender.ready():
            pix = self._blender.capture_pixmap(self._progress)
            if pix is not None:
                return pix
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
    def _polish_dialog_text_boxes(dialog):
        import shiboken6
        dialog.body.setSpacing(10)

        def _apply_boxes():
            if not shiboken6.isValid(dialog):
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

        _apply_boxes()
        theme.changed.connect(_apply_boxes)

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

    # 3. WorkshopDialog 表格去网格线、隔行底色、搜索图标与小胶囊按钮，窗口化下完整容纳最后一列「导入」
    class PolishedWorkshopDialog(_upstream.WorkshopDialog):
        def __init__(self, codes, team_name=None, parent=None):
            super().__init__(codes, team_name, parent)
            self._width = 1140
            self.panel.setFixedWidth(self._width)
            self.panel.setMinimumHeight(600)
            self.search_edit.addAction(kit_icon("search", "text_tertiary"), QLineEdit.ActionPosition.LeadingPosition)
            set_style_property(self.count_label, "role", "chip")
            self.table.setShowGrid(False)
            self.table.setAlternatingRowColors(True)
            self.table.verticalHeader().setDefaultSectionSize(42)
            self.table.setColumnWidth(0, 185)
            self.table.setColumnWidth(2, 125)
            self.table.setColumnWidth(3, 80)
            self.table.setColumnWidth(4, 112)
            self.table.setColumnWidth(5, 108)
            self.table.setStyleSheet("")

        def _fit(self) -> None:
            parent = self.parentWidget()
            if parent is None:
                return
            self.setGeometry(parent.rect())
            margin_x = 16
            margin_y = 20
            max_width = min(self._width, max(680, self.width() - 2 * margin_x))
            self.panel.setFixedWidth(max_width)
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
            self.table.setUpdatesEnabled(False)
            try:
                super()._update_table()
                for row in range(self.table.rowCount()):
                    holder = self.table.cellWidget(row, 5)
                    if holder is None:
                        continue
                    if holder.layout() is not None:
                        holder.layout().setContentsMargins(0, 2, 0, 2)
                    for btn in holder.findChildren(Button):
                        btn.set_variant("tonal")
                        btn.setFixedHeight(28)
                        btn.setMinimumWidth(68)
                        btn.setMaximumWidth(86)
            finally:
                self.table.setUpdatesEnabled(True)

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

    def __init__(self):
        # 上游若已在某次更新里把域名改对，这里的赋值也是幂等的。
        _patch_workshop_endpoints()
        self._ui_ready = False
        self._diff_count = 0
        self._diff_line_set: frozenset[int] = frozenset()
        self._defer_diff = False
        self._diff_timer = None
        self._diff_cache: OrderedDict[tuple, frozenset[int]] = OrderedDict()
        self._builtin_code_cache: dict[str, list[str]] = {}
        self._in_code_transition = False
        self._team_indicator = None
        self._code_overlay = None
        self._last_filter_sig = None
        super().__init__()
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
        self._sync_studio_chrome()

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

        self.team_list.setParent(left_card)
        self.team_list.setObjectName("teamSidebarList")
        self.team_list.setMinimumWidth(0)
        self.team_list.setMaximumWidth(16777215)
        self.team_list.setSpacing(2)
        self._team_indicator = _TeamListRowIndicator(self.team_list)
        ll.addWidget(self.team_list, 1)

        # 全切状态按钮兼作蓝/红圆点图例，独立占一行保证文字不截断
        self.switch_all_button.setParent(left_card)
        self.switch_all_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        ll.addWidget(self.switch_all_button)

        # 高频主动作行：创建队伍 + 创意工坊
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.create_team_button.setParent(left_card)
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

        self.more_actions_button = Button("更多", icon="gear")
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

        self.code_state_pill = Label("", "chip", right_card)
        self.code_state_pill.setObjectName("codeStatePill")
        top.addWidget(self.code_state_pill)

        top.addStretch(1)

        if getattr(self, "preset_button", None) is not None:
            self.preset_button.setParent(right_card)
            self.preset_button.set_variant("tonal")
            self.preset_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            top.addWidget(self.preset_button)
        self.team_info_button.setParent(right_card)
        self.team_info_button.set_variant("subtle")
        top.addWidget(self.team_info_button)
        self.ask_ai_button.setParent(right_card)
        self.ask_ai_button.set_variant("secondary")
        top.addWidget(self.ask_ai_button)
        rl.addLayout(top)

        # 嵌合代码编辑卡片（#codeEditorHeader + CodeEditor）
        self.editor_frame = Card(look="inset")
        self.editor_frame.setObjectName("editorFrame")
        efl = QVBoxLayout(self.editor_frame)
        efl.setContentsMargins(0, 0, 0, 0)
        efl.setSpacing(0)

        editor_header = QWidget(self.editor_frame)
        editor_header.setObjectName("codeEditorHeader")
        ehl = QHBoxLayout(editor_header)
        ehl.setContentsMargins(14, 7, 14, 7)
        ehl.setSpacing(8)
        self.editor_file_label = Label("未选择角色", "mono", editor_header)
        ehl.addWidget(self.editor_file_label)
        ehl.addStretch(1)
        self.editor_diff_label = Label("", "caption", editor_header, tabular=True)
        ehl.addWidget(self.editor_diff_label)
        efl.addWidget(editor_header)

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
        from PySide6.QtGui import QKeySequence, QShortcut
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._save_shortcut.activated.connect(self.save_button.click)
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
QLabel#codeStatePill {{
    font-size: 11.5px; font-weight: 600; border-radius: 6px; padding: 2px 8px;
    background: {tokens['control']}; color: {tokens['text_secondary']}; border: 1px solid {tokens['border']};
}}
QLabel#codeStatePill[state="import"] {{
    background: {rgba(QColor('#479EF5' if dark else '#0F6CBD'), 0.14)};
    color: {'#6CB4FA' if dark else '#0F6CBD'};
    border-color: {rgba(QColor('#479EF5' if dark else '#0F6CBD'), 0.35)};
}}
QLabel#codeStatePill[state="builtin"] {{
    background: {rgba(QColor('#F1707B' if dark else '#D13438'), 0.14)};
    color: {'#F48790' if dark else '#C42B30'};
    border-color: {rgba(QColor('#F1707B' if dark else '#D13438'), 0.35)};
}}
QLabel#codeStatePill[state="dirty"] {{
    background: {rgba(QColor(tokens['warning']), 0.16)};
    color: {tokens['warning']};
    border-color: {rgba(QColor(tokens['warning']), 0.45)};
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

    def _on_diff_theme_changed(self):
        if self._diff_line_set and hasattr(self, "editor"):
            self._sync_visible_diff_selections()

    def eventFilter(self, watched, event):
        editor = getattr(self, "editor", None)
        if (editor is not None and event.type() == QEvent.Type.Resize and self._diff_line_set
                and watched is editor.viewport()):
            QTimer.singleShot(0, self._sync_visible_diff_selections)
        if watched is editor and hasattr(self, "editor_frame"):
            if event.type() == QEvent.Type.FocusIn:
                set_style_property(self.editor_frame, "focused", True)
            elif event.type() == QEvent.Type.FocusOut:
                set_style_property(self.editor_frame, "focused", False)
        return super().eventFilter(watched, event)

    def _filter_team_list(self, text):
        q = text.strip().casefold()
        visible_count = 0
        hidden_flags = []
        for row in range(self.team_list.count()):
            item = self.team_list.item(row)
            team = item.data(Qt.ItemDataRole.UserRole) or ()
            haystack = " ".join([item.text()] + [str(n) for n in team]).casefold()
            matched = not q or all(tok in haystack for tok in q.split())
            is_hidden = not matched
            if item.isHidden() != is_hidden:
                item.setHidden(is_hidden)
            hidden_flags.append(is_hidden)
            if matched:
                visible_count += 1
        if hasattr(self, "team_count_chip"):
            total = self.team_list.count()
            self.team_count_chip.setText(f"{visible_count}/{total}" if q else f"{total} 支")
        sig = (q, tuple(hidden_flags))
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
        if hasattr(self, "editor_file_label"):
            if cls is None or self.current_team is None:
                self.editor_file_label.setText("未选择角色")
                self.editor_diff_label.setText("")
            else:
                self.editor_file_label.setText(f"{cls.__name__}.py")
                if self._diff_count > 0:
                    self.editor_diff_label.setText(f"与内置代码差异 {self._diff_count} 行")
                else:
                    self.editor_diff_label.setText("与内置代码一致")
        if hasattr(self, "code_state_pill"):
            if self.current_team is None:
                self.code_state_pill.setText("未选队伍")
                set_style_property(self.code_state_pill, "state", "none")
            elif self._has_unsaved_changes():
                self.code_state_pill.setText("未保存更改")
                set_style_property(self.code_state_pill, "state", "dirty")
            else:
                state = getattr(self, "current_code_state", None)
                if state == _upstream.TEAM_CODE_MODE_IMPORT:
                    self.code_state_pill.setText("导入代码生效中")
                    set_style_property(self.code_state_pill, "state", "import")
                elif state == _upstream.TEAM_CODE_MODE_BUILTIN:
                    self.code_state_pill.setText("内置代码生效中")
                    set_style_property(self.code_state_pill, "state", "builtin")
                else:
                    self.code_state_pill.setText("未导入（内置）")
                    set_style_property(self.code_state_pill, "state", "none")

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
        if dy and self._diff_line_set:
            self._sync_visible_diff_selections()

    def _sync_visible_diff_selections(self, *_args):
        diff_set = self._diff_line_set
        if not diff_set:
            if self.editor.extraSelections():
                self.editor.setExtraSelections([])
            return
        highlight = QColor(245, 184, 61, 36 if theme.is_dark() else 55)
        vp_h = self.editor.viewport().height()
        offset = self.editor.contentOffset()
        block = self.editor.firstVisibleBlock()
        selections = []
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
        self.editor.setExtraSelections(selections)

    def _apply_diff_lines(self, changed_lines):
        # Viewport-only ExtraSelections: ~40 visible blocks (<0.5ms) even on 3,000+ line diffs.
        self._diff_line_set = changed_lines if isinstance(changed_lines, frozenset) else frozenset(changed_lines)
        self._diff_count = len(self._diff_line_set)
        self._sync_visible_diff_selections()
        self._sync_studio_chrome()

    def _compute_diff_lines(self, cls, current_text):
        key = (cls.__name__, hash(current_text), len(current_text))
        cached = self._diff_cache.get(key)
        if cached is not None:
            self._diff_cache.move_to_end(key)
            return cached
        builtin_lines = self._builtin_code_cache.get(cls.__name__)
        if builtin_lines is None:
            builtin_lines = _upstream.read_builtin_char_code(cls).splitlines()
            self._builtin_code_cache[cls.__name__] = builtin_lines
        current_lines = current_text.splitlines()
        changed = set()
        for tag, _i1, _i2, j1, j2 in _upstream.difflib.SequenceMatcher(
            None, builtin_lines, current_lines
        ).get_opcodes():
            if tag != "equal":
                changed.update(range(j1, max(j2, j1 + 1)))
        lines = frozenset(changed)
        self._diff_cache[key] = lines
        while len(self._diff_cache) > _DIFF_CACHE_MAX:
            self._diff_cache.popitem(last=False)
        return lines

    def _highlight_changed_lines(self):
        cls = getattr(self, "current_char_cls", None)
        if cls is None:
            if self._diff_timer is not None:
                self._diff_timer.stop()
            self._diff_line_set = frozenset()
            self.editor.setExtraSelections([])
            self._diff_count = 0
            self._sync_studio_chrome()
            return
        current_text = self.editor.toPlainText()
        cache_key = (cls.__name__, hash(current_text), len(current_text))
        if cache_key in self._diff_cache:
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
        lines = self._compute_diff_lines(cls, current_text)
        self._apply_diff_lines(lines)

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
        button.setText(f"预设 ({len(items)})" if items else "预设")
        current = next((item.get("label") for item in items if item.get("id") == active), None)
        button.setToolTip(f"当前预设：{current}" if current
                          else "点这里保存/切换这支队伍的多套代码（不影响导入）")

    def _open_preset_menu(self):
        team = getattr(self, "current_team", None)
        if team is None:
            return
        if not self._guard_unsaved_changes():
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
            mark = "✓ " if item.get("id") == active else "　"
            action = menu.addAction(f"{mark}{item.get('label') or item.get('id')}")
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
                action = delete_menu.addAction(item.get("label") or item.get("id"))
                action.triggered.connect(
                    lambda _checked=False, preset_id=item.get("id"): self._delete_preset(preset_id))
        menu.exec(self.preset_button.mapToGlobal(self.preset_button.rect().bottomLeft()))

    def _apply_preset(self, preset_id):
        team = getattr(self, "current_team", None)
        if team is None or not preset_id:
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
            team_presets.delete_preset(team, preset_id)
            self._update_preset_button()
            show_toast(self.window(), "预设已删除", title="代码预设")
        except Exception as error:
            show_toast(self.window(), f"删除失败：{error}", title="代码预设", tone="danger")

    # ---- 上游钩子：列表/选中/导入/删除后同步预设状态 ----

    def _refresh_team_list(self, selected_team=None):
        super()._refresh_team_list(selected_team)
        self._rebuild_member_tabs()
        self._update_preset_button()
        self._sync_studio_chrome()
        if self._team_indicator is not None:
            self._team_indicator.sync(animate=False)

    def _team_selected(self, row):
        def _do():
            super(CharacterCodeTab, self)._team_selected(row)
            self._rebuild_member_tabs()
            self._update_preset_button()
            self._sync_studio_chrome()
        self._run_code_crossfade(_do)

    def _preview_and_import_archive(self, archive_path, expected_team=None):
        """导入成功后额外存一套预设：导入方式（zip/工坊）保持原样。"""
        info = None
        try:
            info = _upstream.inspect_team_archive(archive_path)
        except Exception:
            info = None
        imported = super()._preview_and_import_archive(archive_path, expected_team=expected_team)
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
