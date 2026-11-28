"""工坊离线镜像：把工坊索引与全部配置 zip 缓存到本地，并让工坊在断网时可用。

两层能力：
1. 缓存管理页：下载/更新 teams.json 与 codes/*.zip，显示占用与更新时间；
2. 运行时兜底：给上游打两个补丁（模块函数 + 类方法），使「工坊」在无网络时
   读本地索引、导入时用本地 zip，全程不改上游文件。
"""

import json
import tempfile
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QCheckBox, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.feedback import show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.widget.CustomTab import CustomTab

from .common import (
    ChineseText, INDEX_FILE, WORKSHOP_REPO,
    cache_codes_dir, cache_dir, fetch_archive, fetch_index,
    flatten_index, folder_size, human_size, last_channel, load_cached_codes,
    prefer_offline, read_meta, safe_filename, set_prefer_offline, write_meta,
)

PATCH_FLAG = "_okww_toolbox_patched"
MAX_ARCHIVE = 20_000_000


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


class MirrorTab(ChineseText, CustomTab):
    """管理工坊离线缓存：更新、查看状态、切换优先离线。"""

    def __init__(self):
        super().__init__()
        install_patches()
        self._build_ui()
        self.refresh()

    @property
    def name(self):
        return self.t("Workshop offline mirror")

    @property
    def icon(self):
        return icon("layers")

    # ---------------------------------------------------------------- UI

    def _build_ui(self):
        panel = QWidget(self.view)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(8)
        self.value_labels = {}
        for row, key in enumerate(
                ("codes", "teams", "size", "updated", "source", "index_url", "folder")):
            title = {
                "codes": self.t("Cached codes"),
                "teams": self.t("Covered teams"),
                "size": self.t("Cache size"),
                "updated": self.t("Last update"),
                "source": self.t("Data source"),
                "index_url": self.t("Index source"),
                "folder": self.t("Cache folder"),
            }[key]
            grid.addWidget(QLabel(title, panel), row, 0, Qt.AlignLeft | Qt.AlignTop)
            value = QLabel("-", panel)
            value.setWordWrap(True)
            value.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid.addWidget(value, row, 1)
            self.value_labels[key] = value
        layout.addLayout(grid)

        actions = QHBoxLayout()
        self.update_button = Button(self.t("Update cache"), icon="download", variant="primary", parent=panel)
        self.update_button.clicked.connect(self.update_cache)
        actions.addWidget(self.update_button)
        open_button = Button(self.t("Open folder"), icon="folder", parent=panel)
        open_button.clicked.connect(self._open_folder)
        actions.addWidget(open_button)
        self.offline_box = QCheckBox(self.t("Prefer offline cache"), panel)
        self.offline_box.toggled.connect(self._toggle_offline)
        actions.addWidget(self.offline_box)
        actions.addStretch(1)
        layout.addLayout(actions)

        self.status_label = QLabel("", panel)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.add_card(self.t("Workshop cache"), panel)

        hint = QLabel(self.t(
            "The workshop page reads the local index when the network fails, and imports "
            "cached archives instead of downloading."), self.view)
        hint.setWordWrap(True)
        self.add_card(self.t("How it works"), hint)

    # ------------------------------------------------------------ data

    def refresh(self):
        meta = read_meta()
        codes = load_cached_codes()
        teams = {str(code.get("team") or "") for code in codes if code.get("team")}
        size = folder_size(cache_dir())
        self.value_labels["codes"].setText(str(len(codes)))
        self.value_labels["teams"].setText(str(len(teams)))
        self.value_labels["size"].setText(human_size(size))
        self.value_labels["updated"].setText(str(meta.get("updated_at") or self.t("never")))
        self.value_labels["source"].setText(
            self.t("{repo} (direct link, GitHub API fallback)").format(repo=WORKSHOP_REPO))
        self.value_labels["index_url"].setText(str(meta.get("index_url") or "-"))
        self.value_labels["folder"].setText(str(cache_dir()))
        self.offline_box.blockSignals(True)
        self.offline_box.setChecked(prefer_offline())
        self.offline_box.blockSignals(False)

    # --------------------------------------------------------- actions

    def _toggle_offline(self, checked):
        set_prefer_offline(checked)
        self.status_label.setText(
            self.t("Offline cache preferred.") if checked else self.t("Online first."))

    def _open_folder(self):
        folder = cache_dir(create=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def update_cache(self):
        self.update_button.setEnabled(False)
        try:
            self.status_label.setText(self.t("Fetching workshop index ..."))
            QApplication.processEvents()
            index_url, payload = fetch_index()
            cache = cache_dir(create=True)
            (cache / INDEX_FILE).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

            codes = flatten_index(payload)
            codes_dir = cache_codes_dir(create=True)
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
                    self.status_label.setText(self.t("Caching {done}/{total} ...").format(
                        done=position, total=len(codes)))
                    QApplication.processEvents()

            meta = read_meta()
            meta.update({
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "index_url": index_url,
                "codes": len(codes),
            })
            write_meta(meta)
            self.refresh()
            self.status_label.setText(self.t(
                "Done: {new} new, {kept} kept, {failed} failed.").format(
                new=downloaded, kept=skipped, failed=failed)
                + "  " + self.t("Channel: {channel}").format(channel=last_channel()))
            show_toast(self.window(), self.t("Cache updated."), title=self.t("Workshop"),
                       tone="danger" if failed else "success")
        except Exception as error:
            self.status_label.setText(str(error))
            show_toast(self.window(), str(error), title=self.t("Workshop"), tone="danger")
        finally:
            self.update_button.setEnabled(True)


install_patches()
