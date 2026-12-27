"""队伍备份中心：把 configs/custom_teams 下的队伍整包备份并逐文件校验。

只读源目录、只写用户指定的备份目录，不改动任何队伍数据。
"""

import json
import os
import shutil
import threading
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ok.core.script_packager import get_ok_import_folder
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card
from ok.ui.qt.kit.dialogs import confirm
from ok.ui.qt.kit.feedback import Pill, show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.table import Table
from ok.ui.qt.kit.theme import MONO_FONT_FAMILY, theme
from ok.ui.qt.widget.CustomTab import CustomTab

from src.char.CustomCharLoader import (
    get_custom_team_root, normalize_team, read_team_manifest, team_code_state,
)

from .common import ChineseText, human_size, now_stamp, sha256_file
from .permissions import is_elevated, repair, scan_roots

DEFAULT_DEST = str(Path.home() / "Documents" / "okww_character_code_backup")
IGNORED = shutil.ignore_patterns("__pycache__")

STATE_TEXT = {"import": "导入代码", "builtin": "内置代码", "none": "未导入"}
STATE_TONE = {"import": "accent", "builtin": "neutral", "none": "neutral"}


def _pill_cell(text: str, tone: str) -> QWidget:
    """居中胶囊控件，背景完全透明以便 Kit Table 保留悬停与隔行底色。"""
    holder = QWidget()
    holder.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(6, 0, 6, 0)
    layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(Pill(text, tone, holder))
    return holder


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


class BackupTab(ChineseText, CustomTab):
    """列出全部队伍，支持一键备份到指定目录，并对每个文件做 SHA256 校验。"""

    backup_done = Signal(object)
    repair_progress = Signal(str)
    repair_done = Signal(int, object)

    def __init__(self):
        super().__init__()
        self._rows = []
        self._denied = []
        self._repairing = False
        self._backing_up = False
        self.backup_done.connect(self._on_backup_done)
        self.repair_progress.connect(self._on_repair_progress)
        self.repair_done.connect(self._on_repair_done)
        self._build_ui()
        self.refresh()

    @property
    def name(self):
        return self.t("Team Backup")

    @property
    def icon(self):
        return icon("export")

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
        self.backup_button = Button(self.t("Backup now"), icon="download", variant="primary", parent=top_card)
        self.backup_button.clicked.connect(self._backup)
        head_row.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignVCenter)
        head_row.addWidget(self.backup_button, 0, Qt.AlignmentFlag.AlignVCenter)
        top_layout.addLayout(head_row)

        dest_row = QHBoxLayout()
        dest_row.setSpacing(8)
        dest_row.addWidget(Label(self.t("Backup folder"), "strong", top_card))
        self.dest_edit = QLineEdit(str(DEFAULT_DEST), top_card)
        self.dest_edit.setStyleSheet(f"font-family: {MONO_FONT_FAMILY};")
        dest_row.addWidget(self.dest_edit, 1)
        browse = Button(self.t("Browse"), icon="folder", parent=top_card)
        browse.clicked.connect(self._browse)
        open_btn = Button(self.t("Open"), icon="link", parent=top_card)
        open_btn.clicked.connect(self._open_dest)
        dest_row.addWidget(browse)
        dest_row.addWidget(open_btn)
        top_layout.addLayout(dest_row)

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

        # ---------- 3. 队伍清单卡（Kit Table） ----------
        table_card = Card(self.view)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(18, 16, 18, 18)
        table_layout.setSpacing(12)

        t_head = QHBoxLayout()
        t_head.setSpacing(8)
        t_head.addWidget(Label(self.t("Teams"), "subtitle", table_card))
        self.team_count_chip = Label("0", "chip", table_card)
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
        self.table.setMinimumHeight(280)
        table_layout.addWidget(self.table, 1)
        self.add_widget(table_card, 1)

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
        self._warn_icon.setPixmap(icon("alert", "warning").pixmap(QSize(18, 18), self.devicePixelRatioF()))

    # ------------------------------------------------------------ data

    def refresh(self):
        self._rows = []
        root = get_custom_team_root()
        if root.exists():
            for folder in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
                if not folder.is_dir():
                    continue
                self._rows.append(self._inspect(folder))
        self._denied = scan_roots([
            (self.t("custom_teams"), root),
            # 插件目录由宿主决定（get_ok_import_folder 按 cwd 解析），
            # 不能用 __file__ 推：本文件已经从 ok_import/ 搬进 src/plugins/。
            (self.t("ok_import"), Path(get_ok_import_folder())),
        ])
        self._render()
        self._render_denied()

    def _render_denied(self):
        self.denied_table.setRowCount(len(self._denied))
        for row, entry in enumerate(self._denied):
            self.denied_table.setItem(row, 0, QTableWidgetItem(entry["path"].name))
            self.denied_table.setItem(row, 1, QTableWidgetItem(str(entry["root"])))
            self.denied_table.setItem(row, 2, QTableWidgetItem(str(entry["reason"])))
        if self._denied:
            self.denied_label.setText(self.t(
                "{count} folder(s) cannot be read by normal tools. Repair restores inherited "
                "permissions (takeown + icacls /reset).").format(count=len(self._denied)))
            self.health_pill.setText(self.t("{count} unreadable").format(count=len(self._denied)))
            self.health_pill.set_tone("warning")
            self.denied_card.show()
        else:
            self.denied_label.setText(self.t("All folders are readable."))
            self.health_pill.setText(self.t("Permissions healthy"))
            self.health_pill.set_tone("success")
            self.denied_card.hide()
        self.repair_button.setEnabled(bool(self._denied) and not getattr(self, "_repairing", False))

    def _repair_permissions(self):
        if not self._denied:
            return
        if not is_elevated():
            # 改 ACL 需要管理员权限；应用本身通常是提权运行的，走到这里说明是普通启动。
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
        entry = {
            "folder": folder,
            "name": folder.name,
            "author": "",
            "version": "",
            "mode_key": "none",
            "mode": "",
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
            entry["mode"] = STATE_TEXT.get(state_key, "")
        except Exception:
            entry["mode_key"] = "none"
            entry["mode"] = ""
        return entry

    def _render(self):
        self.table.setRowCount(len(self._rows))
        mono_font = QFont("Cascadia Mono")
        mono_font.setStyleHint(QFont.StyleHint.Monospace)
        for row, entry in enumerate(self._rows):
            values = [
                entry["name"],
                entry["author"],
                entry["version"],
                "",
                str(entry["files"]),
                human_size(entry["size"]),
                "",
            ]
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if text:
                    item.setToolTip(text)
                if column in (4, 5):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    item.setFont(mono_font)
                if not entry["readable"]:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(row, column, item)

            mode_key = entry.get("mode_key", "none")
            mode_text = entry["mode"] or STATE_TEXT["none"]
            self.table.setCellWidget(row, 3, _pill_cell(mode_text, STATE_TONE.get(mode_key, "neutral")))

            read_text = self.t("OK") if entry["readable"] else self.t("Permission denied")
            read_tone = "success" if entry["readable"] else "danger"
            self.table.setCellWidget(row, 6, _pill_cell(read_text, read_tone))

        self.team_count_chip.setText(str(len(self._rows)))
        denied = sum(1 for entry in self._rows if not entry["readable"])
        if self._rows:
            text = self.t("{total} teams, {denied} unreadable").format(
                total=len(self._rows), denied=denied)
            self.summary_pill.setText(text)
            self.summary_pill.set_tone("warning" if denied else "neutral")
        else:
            self.summary_pill.setText(self.t("No custom team found."))
            self.summary_pill.set_tone("neutral")

    # --------------------------------------------------------- actions

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self.window(), self.t("Select backup folder"),
                                                  self.dest_edit.text().strip())
        if folder:
            self.dest_edit.setText(folder)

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
                if item.is_dir() and (item / "manifest.json").is_file():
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
        if self._backing_up:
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
        self._backing_up = True
        self.backup_button.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.status_label.setText(self.t("Verifying and backing up..."))

        def worker():
            try:
                signature = self._source_signature(rows_snapshot)
                denied_names = sorted(entry["name"] for entry in rows_snapshot if not entry["readable"])

                # 内容与上一批完全一致时不再新建目录：备份是"快照"，重复的快照没有信息量。
                previous = self._latest_manifest(dest_root)
                if previous is not None:
                    previous_dir, previous_manifest = previous
                    if self._same_as_previous(signature, denied_names, previous_manifest):
                        self.backup_done.emit(("skipped", previous_dir.name))
                        return

                stamp = now_stamp()
                target = dest_root / stamp
                # 同一分钟内连点两次会撞名，加序号而不是覆盖已有批次。
                suffix = 1
                while target.exists():
                    suffix += 1
                    target = dest_root / f"{stamp}-{suffix}"
                target.mkdir(parents=True, exist_ok=False)
                manifest = {
                    "created_at": target.name,
                    "source": str(get_custom_team_root()),
                    "teams": [],
                    "unreadable": [],
                }
                copied = 0
                verified = 0
                mismatched = []
                for entry in rows_snapshot:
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

                manifest["verified_files"] = verified
                manifest["mismatched"] = mismatched
                (target / "manifest.json").write_text(
                    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
                self.backup_done.emit(("done", target, copied, verified, mismatched, manifest))
            except Exception as error:
                self.backup_done.emit(("error", str(error)))

        threading.Thread(target=worker, name="toolbox_backup", daemon=True).start()

    def _on_backup_done(self, payload):
        self._backing_up = False
        self.backup_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        kind = payload[0]
        if kind == "error":
            self.status_label.setText(payload[1])
            show_toast(self.window(), payload[1], title=self.t("Backup"), tone="danger")
            return
        if kind == "skipped":
            message = self.t("Identical to {stamp}, skipped.").format(stamp=payload[1])
            self.status_label.setText(message)
            show_toast(self.window(), message, title=self.t("Backup"), tone="neutral")
            return
        _, target, copied, verified, mismatched, manifest = payload
        self._render_backup_summary(target, copied, verified, mismatched, manifest)
        show_toast(
            self.window(),
            self.t("Backed up {teams} teams, {files} files verified.").format(
                teams=copied, files=verified),
            title=self.t("Backup done"),
            tone="danger" if mismatched else "success",
        )

    def _render_backup_summary(self, target, copied, verified, mismatched, manifest):
        parts = [self.t("{count} teams").format(count=copied),
                 self.t("{count} files verified").format(count=verified)]
        if manifest["unreadable"]:
            parts.append(self.t("{count} unreadable").format(count=len(manifest["unreadable"])))
        if mismatched:
            parts.append(self.t("{count} mismatched").format(count=len(mismatched)))
        self.summary_pill.setText(" · ".join(parts))
        self.summary_pill.set_tone("danger" if mismatched else "success")
        self.status_label.setText(target.name)
        self.dest_edit.setText(str(target.parent))
