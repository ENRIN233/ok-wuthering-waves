"""工坊离线镜像：把工坊索引与全部配置 zip 缓存到本地，并让工坊在断网时可用。

两层能力：
1. 缓存管理页：下载/更新 teams.json 与 codes/*.zip，显示占用与更新时间；
2. 运行时兜底：给上游打两个补丁（模块函数 + 类方法），使「工坊」在无网络时
   读本地索引、导入时用本地 zip，全程不改上游文件。
"""

import json
import tempfile
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QSizePolicy, QVBoxLayout, QWidget,
)

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card, SettingGroup, SettingRow
from ok.ui.qt.kit.feedback import Pill, ProgressRing, show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.layout import FlowLayout
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.theme import set_style_property, theme
from ok.ui.qt.widget.CustomTab import CustomTab

from .common import (
    ChineseText, INDEX_FILE, WORKSHOP_REPO,
    cache_codes_dir, cache_dir, fetch_archive, fetch_index,
    flatten_index, folder_size, human_size, last_channel, load_cached_codes,
    locale_name, read_meta, safe_filename, set_prefer_offline, write_meta,
)

PATCH_FLAG = "_okww_toolbox_patched"
MAX_ARCHIVE = 20_000_000
RESPONSIVE_BREAKPOINT = 820
NARROW_KPI_BREAKPOINT = 520


def install_patches():
    """让工坊优先用本地缓存：列表可离线，导入走本地 zip。"""
    try:
        import src.gui.CharacterCodeTab as upstream
    except Exception:
        return
    if getattr(upstream, PATCH_FLAG, False):
        return

    original_fetch = getattr(upstream, "fetch_all_workshop_teams", None)
    if callable(original_fetch):
        def fetch_all_workshop_teams():
            if prefer_offline():
                cached = load_cached_codes()
                if cached:
                    return cached
            # 上游内置的域名已经下线。先走工具箱维护的多候选源
            # （直链 → GitHub API），再回落到上游原函数，最后才是缓存。
            try:
                _url, payload = fetch_index()
                fresh = flatten_index(payload)
                if fresh:
                    return fresh
            except Exception:
                pass
            try:
                return original_fetch()
            except Exception:
                cached = load_cached_codes()
                if cached:
                    return cached
                raise
        fetch_all_workshop_teams.__wrapped__ = original_fetch
        upstream.fetch_all_workshop_teams = fetch_all_workshop_teams

    tab_class = getattr(upstream, "CharacterCodeTab", None)
    original_import = getattr(tab_class, "_import_workshop_code", None) if tab_class else None
    if callable(original_import) and not getattr(original_import, "_okww_toolbox", False):
        def _import_workshop_code(self, code, parent):
            preview = getattr(self, "_preview_and_import_archive", None)
            if not callable(preview):
                return original_import(self, code, parent)
            try:
                data = fetch_archive(code, limit=MAX_ARCHIVE)  # 缓存命中或带 API 兜底下载
                suffix = safe_filename(code.get("filename") or "")
                with tempfile.TemporaryDirectory() as temp_dir:
                    target = Path(temp_dir) / suffix
                    target.write_bytes(data)
                    return preview(target, expected_team=None)
            except Exception:
                # 工具箱通道失败时，仍把控制权交回上游（保留原有报错提示）。
                return original_import(self, code, parent)
        _import_workshop_code._okww_toolbox = True
        tab_class._import_workshop_code = _import_workshop_code

    setattr(upstream, PATCH_FLAG, True)


def _make_kpi_tile(title: str, parent=None):
    """构建一枚紧凑的 inset 数值卡片，返回 (tile_card, value_label)。"""
    tile = Card(parent, look="inset")
    layout = QVBoxLayout(tile)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(4)
    caption = Label(title, "caption", tile)
    value = Label("-", "title", tile, tabular=True)
    layout.addWidget(caption)
    layout.addWidget(value)
    return tile, value


class MirrorTab(ChineseText, CustomTab):
    """管理工坊离线缓存：更新、查看状态、切换优先离线。"""

    _cache_progress = Signal(int, int, str)
    _cache_done = Signal(object)
    _refresh_done = Signal(int, object)

    def __init__(self):
        super().__init__()
        self._updating = False
        self._refresh_gen = 0
        self._layout_mode: tuple[bool, bool] | None = None
        self._copy_buttons: dict[str, Button] = {}
        self._kpi_tiles: list[Card] = []
        install_patches()
        self._cache_progress.connect(self._on_cache_progress)
        self._cache_done.connect(self._on_cache_done)
        self._refresh_done.connect(self._on_refresh_done)
        self._build_ui()
        self._update_responsive_layout(force=True)
        self.refresh()

    @staticmethod
    def _is_zh() -> bool:
        name = locale_name().lower()
        return not name or name.startswith("zh")

    @property
    def name(self):
        return self.t("Workshop offline mirror")

    @property
    def icon(self):
        return icon("layers")

    # ---------------------------------------------------------------- UI

    def _build_ui(self):
        self.value_labels = {}

        # ---------- 1. 缓存驾驶舱卡 ----------
        hero = Card(self.view)
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(20, 18, 20, 18)
        hero_layout.setSpacing(14)

        self._top_grid = QGridLayout()
        self._top_grid.setContentsMargins(0, 0, 0, 0)
        self._top_grid.setHorizontalSpacing(16)
        self._top_grid.setVerticalSpacing(12)

        self._kpi_widget = QWidget(hero)
        self._kpi_grid = QGridLayout(self._kpi_widget)
        self._kpi_grid.setContentsMargins(0, 0, 0, 0)
        self._kpi_grid.setHorizontalSpacing(10)
        self._kpi_grid.setVerticalSpacing(10)
        for key, label in (
            ("codes", self.t("Cached codes")),
            ("teams", self.t("Covered teams")),
            ("size", self.t("Cache size")),
        ):
            tile, val_lbl = _make_kpi_tile(label, self._kpi_widget)
            tile.setMinimumWidth(112)
            self.value_labels[key] = val_lbl
            self._kpi_tiles.append(tile)

        self._actions_widget = QWidget(hero)
        actions_col = QVBoxLayout(self._actions_widget)
        actions_col.setContentsMargins(0, 0, 0, 0)
        actions_col.setSpacing(8)

        self._btn_flow = FlowLayout(spacing=8, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        open_button = Button(self.t("Open folder"), icon="folder", parent=self._actions_widget)
        open_button.clicked.connect(self._open_folder)
        self.update_button = Button(self.t("Update cache"), icon="download", variant="primary", parent=self._actions_widget)
        self.update_button.clicked.connect(self.update_cache)
        self._btn_flow.addWidget(open_button)
        self._btn_flow.addWidget(self.update_button)
        actions_col.addLayout(self._btn_flow)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        meta_row.setSpacing(6)
        self._meta_stretch_left = True
        meta_row.addStretch(1)
        meta_row.addWidget(Label(self.t("Last update"), "caption", self._actions_widget))
        updated_lbl = Label(self.t("never"), "secondary", self._actions_widget, tabular=True)
        self.value_labels["updated"] = updated_lbl
        meta_row.addWidget(updated_lbl)
        self._meta_row = meta_row
        actions_col.addLayout(meta_row)

        hero_layout.addLayout(self._top_grid)

        self.progress_bar = QProgressBar(hero)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        hero_layout.addWidget(self.progress_bar)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.mode_pill = Pill(self.t("Ready"), "neutral", hero)
        self.progress_ring = ProgressRing(size=16, parent=hero)
        self.progress_ring.hide()
        self.status_label = Label("", "secondary", hero, word_wrap=True)
        status_row.addWidget(self.mode_pill)
        status_row.addWidget(self.progress_ring)
        status_row.addWidget(self.status_label, 1)
        hero_layout.addLayout(status_row)

        self.add_widget(hero)

        # ---------- 2. 策略与来源设置组 ----------
        group = SettingGroup(self.t("Workshop cache"), self.view)

        self.offline_box = Switch(parent=group)
        self.offline_box.toggled.connect(self._toggle_offline)
        group.add_row(SettingRow(
            self.t("Prefer offline cache"),
            self.t("Local index and cached ZIPs are used first without network requests."),
            self.offline_box,
            control_width=120,
        ))

        source_lbl = Label(
            self.t("{repo} (direct link, GitHub API fallback)").format(repo=WORKSHOP_REPO),
            "secondary", group, word_wrap=True,
        )
        source_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        source_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        source_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.value_labels["source"] = source_lbl
        group.add_row(SettingRow(self.t("Data source"), None, source_lbl, expand_control=True))

        for key, title in (
            ("index_url", self.t("Index source")),
            ("folder", self.t("Cache folder")),
        ):
            ctrl = self._make_copyable_path_control(key, group)
            group.add_row(SettingRow(title, None, ctrl, expand_control=True))

        self.add_widget(group)

        # ---------- 3. 说明横幅 ----------
        note = Card(self.view, look="inset")
        note_layout = QHBoxLayout(note)
        note_layout.setContentsMargins(16, 12, 16, 12)
        note_layout.setSpacing(10)
        self._note_icon = QLabel(note)
        self._note_icon.setFixedSize(16, 16)
        note_layout.addWidget(self._note_icon, 0, Qt.AlignmentFlag.AlignTop)
        hint = Label(self.t(
            "The workshop page reads the local index when the network fails, and imports "
            "cached archives instead of downloading."), "secondary", note, word_wrap=True)
        note_layout.addWidget(hint, 1)
        self.add_widget(note)

        self._refresh_note_icon()
        theme.changed.connect(self._refresh_note_icon)

    def _make_copyable_path_control(self, key: str, parent: QWidget) -> QWidget:
        container = QWidget(parent)
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        val = Label("-", "secondary", container, word_wrap=True)
        val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        val.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        copy_btn = Button("", icon="file", variant="subtle", size="small", parent=container)
        copy_btn.setToolTip("复制" if self._is_zh() else "Copy")
        copy_btn.setEnabled(False)
        copy_btn.clicked.connect(lambda _checked=False, k=key: self._copy_value(k))
        row.addWidget(val, 1, Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(copy_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self.value_labels[key] = val
        self._copy_buttons[key] = copy_btn
        return container

    def _copy_value(self, key: str):
        label = self.value_labels.get(key)
        text = label.text().strip() if label is not None else ""
        if not text or text == "-":
            return
        QApplication.clipboard().setText(text)
        msg = "已复制到剪贴板" if self._is_zh() else "Copied to clipboard"
        show_toast(self.window(), msg, title=self.t("Workshop"), tone="success", duration=1600)

    def _update_responsive_layout(self, *, force: bool = False):
        width = self.width() or self.viewport().width()
        stacked = width > 0 and width < RESPONSIVE_BREAKPOINT
        narrow_kpi = width > 0 and width < NARROW_KPI_BREAKPOINT
        mode = (stacked, narrow_kpi)
        if not force and mode == self._layout_mode:
            return
        self._layout_mode = mode

        # Reflow KPI tiles
        for tile in self._kpi_tiles:
            self._kpi_grid.removeWidget(tile)
        if narrow_kpi:
            for col in range(3):
                self._kpi_grid.setColumnStretch(col, 1 if col < 2 else 0)
            positions = ((0, 0, 1, 1), (0, 1, 1, 1), (1, 0, 1, 2))
            for tile, (r, c, rs, cs) in zip(self._kpi_tiles, positions):
                self._kpi_grid.addWidget(tile, r, c, rs, cs)
        else:
            for col in range(3):
                self._kpi_grid.setColumnStretch(col, 1)
            for col, tile in enumerate(self._kpi_tiles):
                self._kpi_grid.addWidget(tile, 0, col)

        # Reflow hero top section (KPI vs actions)
        self._top_grid.removeWidget(self._kpi_widget)
        self._top_grid.removeWidget(self._actions_widget)
        if stacked:
            self._top_grid.setColumnStretch(0, 1)
            self._top_grid.setColumnStretch(1, 0)
            self._top_grid.addWidget(self._kpi_widget, 0, 0)
            self._top_grid.addWidget(self._actions_widget, 1, 0)
            self._btn_flow._alignment = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        else:
            self._top_grid.setColumnStretch(0, 1)
            self._top_grid.setColumnStretch(1, 0)
            self._top_grid.addWidget(self._kpi_widget, 0, 0)
            self._top_grid.addWidget(self._actions_widget, 0, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._btn_flow._alignment = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        self._btn_flow.invalidate()

        # Keep meta row aligned with button row
        if self._meta_row.count() >= 3:
            item = self._meta_row.itemAt(0)
            if item is not None and item.spacerItem() is not None:
                if stacked:
                    self._meta_row.takeAt(0)
                    self._meta_row.addStretch(1)
            elif stacked:
                self._meta_row.addStretch(1)
            else:
                last = self._meta_row.itemAt(self._meta_row.count() - 1)
                if last is not None and last.spacerItem() is not None:
                    self._meta_row.takeAt(self._meta_row.count() - 1)
                self._meta_row.insertStretch(0, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_responsive_layout()

    def showEvent(self, event):
        super().showEvent(event)
        self._update_responsive_layout()

    def _refresh_note_icon(self):
        self._note_icon.setPixmap(icon("info", "text_tertiary").pixmap(QSize(16, 16), self.devicePixelRatioF()))

    # ------------------------------------------------------------ data

    def refresh(self):
        """异步读取缓存统计与元数据，避免切页时在 UI 线程阻塞遍历磁盘。"""
        self._refresh_gen += 1
        gen = self._refresh_gen

        def worker():
            try:
                meta = read_meta()
                codes = load_cached_codes()
                teams = {str(code.get("team") or "") for code in codes if code.get("team")}
                folder = cache_dir()
                size = folder_size(folder)
                data = {
                    "codes": len(codes),
                    "teams": len(teams),
                    "size": size,
                    "updated_at": str(meta.get("updated_at") or "").strip(),
                    "index_url": str(meta.get("index_url") or "-"),
                    "folder": str(folder),
                    "offline": bool(meta.get("prefer_offline")),
                }
                self._refresh_done.emit(gen, data)
            except RuntimeError:
                pass
            except Exception as error:
                try:
                    self._refresh_done.emit(gen, {"error": str(error)})
                except RuntimeError:
                    pass

        threading.Thread(target=worker, name="toolbox_mirror_refresh", daemon=True).start()

    def _on_refresh_done(self, gen: int, data: object):
        if gen != self._refresh_gen or not isinstance(data, dict):
            return
        if "error" in data:
            self.status_label.setText(str(data["error"]))
            return
        self.value_labels["codes"].setText(str(data["codes"]))
        self.value_labels["teams"].setText(str(data["teams"]))
        self.value_labels["size"].setText(human_size(data["size"]))

        raw_updated = data["updated_at"]
        is_never = not raw_updated
        updated_lbl = self.value_labels["updated"]
        updated_lbl.setText(self.t("never") if is_never else raw_updated)
        set_style_property(updated_lbl, "role", "secondary" if is_never else "mono")

        self.value_labels["source"].setText(
            self.t("{repo} (direct link, GitHub API fallback)").format(repo=WORKSHOP_REPO))
        for key in ("index_url", "folder"):
            text = data[key]
            lbl = self.value_labels[key]
            lbl.setText(text)
            lbl.setToolTip("" if text == "-" else text)
            btn = self._copy_buttons.get(key)
            if btn is not None:
                btn.setEnabled(bool(text and text != "-"))

        offline = bool(data["offline"])
        self.offline_box.blockSignals(True)
        self.offline_box.setChecked(offline)
        self.offline_box.blockSignals(False)
        self._sync_mode_pill(offline)

    def _sync_mode_pill(self, offline: bool):
        if offline:
            self.mode_pill.setText(self.t("Prefer offline"))
            self.mode_pill.set_tone("accent")
        else:
            self.mode_pill.setText(self.t("Prefer online"))
            self.mode_pill.set_tone("neutral")

    # --------------------------------------------------------- actions

    def _toggle_offline(self, checked):
        set_prefer_offline(checked)
        self._sync_mode_pill(checked)
        self.status_label.setText(
            self.t("Offline cache preferred.") if checked else self.t("Online first.")
        )

    def _open_folder(self):
        try:
            folder = cache_dir(create=True)
            opened = QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        except Exception as error:
            show_toast(self.window(), str(error), title=self.t("Workshop"), tone="danger")
            return
        if not opened:
            msg = f"无法打开目录：{folder}" if self._is_zh() else f"Failed to open folder: {folder}"
            show_toast(self.window(), msg, title=self.t("Workshop"), tone="danger")

    def update_cache(self):
        if self._updating:
            return
        self._updating = True
        self.update_button.setEnabled(False)
        # 不确定阶段仅显示 ProgressRing；进入确定进度后再切换为 QProgressBar（不再双转圈）。
        self.progress_bar.hide()
        self.progress_ring.set_value(None)
        self.progress_ring.show()
        self.status_label.setText(self.t("Fetching workshop index ..."))

        def worker():
            try:
                index_url, payload = fetch_index()
                cache = cache_dir(create=True)
                (cache / INDEX_FILE).write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

                codes = flatten_index(payload)
                codes_dir = cache_codes_dir(create=True)
                total = max(1, len(codes))
                self._cache_progress.emit(0, total, self.t("Caching {done}/{total} ...").format(done=0, total=len(codes)))
                downloaded = skipped = failed = 0
                for position, code in enumerate(codes, 1):
                    name = safe_filename(code.get("filename") or "")
                    target = codes_dir / name
                    if target.is_file():
                        skipped += 1
                    else:
                        try:
                            target.write_bytes(fetch_archive(code, limit=MAX_ARCHIVE))
                            downloaded += 1
                        except Exception:
                            failed += 1
                    if position % 5 == 0 or position == len(codes):
                        self._cache_progress.emit(
                            position, total,
                            self.t("Caching {done}/{total} ...").format(done=position, total=len(codes)))

                meta = read_meta()
                meta.update({
                    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "index_url": index_url,
                    "codes": len(codes),
                })
                write_meta(meta)
                self._cache_done.emit(("done", downloaded, skipped, failed, last_channel()))
            except Exception as error:
                self._cache_done.emit(("error", str(error)))

        threading.Thread(target=worker, name="toolbox_mirror_update", daemon=True).start()

    def _on_cache_progress(self, done: int, total: int, text: str):
        self.progress_ring.hide()
        self.progress_bar.setRange(0, max(1, total))
        self.progress_bar.setValue(done)
        self.progress_bar.show()
        self.status_label.setText(text)

    def _on_cache_done(self, payload):
        self._updating = False
        self.progress_ring.hide()
        self.progress_bar.hide()
        self.update_button.setEnabled(True)
        if payload[0] == "error":
            self.status_label.setText(payload[1])
            show_toast(self.window(), payload[1], title=self.t("Workshop"), tone="danger")
            return
        _, downloaded, skipped, failed, channel = payload
        self.refresh()
        self.status_label.setText(self.t(
            "Done: {new} new, {kept} kept, {failed} failed.").format(
            new=downloaded, kept=skipped, failed=failed)
            + "  " + self.t("Channel: {channel}").format(channel=channel))
        show_toast(self.window(), self.t("Cache updated."), title=self.t("Workshop"),
                   tone="danger" if failed else "success")


install_patches()
