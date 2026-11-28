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

from PySide6.QtWidgets import QLineEdit, QMenu

from ok.ui.qt.kit.dialogs import Dialog

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import show_toast

from . import presets as team_presets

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
    "Suoming": "锁瞑",
    "Qingxiao": "清霄",
    "Lily": "莉莉",
    "Lili": "莉莉",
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


class CharacterCodeTab(_BuiltinTab):
    """上游页面的薄包装。

    保留子类而非直接复用上游类，是为了给后续补丁留一个稳定的落点：
    上游改了什么，只需在这里覆盖，不必动 `src/gui/CharacterCodeTab.py`。
    """

    def __init__(self):
        # 上游若已在某次更新里把域名改对，这里的赋值也是幂等的。
        _patch_workshop_endpoints()
        super().__init__()
        self._buttons_aligned = False
        # 插件导入时 og.app 可能还没建好，页面真正创建时再补一次（只跑一次）。
        _audit_missing_names()
        self._install_preset_button()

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
        self._update_preset_button()

    def _team_selected(self, row):
        super()._team_selected(row)
        self._update_preset_button()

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
