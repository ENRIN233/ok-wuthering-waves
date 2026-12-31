"""队伍备份中心：把 configs/custom_teams 下的队伍整包备份、逐文件校验、查看历史快照并安全恢复。

只读源目录、只写用户指定的备份目录；恢复前自动创建 pre-restore- 安全备份，支持进度与取消令牌。
"""

import json
import os
import re
import shutil
import threading
import uuid
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QProgressBar, QTableWidgetItem, QVBoxLayout,
)

from ok.core.script_packager import get_ok_import_folder
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.dialogs import confirm
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.table import Table
from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, rgba, theme
from ok.ui.qt.widget.CustomTab import CustomTab

from src.char.CustomCharLoader import (
    clear_team_char_cache, get_custom_team_root, normalize_team,
    read_team_manifest, team_code_state,
)

from .common import ChineseText, human_size, now_stamp, sha256_file
from .permissions import (
    ACTIONS_ROLE, PILL_TONE_ROLE as _PILL_TONE_ROLE, _ActionCellDelegate,
    _PillCellDelegate, _pill_palette, _table_mono_font, _tr,
    is_elevated, repair, scan_roots,
)

DEFAULT_DEST = str(Path.home() / "Documents" / "okww_character_code_backup")
IGNORED = shutil.ignore_patterns("__pycache__")

STATE_TEXT = {"import": "Imported code", "builtin": "Built-in code", "none": "Not imported"}
STATE_TONE = {"import": "info", "builtin": "neutral", "none": "neutral"}

_SNAPSHOT_NAME_RE = re.compile(r"^(?:pre-restore-)?(\d{4}-\d{2}-\d{2}_\d{4})(?:-(\d+))?$")
_STAMP_EXTRACT_RE = re.compile(r"(\d{4}-\d{2}-\d{2}_\d{4})(?:-(\d+))?")
_TEMP_PREFIXES = (".restore-tmp-", ".restore-old-")
_SHA256_CACHE = {}  # (path_str, size, mtime_ns) -> hex digest


def _cached_sha256(path: Path) -> str:
    st = os.stat(path)
    key = (str(path), st.st_size, st.st_mtime_ns)
    cached = _SHA256_CACHE.get(key)
    if cached is not None:
        return cached
    digest = sha256_file(path)
    if len(_SHA256_CACHE) >= 2000:
        _SHA256_CACHE.clear()
    _SHA256_CACHE[key] = digest
    return digest


def _is_safe_team_name(name: str) -> bool:
    if not name or name in (".", "..") or name.startswith(_TEMP_PREFIXES):
        return False
    if "/" in name or "\\" in name or ":" in name:
        return False
    return Path(name).name == name


def _unique_child_path(parent: Path, base_name: str) -> Path:
    target = parent / base_name
    suffix = 1
    while target.exists():
        suffix += 1
        target = parent / f"{base_name}-{suffix}"
    return target


def _pick_temp_path(parent: Path, prefix: str) -> Path:
    while True:
        candidate = parent / f"{prefix}{uuid.uuid4().hex[:8]}"
        if not candidate.exists():
            return candidate


def _folder_size_and_files(path: Path) -> tuple:
    total_size = 0
    file_count = 0
    try:
        for item in path.rglob("*"):
            try:
                if item.is_file() and "__pycache__" not in item.parts:
                    total_size += item.stat().st_size
                    file_count += 1
            except OSError:
                continue
    except OSError:
        pass
    return total_size, file_count


def _snapshot_sort_key(entry: dict) -> tuple:
    name = entry["name"]
    match = _STAMP_EXTRACT_RE.search(name)
    if match:
        stamp = match.group(1)
        seq = int(match.group(2) or 1)
    else:
        stamp = ""
        seq = 0
    return (stamp, seq, entry.get("mtime_ns", 0), name)


def _inspect_team_folder(folder: Path, state_text_map: dict) -> dict:
    entry = {
        "folder": folder,
        "name": folder.name,
        "author": "",
        "version": "",
        "mode_key": "none",
        "mode": state_text_map.get("none", STATE_TEXT["none"]),
        "files": 0,
        "size": 0,
        "readable": True,
    }
    try:
        files = [p for p in folder.iterdir() if p.is_file()]
    except OSError as error:
        entry["readable"] = False
        entry["author"] = str(error)
        return entry
    entry["files"] = len(files)
    try:
        entry["size"] = sum(p.stat().st_size for p in files)
    except OSError:
        entry["size"] = 0
    try:
        team = normalize_team(folder.name.split("__"))
        manifest = read_team_manifest(team)
        entry["author"] = str(manifest.get("author") or "")
        entry["version"] = str(manifest.get("version") or "")
        state_key = team_code_state(team)
        entry["mode_key"] = state_key if state_key in STATE_TEXT else "none"
        entry["mode"] = state_text_map.get(entry["mode_key"], STATE_TEXT[entry["mode_key"]])
    except Exception:
        entry["mode_key"] = "none"
        entry["mode"] = state_text_map.get("none", STATE_TEXT["none"])
    return entry


def scan_snapshots(dest_root: Path) -> list:
    """扫描备份目录下的时间戳快照目录（含 pre-restore-* 安全备份）。"""
    if not dest_root or not dest_root.is_dir():
        return []
    snapshots = []
    try:
        items = list(dest_root.iterdir())
    except OSError:
        return []

    for item in items:
        try:
            if not item.is_dir() or item.name.startswith(_TEMP_PREFIXES):
                continue
        except OSError:
            continue
        manifest_path = item / "manifest.json"
        has_manifest = manifest_path.is_file()
        is_named_snapshot = bool(_SNAPSHOT_NAME_RE.match(item.name))
        if not has_manifest and not is_named_snapshot:
            continue

        try:
            mtime_ns = item.stat().st_mtime_ns
        except OSError:
            mtime_ns = 0
        total_size, _file_count = _folder_size_and_files(item)
        subdirs = []
        try:
            subdirs = [
                p for p in item.iterdir()
                if p.is_dir() and p.name != "__pycache__" and _is_safe_team_name(p.name)
            ]
        except OSError:
            pass

        manifest = None
        manifest_error = ""
        if has_manifest:
            try:
                loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    manifest = loaded
                else:
                    manifest_error = "invalid manifest structure"
            except (OSError, ValueError) as error:
                manifest_error = str(error)

        if manifest is not None:
            raw_teams = [t for t in (manifest.get("teams") or []) if isinstance(t, dict)]
            mismatched = list(manifest.get("mismatched") or [])
            unreadable = list(manifest.get("unreadable") or [])
            verified_files = int(manifest.get("verified_files") or 0)
            missing_files = 0
            valid_team_names = []
            for team in raw_teams:
                tname = str(team.get("name") or "")
                if not _is_safe_team_name(tname):
                    missing_files += 1
                    continue
                tdir = item / tname
                if not tdir.is_dir():
                    missing_files += 1
                    continue
                valid_team_names.append(tname)
                files_map = team.get("files") or {}
                if isinstance(files_map, dict):
                    for rel in files_map:
                        rel_path = tdir / str(rel)
                        if not rel_path.is_file():
                            missing_files += 1

            team_count = len(raw_teams)
            restorable = bool(valid_team_names) and not manifest_error
            if mismatched or missing_files:
                status_key = "corrupt"
                status_text = _tr("校验异常", "Verify failed")
                status_tone = "danger"
            elif unreadable:
                status_key = "partial"
                status_text = _tr("部分完整", "Partial")
                status_tone = "warning"
            else:
                status_key = "verified"
                status_text = _tr("已校验", "Verified")
                status_tone = "success"
            created_at = str(manifest.get("created_at") or item.name)
            detail_parts = [
                f"{item}",
                _tr(f"校验文件：{verified_files}", f"Verified files: {verified_files}"),
            ]
            if unreadable:
                detail_parts.append(_tr(f"原不可读：{len(unreadable)}", f"Unreadable: {len(unreadable)}"))
            if mismatched:
                detail_parts.append(_tr(f"不一致：{len(mismatched)}", f"Mismatched: {len(mismatched)}"))
            if missing_files:
                detail_parts.append(_tr(f"缺失：{missing_files}", f"Missing: {missing_files}"))
            tooltip = "\n".join(detail_parts)
        elif has_manifest:
            team_count = len(subdirs)
            restorable = False
            status_key = "corrupt"
            status_text = _tr("清单损坏", "Bad manifest")
            status_tone = "danger"
            created_at = item.name
            tooltip = f"{item}\n{manifest_error}"
        else:
            team_count = len(subdirs)
            restorable = bool(subdirs)
            status_key = "unverified"
            status_text = _tr("未校验", "Unverified")
            status_tone = "neutral"
            created_at = item.name
            tooltip = f"{item}\n" + _tr("缺少 manifest.json，恢复时将直接复制目录。", "No manifest.json; restore copies directories directly.")

        snapshots.append({
            "path": item,
            "name": item.name,
            "created_at": created_at,
            "is_pre_restore": item.name.startswith("pre-restore-"),
            "team_count": team_count,
            "total_size": total_size,
            "status_key": status_key,
            "status_text": status_text,
            "status_tone": status_tone,
            "restorable": restorable,
            "tooltip": tooltip,
            "mtime_ns": mtime_ns,
        })

    snapshots.sort(key=_snapshot_sort_key, reverse=True)
    return snapshots


def _verify_snapshot_team_files(src_dir: Path, expected_files: dict | None) -> tuple:
    """校验快照中某支队伍的文件 SHA256；返回 (ok, error_list)。"""
    errors = []
    if expected_files is None:
        return True, errors
    base_resolved = src_dir.resolve()
    for rel, meta in expected_files.items():
        rel_text = str(rel)
        target = (src_dir / rel_text).resolve()
        try:
            target.relative_to(base_resolved)
        except ValueError:
            errors.append(f"{src_dir.name}/{rel_text}: unsafe path")
            continue
        if not target.is_file():
            errors.append(f"{src_dir.name}/{rel_text}: missing")
            continue
        expected_hash = (meta or {}).get("sha256") if isinstance(meta, dict) else None
        if expected_hash:
            try:
                actual_hash = sha256_file(target)
            except OSError as error:
                errors.append(f"{src_dir.name}/{rel_text}: {error}")
                continue
            if actual_hash != expected_hash:
                errors.append(f"{src_dir.name}/{rel_text}: sha256 mismatch")
    return not errors, errors


def _hash_tree(root: Path) -> dict:
    hashes = {}
    for file_path in root.rglob("*"):
        if not file_path.is_file() or "__pycache__" in file_path.parts:
            continue
        rel = file_path.relative_to(root).as_posix()
        hashes[rel] = sha256_file(file_path)
    return hashes


class BackupTab(ChineseText, CustomTab):
    """列出全部队伍，支持异步刷新、带进度与取消的备份、历史快照浏览与安全一键恢复。"""

    backup_done = Signal(object)
    restore_done = Signal(object)
    repair_progress = Signal(str)
    repair_done = Signal(int, object)
    _refresh_done = Signal(int, int, object)
    _snapshots_done = Signal(int, object)
    _job_progress = Signal(int, int, str)

    def __init__(self):
        super().__init__()
        self._rows = []
        self._denied = []
        self._snapshots = []
        self._refresh_gen = 0
        self._snap_gen = 0
        self._repairing = False
        self._backing_up = False
        self._restoring = False
        self._backup_dest_snapshot = None
        self._cancel_event: threading.Event | None = None

        self._dest_timer = QTimer(self)
        self._dest_timer.setSingleShot(True)
        self._dest_timer.setInterval(250)
        self._dest_timer.timeout.connect(self.refresh_snapshots)

        self.backup_done.connect(self._on_backup_done)
        self.restore_done.connect(self._on_restore_done)
        self.repair_progress.connect(self._on_repair_progress)
        self.repair_done.connect(self._on_repair_done)
        self._refresh_done.connect(self._on_refresh_done)
        self._snapshots_done.connect(self._on_snapshots_done)
        self._job_progress.connect(self._on_job_progress)
        self._build_ui()
        self.refresh()

    @property
    def name(self):
        return self.t("Team Backup")

    @property
    def icon(self):
        return icon("archive")

    # ---------------------------------------------------------------- UI

    def _build_ui(self):
        # ---------- 1. 备份目录与动作卡 ----------
        top_card = Card(self.view)
        top_layout = QVBoxLayout(top_card)
        top_layout.setContentsMargins(20, 16, 20, 16)
        top_layout.setSpacing(12)

        head_row = QHBoxLayout()
        head_row.setSpacing(8)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(Label(self.t("Backup settings"), "subtitle", top_card))
        title_box.addWidget(Label(
            self.t("Choose a backup destination and verify every file with SHA256."),
            "secondary", top_card, word_wrap=True))
        head_row.addLayout(title_box, 1)
        self.refresh_button = Button(self.t("Refresh"), icon="refresh", parent=top_card)
        self.refresh_button.clicked.connect(self.refresh)
        self.backup_button = Button(self.t("Backup now"), icon="archive", variant="primary", parent=top_card)
        self.backup_button.clicked.connect(self._backup)
        head_row.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignVCenter)
        head_row.addWidget(self.backup_button, 0, Qt.AlignmentFlag.AlignVCenter)
        top_layout.addLayout(head_row)

        dest_row = QHBoxLayout()
        dest_row.setSpacing(8)
        dest_row.addWidget(Label(self.t("Backup folder"), "strong", top_card))
        self.dest_edit = QLineEdit(str(DEFAULT_DEST), top_card)
        self.dest_edit.setStyleSheet(f"font-family: {MONO_FONT_FAMILY};")
        self.dest_edit.textChanged.connect(self._on_dest_changed)
        dest_row.addWidget(self.dest_edit, 1)
        browse = Button(self.t("Browse"), icon="folder", parent=top_card)
        browse.clicked.connect(self._browse)
        open_btn = Button(self.t("Open"), icon="link", parent=top_card)
        open_btn.clicked.connect(self._open_dest)
        dest_row.addWidget(browse)
        dest_row.addWidget(open_btn)
        top_layout.addLayout(dest_row)

        # 单一进度条 + 取消按钮（备份 / 恢复共用）
        self.progress_bar = QProgressBar(top_card)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        self.cancel_button = Button(_tr("取消", "Cancel"), icon="x", size="small", parent=top_card)
        self.cancel_button.clicked.connect(self._cancel_active_job)
        self.cancel_button.hide()

        progress_row = QHBoxLayout()
        progress_row.setSpacing(10)
        progress_row.addWidget(self.progress_bar, 1, Qt.AlignmentFlag.AlignVCenter)
        progress_row.addWidget(self.cancel_button, 0, Qt.AlignmentFlag.AlignVCenter)
        top_layout.addLayout(progress_row)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.summary_pill = Pill("", "neutral", top_card)
        self.status_label = Label("", "secondary", top_card, word_wrap=True)
        status_row.addWidget(self.summary_pill)
        status_row.addWidget(self.status_label, 1)
        top_layout.addLayout(status_row)
        self.add_widget(top_card)

        # ---------- 2. 不可读目录告警（置顶于表格上方，存在权限问题时立刻可见） ----------
        self._build_denied_card()

        # ---------- 3. 队伍清单卡（Kit Table，零 setCellWidget） ----------
        table_card = Card(self.view)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(18, 16, 18, 18)
        table_layout.setSpacing(12)

        t_head = QHBoxLayout()
        t_head.setSpacing(8)
        t_head.addWidget(Label(self.t("Teams"), "subtitle", table_card))
        self.team_count_chip = Label("0", "chip", table_card, tabular=True)
        t_head.addWidget(self.team_count_chip)
        t_head.addStretch(1)
        self.health_pill = Pill(self.t("Permissions healthy"), "success", table_card)
        self.health_pill.setToolTip(self.t("All custom team and plugin folders are readable."))
        t_head.addWidget(self.health_pill)
        table_layout.addLayout(t_head)

        self.table = Table(0, 7, table_card)
        self.table.setHorizontalHeaderLabels([
            self.t("Team"), self.t("Author"), self.t("Version"),
            self.t("Code mode"), self.t("Files"), self.t("Size"), self.t("Readable"),
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 140), (2, 86), (3, 108), (4, 68), (5, 92), (6, 104)):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(column, width)
        self.table.set_tabular_columns({4, 5})
        self.table.setMinimumHeight(240)
        self._pill_delegate = _PillCellDelegate(self.table)
        self.table.setItemDelegateForColumn(3, self._pill_delegate)
        self.table.setItemDelegateForColumn(6, self._pill_delegate)
        table_layout.addWidget(self.table, 1)
        self.add_widget(table_card, 1)

        # ---------- 4. 历史快照卡（Kit Table + 自绘动作按钮，零 setCellWidget） ----------
        self._build_snapshots_card()

    def _build_snapshots_card(self):
        snap_card = Card(self.view)
        snap_layout = QVBoxLayout(snap_card)
        snap_layout.setContentsMargins(18, 16, 18, 18)
        snap_layout.setSpacing(12)

        s_head = QHBoxLayout()
        s_head.setSpacing(8)
        s_head.addWidget(Label(_tr("历史快照", "History snapshots"), "subtitle", snap_card))
        self.snapshot_count_chip = Label("0", "chip", snap_card, tabular=True)
        s_head.addWidget(self.snapshot_count_chip)
        s_head.addStretch(1)
        s_head.addWidget(Label(
            _tr("恢复前会自动创建 pre-restore- 安全备份", "Creates a pre-restore- safety backup before restoring"),
            "caption", snap_card,
        ))
        snap_layout.addLayout(s_head)

        self.snapshots_table = Table(0, 5, snap_card)
        self.snapshots_table.setHorizontalHeaderLabels([
            _tr("快照时间", "Snapshot"),
            _tr("队伍数", "Teams"),
            _tr("总体积", "Size"),
            _tr("校验", "Verification"),
            _tr("操作", "Actions"),
        ])
        self.snapshots_table.setAlternatingRowColors(True)
        self.snapshots_table.setWordWrap(False)
        self.snapshots_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.snapshots_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.snapshots_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.snapshots_table.verticalHeader().setVisible(False)
        self.snapshots_table.verticalHeader().setDefaultSectionSize(42)
        self.snapshots_table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.snapshots_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 76), (2, 96), (3, 108), (4, 184)):
            self.snapshots_table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self.snapshots_table.setColumnWidth(column, width)
        self.snapshots_table.set_tabular_columns({0, 1, 2})
        self.snapshots_table.setMinimumHeight(148)
        self.snapshots_table.setMaximumHeight(280)

        self._snap_pill_delegate = _PillCellDelegate(self.snapshots_table)
        self._snap_action_delegate = _ActionCellDelegate(self.snapshots_table, column=4)
        self._snap_action_delegate.action_triggered.connect(self._on_snapshot_action)
        self.snapshots_table.setItemDelegateForColumn(3, self._snap_pill_delegate)
        self.snapshots_table.setItemDelegateForColumn(4, self._snap_action_delegate)
        snap_layout.addWidget(self.snapshots_table)

        self.snapshots_hint_label = Label("", "secondary", snap_card, word_wrap=True)
        self.snapshots_hint_label.hide()
        snap_layout.addWidget(self.snapshots_hint_label)
        self.add_widget(snap_card)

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
        self.repair_button = Button(self.t("Repair permissions"), icon="gear", variant="danger",
                                    size="small", parent=self.denied_card)
        self.repair_button.clicked.connect(self._repair_permissions)
        head.addWidget(self.repair_button)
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
        self.denied_table.setMaximumHeight(168)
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

    def _busy(self) -> bool:
        return bool(self._backing_up or self._restoring)

    def _set_job_ui(self, active: bool, *, total: int = 0, stage_text: str = ""):
        self.backup_button.setEnabled(not active)
        self.refresh_button.setEnabled(not active)
        if active:
            self.progress_bar.setRange(0, max(1, total) if total > 0 else 0)
            self.progress_bar.setValue(0)
            self.progress_bar.show()
            self.cancel_button.setEnabled(True)
            self.cancel_button.show()
            if stage_text:
                self.status_label.setText(stage_text)
        else:
            self.progress_bar.hide()
            self.cancel_button.hide()
        self._render_snapshots()

    def _cancel_active_job(self):
        event = self._cancel_event
        if event is None:
            return
        event.set()
        self.cancel_button.setEnabled(False)
        self.status_label.setText(_tr(
            "正在取消，等待当前队伍安全完成…",
            "Cancelling after the current team finishes safely...",
        ))

    def _on_job_progress(self, done: int, total: int, text: str):
        if not self._busy():
            return
        if total > 0:
            self.progress_bar.setRange(0, max(1, total))
            self.progress_bar.setValue(max(0, min(done, total)))
        else:
            self.progress_bar.setRange(0, 0)
        self.progress_bar.show()
        if text:
            self.status_label.setText(text)

    def _on_dest_changed(self):
        if self._busy():
            return
        self._dest_timer.start()

    def refresh(self):
        """异步扫描队伍目录、权限状态与历史快照（带代次号防竞态，不阻塞 UI 线程）。"""
        self._refresh_gen += 1
        self._snap_gen += 1
        gen = self._refresh_gen
        snap_gen = self._snap_gen

        root = Path(get_custom_team_root())
        plugin_root = Path(get_ok_import_folder())
        team_root_label = self.t("custom_teams")
        plugin_root_label = self.t("ok_import")
        state_text_map = {k: self.t(v) for k, v in STATE_TEXT.items()}
        dest_text = self.dest_edit.text().strip()

        def worker():
            rows = []
            try:
                if root.is_dir():
                    for folder in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
                        if not folder.is_dir() or folder.name.startswith(_TEMP_PREFIXES):
                            continue
                        rows.append(_inspect_team_folder(folder, state_text_map))
            except OSError:
                rows = []

            denied = scan_roots([
                (team_root_label, root),
                (plugin_root_label, plugin_root),
            ])
            snapshots = scan_snapshots(Path(dest_text)) if dest_text else []
            try:
                self._refresh_done.emit(gen, snap_gen, {
                    "rows": rows,
                    "denied": denied,
                    "snapshots": snapshots,
                    "dest": dest_text,
                })
            except RuntimeError:
                pass

        threading.Thread(target=worker, name="toolbox_backup_refresh", daemon=True).start()

    def refresh_snapshots(self):
        """仅异步刷新历史快照列表（切换备份目录时避免重扫队伍 ACL）。"""
        self._snap_gen += 1
        snap_gen = self._snap_gen
        dest_text = self.dest_edit.text().strip()

        def worker():
            snapshots = scan_snapshots(Path(dest_text)) if dest_text else []
            try:
                self._snapshots_done.emit(snap_gen, snapshots)
            except RuntimeError:
                pass

        threading.Thread(target=worker, name="toolbox_backup_snaps", daemon=True).start()

    def _on_refresh_done(self, gen: int, snap_gen: int, payload: object):
        if gen != self._refresh_gen or not isinstance(payload, dict):
            return
        self._rows = list(payload.get("rows") or [])
        self._denied = list(payload.get("denied") or [])
        self._render()
        self._render_denied()
        if snap_gen == self._snap_gen:
            self._snapshots = list(payload.get("snapshots") or [])
            self._render_snapshots()

    def _on_snapshots_done(self, snap_gen: int, snapshots: object):
        if snap_gen != self._snap_gen or not isinstance(snapshots, list):
            return
        self._snapshots = snapshots
        self._render_snapshots()

    def _render_denied(self):
        self.denied_table.setRowCount(len(self._denied))
        for row, entry in enumerate(self._denied):
            self.denied_table.setItem(row, 0, QTableWidgetItem(entry["path"].name))
            self.denied_table.setItem(row, 1, QTableWidgetItem(str(entry["root"])))
            self.denied_table.setItem(row, 2, QTableWidgetItem(str(entry["reason"])))
        if self._denied:
            team_root_label = self.t("custom_teams")
            team_denied = sum(1 for entry in self._denied if str(entry["root"]) == team_root_label)
            plugin_denied = len(self._denied) - team_denied
            self.denied_label.setText(self.t(
                "{count} folder(s) cannot be read by normal tools. Repair restores inherited "
                "permissions (takeown + icacls /reset).").format(count=len(self._denied)))
            self.health_pill.setText(self.t("{count} folder(s) unreadable").format(count=len(self._denied)))
            self.health_pill.setToolTip(
                self.t("Teams: {teams}, Plugins: {plugins} unreadable.").format(
                    teams=team_denied, plugins=plugin_denied))
            self.health_pill.set_tone("warning")
            self.denied_card.show()
        else:
            self.denied_label.setText(self.t("All folders are readable."))
            self.health_pill.setText(self.t("Permissions healthy"))
            self.health_pill.setToolTip(self.t("All custom team and plugin folders are readable."))
            self.health_pill.set_tone("success")
            self.denied_card.hide()
        self.repair_button.setEnabled(bool(self._denied) and not getattr(self, "_repairing", False))

    def _repair_permissions(self):
        if not self._denied:
            return
        if not is_elevated():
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
        self.repair_button.setEnabled(False)

        def worker():
            done, failed = 0, []
            for path in targets:
                self.repair_progress.emit(self.t("Repairing {name} ...").format(name=path.name))
                ok, detail = repair(path)
                if ok:
                    done += 1
                else:
                    failed.append(f"{path.name}: {detail}")
            self.repair_done.emit(done, failed)

        threading.Thread(target=worker, name="toolbox_repair_perms", daemon=True).start()

    def _on_repair_progress(self, text: str):
        self.repair_status.setText(text)

    def _on_repair_done(self, done: int, failed: list):
        self._repairing = False
        self.repair_status.setText(self.t("Repaired {done}, failed {failed}.").format(
            done=done, failed=len(failed)))
        self.refresh()
        show_toast(
            self.window(),
            failed[0] if failed else self.t("Repaired {count} folder(s).").format(count=done),
            title=self.t("Permissions"),
            tone="danger" if failed else "success",
        )

    def _inspect(self, folder: Path) -> dict:
        state_text_map = {k: self.t(v) for k, v in STATE_TEXT.items()}
        return _inspect_team_folder(folder, state_text_map)

    def _render(self):
        self.table.setRowCount(len(self._rows))
        mono_font = _table_mono_font(self.table.font())
        for row, entry in enumerate(self._rows):
            mode_key = entry.get("mode_key", "none")
            mode_text = entry["mode"] or self.t(STATE_TEXT["none"])
            read_text = self.t("OK") if entry["readable"] else self.t("Permission denied")
            read_tone = "success" if entry["readable"] else "danger"
            values = [
                entry["name"],
                entry["author"],
                entry["version"],
                mode_text,
                str(entry["files"]),
                human_size(entry["size"]),
                read_text,
            ]
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if text:
                    item.setToolTip(text)
                if column == 3:
                    item.setData(_PILL_TONE_ROLE, STATE_TONE.get(mode_key, "neutral"))
                elif column == 6:
                    item.setData(_PILL_TONE_ROLE, read_tone)
                if column in (4, 5):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    item.setFont(mono_font)
                if not entry["readable"]:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(row, column, item)

        self.team_count_chip.setText(str(len(self._rows)))
        denied = sum(1 for entry in self._rows if not entry["readable"])
        if self._rows:
            text = self.t("Team folder: {total} teams, {denied} unreadable").format(
                total=len(self._rows), denied=denied)
            self.summary_pill.setText(text)
            self.summary_pill.set_tone("warning" if denied else "neutral")
        else:
            self.summary_pill.setText(self.t("No custom team found."))
            self.summary_pill.set_tone("neutral")

    def _render_snapshots(self):
        busy = self._busy()
        self.snapshots_table.setRowCount(len(self._snapshots))
        mono_font = _table_mono_font(self.snapshots_table.font())
        for row, entry in enumerate(self._snapshots):
            display_name = entry["name"]
            if entry.get("is_pre_restore"):
                display_name = f"{display_name}  " + _tr("[恢复前]", "[safety]")
            name_item = QTableWidgetItem(display_name)
            name_item.setFont(mono_font)
            name_item.setToolTip(str(entry.get("tooltip") or entry["name"]))
            self.snapshots_table.setItem(row, 0, name_item)

            teams_item = QTableWidgetItem(str(entry["team_count"]))
            teams_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            teams_item.setFont(mono_font)
            self.snapshots_table.setItem(row, 1, teams_item)

            size_item = QTableWidgetItem(human_size(entry["total_size"]))
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            size_item.setFont(mono_font)
            self.snapshots_table.setItem(row, 2, size_item)

            status_item = QTableWidgetItem(str(entry["status_text"]))
            status_item.setData(_PILL_TONE_ROLE, entry["status_tone"])
            status_item.setToolTip(str(entry.get("tooltip") or ""))
            self.snapshots_table.setItem(row, 3, status_item)

            action_item = QTableWidgetItem("")
            action_item.setData(ACTIONS_ROLE, [
                {
                    "key": "open",
                    "text": self.t("Open"),
                    "variant": "secondary",
                    "enabled": True,
                },
                {
                    "key": "restore",
                    "text": _tr("恢复此快照", "Restore"),
                    "variant": "danger",
                    "enabled": bool(entry.get("restorable")) and not busy,
                },
            ])
            self.snapshots_table.setItem(row, 4, action_item)

        self.snapshot_count_chip.setText(str(len(self._snapshots)))
        if self._snapshots:
            self.snapshots_hint_label.hide()
        else:
            self.snapshots_hint_label.setText(_tr(
                "当前备份目录下暂无历史快照。点击「立即备份」生成首个快照。",
                "No snapshots found in this folder. Click Backup now to create your first snapshot.",
            ))
            self.snapshots_hint_label.show()

    # --------------------------------------------------------- actions

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self.window(), self.t("Select backup folder"),
                                                  self.dest_edit.text().strip())
        if folder:
            self.dest_edit.setText(folder)
            self._dest_timer.stop()
            self.refresh_snapshots()

    def _open_dest(self):
        raw = self.dest_edit.text().strip()
        if not raw:
            show_toast(self.window(), self.t("Please choose a backup folder first."),
                       title=self.t("Team Backup"), tone="warning")
            return
        path = Path(raw)
        try:
            if not path.exists():
                path.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            show_toast(self.window(), str(error), title=self.t("Team Backup"), tone="danger")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _on_snapshot_action(self, row: int, key: str):
        if row < 0 or row >= len(self._snapshots):
            return
        entry = self._snapshots[row]
        if key == "open":
            path = Path(entry["path"])
            if not path.is_dir():
                show_toast(self.window(), _tr("快照目录已不存在。", "Snapshot folder no longer exists."),
                           title=self.t("Team Backup"), tone="warning")
                self.refresh_snapshots()
                return
            opened = QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            if not opened:
                show_toast(self.window(), _tr(f"无法打开目录：{path}", f"Failed to open folder: {path}"),
                           title=self.t("Team Backup"), tone="danger")
        elif key == "restore":
            self._restore_snapshot(entry)

    def _source_signature(self, rows=None) -> dict:
        """{队伍名: {相对路径: sha256}}，用于判断"和上次是否一样"。"""
        signature = {}
        for entry in (self._rows if rows is None else rows):
            if not entry["readable"]:
                continue
            files = {}
            for source_file in entry["folder"].rglob("*"):
                if not source_file.is_file() or "__pycache__" in source_file.parts:
                    continue
                try:
                    files[source_file.relative_to(entry["folder"]).as_posix()] = _cached_sha256(source_file)
                except OSError:
                    continue
            signature[entry["name"]] = files
        return signature

    def _latest_manifest(self, dest_root: Path):
        batches = []
        try:
            for item in dest_root.iterdir():
                if (
                    item.is_dir()
                    and not item.name.startswith("pre-restore-")
                    and not item.name.startswith(_TEMP_PREFIXES)
                    and (item / "manifest.json").is_file()
                ):
                    batches.append(item)
        except OSError:
            return None
        if not batches:
            return None
        latest = max(batches, key=lambda p: p.name)
        try:
            data = json.loads((latest / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return latest, data if isinstance(data, dict) else None

    @staticmethod
    def _same_as_previous(signature, denied_names, previous) -> bool:
        if not isinstance(previous, dict):
            return False
        previous_teams = {
            str(team.get("name")): team.get("files") or {}
            for team in previous.get("teams") or []
            if isinstance(team, dict)
        }
        if set(previous_teams) != set(signature):
            return False
        if sorted(str(name) for name in previous.get("unreadable") or []) != denied_names:
            return False
        for name, files in signature.items():
            old_files = previous_teams.get(name) or {}
            if set(old_files) != set(files):
                return False
            for relative, digest in files.items():
                if (old_files.get(relative) or {}).get("sha256") != digest:
                    return False
        return True

    def _backup(self):
        if self._busy():
            return
        dest_text = self.dest_edit.text().strip()
        if not dest_text:
            show_toast(self.window(), self.t("Backup folder is empty."), tone="danger")
            return
        dest_root = Path(dest_text)
        try:
            dest_root.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            show_toast(self.window(), str(error), tone="danger")
            return

        rows_snapshot = [dict(entry) for entry in self._rows]
        source_root = str(get_custom_team_root())
        self._backup_dest_snapshot = dest_text
        self._backing_up = True
        cancel_event = threading.Event()
        self._cancel_event = cancel_event
        self._set_job_ui(True, total=max(1, len(rows_snapshot)), stage_text=self.t("Verifying and backing up..."))

        def worker():
            target = None
            try:
                total = max(1, len(rows_snapshot))
                self._job_progress.emit(0, total, _tr("正在计算源目录校验和…", "Calculating source checksums..."))
                signature = self._source_signature(rows_snapshot)
                if cancel_event.is_set():
                    self.backup_done.emit(("cancelled", 0))
                    return
                denied_names = sorted(entry["name"] for entry in rows_snapshot if not entry["readable"])

                # 内容与上一批完全一致时不再新建目录：备份是"快照"，重复的快照没有信息量。
                previous = self._latest_manifest(dest_root)
                if previous is not None:
                    previous_dir, previous_manifest = previous
                    if self._same_as_previous(signature, denied_names, previous_manifest):
                        self.backup_done.emit(("skipped", previous_dir.name))
                        return

                target = _unique_child_path(dest_root, now_stamp())
                target.mkdir(parents=True, exist_ok=False)
                manifest = {
                    "created_at": target.name,
                    "source": source_root,
                    "teams": [],
                    "unreadable": [],
                }
                copied = 0
                verified = 0
                mismatched = []
                for idx, entry in enumerate(rows_snapshot, 1):
                    # 仅在队伍边界响应取消，避免中途中断破坏正在写入的单支目录。
                    if cancel_event.is_set():
                        shutil.rmtree(target, ignore_errors=True)
                        self.backup_done.emit(("cancelled", copied))
                        return
                    self._job_progress.emit(
                        idx - 1, total,
                        _tr(f"正在备份 {entry['name']} ({idx}/{len(rows_snapshot)})…",
                            f"Backing up {entry['name']} ({idx}/{len(rows_snapshot)})..."),
                    )
                    folder = entry["folder"]
                    if not entry["readable"]:
                        manifest["unreadable"].append(entry["name"])
                        continue
                    destination = target / entry["name"]
                    try:
                        shutil.copytree(folder, destination, ignore=IGNORED)
                    except OSError as error:
                        manifest["unreadable"].append(f"{entry['name']}: {error}")
                        shutil.rmtree(destination, ignore_errors=True)
                        continue
                    records = {}
                    for relative_text, source_hash in signature.get(entry["name"], {}).items():
                        copy_file = destination / relative_text
                        if not copy_file.is_file():
                            mismatched.append(f"{entry['name']}/{relative_text}")
                            continue
                        try:
                            copy_hash = sha256_file(copy_file)
                        except OSError as error:
                            mismatched.append(f"{entry['name']}/{relative_text}: {error}")
                            continue
                        records[relative_text] = {"size": copy_file.stat().st_size, "sha256": copy_hash}
                        if source_hash == copy_hash:
                            verified += 1
                        else:
                            mismatched.append(f"{entry['name']}/{relative_text}")
                    manifest["teams"].append({
                        "name": entry["name"],
                        "author": entry["author"],
                        "version": entry["version"],
                        "code_mode": entry["mode"],
                        "files": records,
                    })
                    copied += 1
                    self._job_progress.emit(
                        idx, total,
                        _tr(f"已完成 {entry['name']} ({idx}/{len(rows_snapshot)})",
                            f"Verified {entry['name']} ({idx}/{len(rows_snapshot)})"),
                    )

                if cancel_event.is_set():
                    shutil.rmtree(target, ignore_errors=True)
                    self.backup_done.emit(("cancelled", copied))
                    return

                manifest["verified_files"] = verified
                manifest["mismatched"] = mismatched
                (target / "manifest.json").write_text(
                    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
                self.backup_done.emit(("done", target, copied, verified, mismatched, manifest))
            except Exception as error:
                if target is not None and target.exists() and not (target / "manifest.json").is_file():
                    shutil.rmtree(target, ignore_errors=True)
                self.backup_done.emit(("error", str(error)))

        threading.Thread(target=worker, name="toolbox_backup", daemon=True).start()

    def _on_backup_done(self, payload):
        self._backing_up = False
        self._cancel_event = None
        started_dest = self._backup_dest_snapshot
        self._backup_dest_snapshot = None
        self._set_job_ui(False)
        kind = payload[0]
        if kind == "error":
            self.status_label.setText(payload[1])
            self.logger.warning(f"backup failed: {payload[1]}")
            show_toast(self.window(), payload[1], title=self.t("Backup"), tone="danger")
            return
        if kind == "cancelled":
            msg = _tr(
                f"备份已取消（未写入不完整快照，已跳过剩余队伍）。",
                "Backup cancelled (incomplete snapshot cleaned up).",
            )
            self.status_label.setText(msg)
            self.logger.info(msg)
            show_toast(self.window(), msg, title=self.t("Backup"), tone="warning")
            return
        if kind == "skipped":
            message = self.t("Identical to {stamp}, skipped.").format(stamp=payload[1])
            self.status_label.setText(message)
            show_toast(self.window(), message, title=self.t("Backup"), tone="neutral")
            return
        _, target, copied, verified, mismatched, manifest = payload
        self._render_backup_summary(
            target, copied, verified, mismatched, manifest,
            update_dest=(started_dest is not None and self.dest_edit.text().strip() == started_dest),
        )
        self.logger.info(f"backup done: {target.name}, teams={copied}, verified={verified}, mismatched={len(mismatched)}")
        self.refresh_snapshots()
        show_toast(
            self.window(),
            self.t("Backed up {teams} teams, {files} files verified.").format(
                teams=copied, files=verified),
            title=self.t("Backup done"),
            tone="danger" if mismatched else "success",
        )

    def _render_backup_summary(self, target, copied, verified, mismatched, manifest, *, update_dest: bool = True):
        parts = [self.t("{count} teams").format(count=copied),
                 self.t("{count} files verified").format(count=verified)]
        if manifest["unreadable"]:
            parts.append(self.t("{count} unreadable").format(count=len(manifest["unreadable"])))
        if mismatched:
            parts.append(self.t("{count} mismatched").format(count=len(mismatched)))
        self.summary_pill.setText(" · ".join(parts))
        self.summary_pill.set_tone("danger" if mismatched else "success")
        self.status_label.setText(target.name)
        if update_dest:
            self.dest_edit.setText(str(target.parent))

    # --------------------------------------------------------- restore

    def _restore_snapshot(self, entry: dict):
        if self._busy():
            return
        snapshot_path = Path(entry["path"])
        if not snapshot_path.is_dir():
            show_toast(self.window(), _tr("快照目录不存在。", "Snapshot folder does not exist."),
                       title=self.t("Team Backup"), tone="danger")
            self.refresh_snapshots()
            return

        snap_name = snapshot_path.name
        team_count = int(entry.get("team_count") or 0)
        message = _tr(
            f"确定从快照「{snap_name}」（{team_count} 支队伍）恢复吗？\n\n"
            f"恢复前系统会自动在当前备份目录创建 pre-restore-... 安全备份，再逐支安全替换快照中包含的队伍目录。",
            f"Restore from snapshot '{snap_name}' ({team_count} teams)?\n\n"
            f"A pre-restore-... safety backup will be created automatically before safely replacing matching team folders.",
        )
        if not confirm(
            self.window(),
            _tr("恢复快照", "Restore snapshot"),
            message,
            ok_text=_tr("恢复此快照", "Restore"),
            danger=True,
        ):
            return

        live_root = Path(get_custom_team_root())
        safety_parent = snapshot_path.parent
        self._restoring = True
        cancel_event = threading.Event()
        self._cancel_event = cancel_event
        self._set_job_ui(True, total=max(1, team_count + 1), stage_text=_tr("正在校验快照…", "Verifying snapshot..."))

        def worker():
            pre_dir = None
            try:
                manifest_path = snapshot_path / "manifest.json"
                teams_to_restore = []  # [(team_name, src_dir, expected_files_or_None)]
                if manifest_path.is_file():
                    try:
                        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                        if not isinstance(manifest, dict):
                            raise ValueError("manifest.json must be an object")
                    except (OSError, ValueError) as error:
                        self.restore_done.emit(("error", None, [], [], [str(error)], snap_name))
                        return
                    for team in manifest.get("teams") or []:
                        if not isinstance(team, dict):
                            continue
                        tname = str(team.get("name") or "")
                        if not _is_safe_team_name(tname):
                            self.restore_done.emit(("error", None, [], [], [f"Unsafe team name: {tname}"], snap_name))
                            return
                        src_dir = snapshot_path / tname
                        if not src_dir.is_dir():
                            self.restore_done.emit(("error", None, [], [], [f"Missing team folder: {tname}"], snap_name))
                            return
                        files_meta = team.get("files")
                        expected = files_meta if isinstance(files_meta, dict) else None
                        teams_to_restore.append((tname, src_dir, expected))
                else:
                    for item in sorted(snapshot_path.iterdir(), key=lambda p: p.name.casefold()):
                        if item.is_dir() and item.name != "__pycache__" and _is_safe_team_name(item.name):
                            teams_to_restore.append((item.name, item, None))

                if not teams_to_restore:
                    self.restore_done.emit(("error", None, [], [], [_tr("快照中没有可恢复的队伍目录。", "No restorable team folders in snapshot.")], snap_name))
                    return

                # 1. 恢复前校验快照完整性，不满足时绝不触碰线上目录
                verify_errors = []
                for tname, src_dir, expected in teams_to_restore:
                    if cancel_event.is_set():
                        self.restore_done.emit(("cancelled_pre", None, [], [t[0] for t in teams_to_restore], [], snap_name))
                        return
                    ok, errs = _verify_snapshot_team_files(src_dir, expected)
                    if not ok:
                        verify_errors.extend(errs)
                if verify_errors:
                    self.restore_done.emit(("error", None, [], [], verify_errors[:8], snap_name))
                    return

                # 2. 先自动创建 pre-restore- 安全备份（使用 mkdir 继承 ACL）
                live_teams = []
                if live_root.is_dir():
                    for item in sorted(live_root.iterdir(), key=lambda p: p.name.casefold()):
                        if item.is_dir() and not item.name.startswith(_TEMP_PREFIXES) and _is_safe_team_name(item.name):
                            live_teams.append(item)

                total_steps = max(1, len(live_teams) + len(teams_to_restore))
                step = 0
                pre_dir = _unique_child_path(safety_parent, f"pre-restore-{now_stamp()}")
                pre_dir.mkdir(parents=True, exist_ok=False)
                pre_manifest = {
                    "created_at": pre_dir.name,
                    "kind": "pre-restore",
                    "restored_from": snap_name,
                    "source": str(live_root),
                    "teams": [],
                    "unreadable": [],
                }
                pre_verified = 0
                for idx, folder in enumerate(live_teams, 1):
                    if cancel_event.is_set():
                        shutil.rmtree(pre_dir, ignore_errors=True)
                        self.restore_done.emit(("cancelled_pre", None, [], [t[0] for t in teams_to_restore], [], snap_name))
                        return
                    self._job_progress.emit(
                        step, total_steps,
                        _tr(f"正在创建恢复前安全备份 {folder.name} ({idx}/{len(live_teams)})…",
                            f"Creating pre-restore backup {folder.name} ({idx}/{len(live_teams)})..."),
                    )
                    step += 1
                    dest_folder = pre_dir / folder.name
                    try:
                        source_hashes = _hash_tree(folder)
                        shutil.copytree(folder, dest_folder, ignore=IGNORED)
                        records = {}
                        for rel, s_hash in source_hashes.items():
                            cfile = dest_folder / rel
                            if not cfile.is_file():
                                raise OSError(f"missing copied file: {rel}")
                            c_hash = sha256_file(cfile)
                            if c_hash != s_hash:
                                raise OSError(f"checksum mismatch: {rel}")
                            records[rel] = {"size": cfile.stat().st_size, "sha256": c_hash}
                            pre_verified += 1
                        pre_manifest["teams"].append({
                            "name": folder.name,
                            "author": "",
                            "version": "",
                            "code_mode": "",
                            "files": records,
                        })
                    except OSError as error:
                        shutil.rmtree(pre_dir, ignore_errors=True)
                        self.restore_done.emit(("error", None, [], [], [
                            _tr(f"创建安全备份失败（已中止恢复）：{folder.name}: {error}",
                                f"Pre-restore backup failed (restore aborted): {folder.name}: {error}")
                        ], snap_name))
                        return

                pre_manifest["verified_files"] = pre_verified
                pre_manifest["mismatched"] = []
                (pre_dir / "manifest.json").write_text(
                    json.dumps(pre_manifest, ensure_ascii=False, indent=2), encoding="utf-8",
                )

                if cancel_event.is_set():
                    self.restore_done.emit(("cancelled_after_pre", pre_dir, [], [t[0] for t in teams_to_restore], [], snap_name))
                    return

                # 3. 逐支队伍安全暂存 + 校验 + 原子替换（取消只在队伍边界生效）
                live_root.mkdir(parents=True, exist_ok=True)
                restored = []
                skipped = []
                failed = []
                for idx, (tname, src_dir, expected) in enumerate(teams_to_restore, 1):
                    if cancel_event.is_set():
                        skipped.extend(t[0] for t in teams_to_restore[idx - 1:])
                        break
                    self._job_progress.emit(
                        step, total_steps,
                        _tr(f"正在恢复 {tname} ({idx}/{len(teams_to_restore)})…",
                            f"Restoring {tname} ({idx}/{len(teams_to_restore)})..."),
                    )
                    step += 1
                    staging = _pick_temp_path(live_root, ".restore-tmp-")
                    old_dir = None
                    live_dir = live_root / tname
                    try:
                        shutil.copytree(src_dir, staging, ignore=IGNORED)
                        if expected is not None:
                            ok, errs = _verify_snapshot_team_files(staging, expected)
                            if not ok:
                                raise OSError("; ".join(errs[:3]))
                        else:
                            if _hash_tree(src_dir) != _hash_tree(staging):
                                raise OSError("staged copy checksum mismatch")

                        if live_dir.exists():
                            old_dir = _pick_temp_path(live_root, ".restore-old-")
                            os.rename(live_dir, old_dir)
                            try:
                                os.rename(staging, live_dir)
                            except OSError:
                                os.rename(old_dir, live_dir)
                                raise
                            shutil.rmtree(old_dir, ignore_errors=True)
                        else:
                            os.rename(staging, live_dir)

                        restored.append(tname)
                        try:
                            clear_team_char_cache(normalize_team(tname.split("__")))
                        except Exception:
                            pass
                    except OSError as error:
                        if staging.exists():
                            shutil.rmtree(staging, ignore_errors=True)
                        failed.append(f"{tname}: {error}")

                self._job_progress.emit(total_steps, total_steps, _tr("恢复处理完成", "Restore finished"))
                status_kind = "cancelled" if skipped else "done"
                self.restore_done.emit((status_kind, pre_dir, restored, skipped, failed, snap_name))
            except Exception as error:
                if pre_dir is not None and pre_dir.exists() and not (pre_dir / "manifest.json").is_file():
                    shutil.rmtree(pre_dir, ignore_errors=True)
                self.restore_done.emit(("error", pre_dir, [], [], [str(error)], snap_name))

        threading.Thread(target=worker, name="toolbox_restore", daemon=True).start()

    def _on_restore_done(self, payload):
        self._restoring = False
        self._cancel_event = None
        self._set_job_ui(False)
        kind, pre_dir, restored, skipped, failed, snap_name = payload
        pre_name = pre_dir.name if isinstance(pre_dir, Path) else ""

        if kind == "error":
            detail = "; ".join(failed) if failed else _tr("恢复失败", "Restore failed")
            self.status_label.setText(detail)
            self.summary_pill.setText(_tr("恢复失败", "Restore failed"))
            self.summary_pill.set_tone("danger")
            self.logger.warning(f"restore failed ({snap_name}): {detail}")
            show_toast(self.window(), detail, title=_tr("恢复快照", "Restore snapshot"), tone="danger")
            self.refresh()
            return

        if kind == "cancelled_pre":
            msg = _tr(f"已取消恢复「{snap_name}」，未改动任何队伍目录。",
                      f"Cancelled restore of '{snap_name}'; no team folders changed.")
            self.status_label.setText(msg)
            self.logger.info(msg)
            show_toast(self.window(), msg, title=_tr("恢复快照", "Restore snapshot"), tone="warning")
            self.refresh()
            return

        if kind == "cancelled_after_pre":
            msg = _tr(
                f"已取消恢复「{snap_name}」，未改动任何队伍目录（已保留安全备份 {pre_name}）。",
                f"Cancelled restore of '{snap_name}'; no team folders changed (safety backup {pre_name} kept).",
            )
            self.status_label.setText(msg)
            self.logger.info(msg)
            show_toast(self.window(), msg, title=_tr("恢复快照", "Restore snapshot"), tone="warning")
            self.refresh()
            return

        parts = [_tr(f"已恢复 {len(restored)} 支", f"{len(restored)} restored")]
        if skipped:
            parts.append(_tr(f"已取消 {len(skipped)} 支", f"{len(skipped)} skipped"))
        if failed:
            parts.append(_tr(f"失败 {len(failed)} 支", f"{len(failed)} failed"))
        summary = " · ".join(parts)
        self.summary_pill.setText(summary)
        self.summary_pill.set_tone("danger" if failed else ("warning" if skipped else "success"))

        detail = _tr(
            f"快照 {snap_name}：{summary}（安全备份：{pre_name}）",
            f"Snapshot {snap_name}: {summary} (safety backup: {pre_name})",
        )
        if failed:
            detail += " | " + failed[0]
        self.status_label.setText(detail)
        self.logger.info(detail)
        self.refresh()
        show_toast(
            self.window(),
            detail,
            title=_tr("恢复快照", "Restore snapshot"),
            tone="danger" if failed else ("warning" if skipped else "success"),
        )
