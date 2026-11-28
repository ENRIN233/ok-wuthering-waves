"""队伍备份中心：把 configs/custom_teams 下的队伍整包备份并逐文件校验。

只读源目录、只写用户指定的备份目录，不改动任何队伍数据。
"""

import json
import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ok.core.script_packager import get_ok_import_folder
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.dialogs import confirm
from ok.ui.qt.kit.feedback import show_toast
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.widget.CustomTab import CustomTab

from src.char.CustomCharLoader import (
    get_custom_team_root, normalize_team, read_team_manifest, team_code_state,
)

from .common import ChineseText, human_size, now_stamp, sha256_file
from .permissions import is_elevated, repair, scan_roots

DEFAULT_DEST = r"E:\保存SAVE\okww角色代码"
IGNORED = shutil.ignore_patterns("__pycache__")

STATE_TEXT = {"import": "导入代码", "builtin": "内置代码", "none": "未导入"}


class BackupTab(ChineseText, CustomTab):
    """列出全部队伍，支持一键备份到指定目录，并对每个文件做 SHA256 校验。"""

    def __init__(self):
        super().__init__()
        self._rows = []
        self._denied = []
        self._repairing = False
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
        settings = QWidget(self.view)
        layout = QVBoxLayout(settings)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        dest_row = QHBoxLayout()
        dest_row.addWidget(QLabel(self.t("Backup folder"), settings))
        self.dest_edit = QLineEdit(str(DEFAULT_DEST), settings)
        dest_row.addWidget(self.dest_edit, 1)
        browse = Button(self.t("Browse"), icon="folder", parent=settings)
        browse.clicked.connect(self._browse)
        dest_row.addWidget(browse)
        open_btn = Button(self.t("Open"), icon="link", parent=settings)
        open_btn.clicked.connect(self._open_dest)
        dest_row.addWidget(open_btn)
        layout.addLayout(dest_row)

        action_row = QHBoxLayout()
        self.refresh_button = Button(self.t("Refresh"), icon="refresh", parent=settings)
        self.refresh_button.clicked.connect(self.refresh)
        action_row.addWidget(self.refresh_button)
        self.backup_button = Button(self.t("Backup now"), icon="download", variant="primary", parent=settings)
        self.backup_button.clicked.connect(self._backup)
        action_row.addWidget(self.backup_button)
        action_row.addStretch(1)
        self.status_label = QLabel("", settings)
        action_row.addWidget(self.status_label)
        layout.addLayout(action_row)
        self.add_card(self.t("Backup settings"), settings)

        self.table = QTableWidget(self.view)
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            self.t("Team"), self.t("Author"), self.t("Version"),
            self.t("Code mode"), self.t("Files"), self.t("Size"), self.t("Readable"),
        ])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for column, width in ((1, 150), (2, 90), (3, 100), (4, 70), (5, 90), (6, 130)):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.Fixed)
            self.table.setColumnWidth(column, width)
        self.add_card(self.t("Teams"), self.table)
        self._build_denied_card()

    def _build_denied_card(self):
        panel = QWidget(self.view)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.denied_label = QLabel("", panel)
        self.denied_label.setWordWrap(True)
        layout.addWidget(self.denied_label)

        self.denied_table = QTableWidget(panel)
        self.denied_table.setColumnCount(3)
        self.denied_table.setHorizontalHeaderLabels([
            self.t("Folder"), self.t("Location"), self.t("Reason"),
        ])
        self.denied_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.denied_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.denied_table.verticalHeader().setVisible(False)
        self.denied_table.verticalHeader().setDefaultSectionSize(32)
        self.denied_table.setMaximumHeight(160)
        self.denied_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for column, width in ((1, 130), (2, 240)):
            self.denied_table.horizontalHeader().setSectionResizeMode(column, QHeaderView.Fixed)
            self.denied_table.setColumnWidth(column, width)
        layout.addWidget(self.denied_table)

        row = QHBoxLayout()
        self.repair_button = Button(self.t("Repair permissions"), icon="gear", parent=panel)
        self.repair_button.clicked.connect(self._repair_permissions)
        row.addWidget(self.repair_button)
        self.repair_status = QLabel("", panel)
        self.repair_status.setWordWrap(True)
        row.addWidget(self.repair_status, 1)
        layout.addLayout(row)

        self.add_card(self.t("Unreadable folders"), panel)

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
        else:
            self.denied_label.setText(self.t("All folders are readable."))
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
        done, failed = 0, []
        try:
            for path in targets:
                self.repair_status.setText(self.t("Repairing {name} ...").format(name=path.name))
                QApplication.processEvents()
                ok, detail = repair(path)
                if ok:
                    done += 1
                else:
                    failed.append(f"{path.name}: {detail}")
        finally:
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
            entry["mode"] = STATE_TEXT.get(team_code_state(team), "")
        except Exception:
            entry["mode"] = ""
        return entry

    def _render(self):
        self.table.setRowCount(len(self._rows))
        for row, entry in enumerate(self._rows):
            values = [
                entry["name"],
                entry["author"],
                entry["version"],
                entry["mode"],
                str(entry["files"]),
                human_size(entry["size"]),
                self.t("OK") if entry["readable"] else self.t("Permission denied"),
            ]
            for column, text in enumerate(values):
                item = QTableWidgetItem(text)
                if column in (4, 5):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if not entry["readable"]:
                    item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
                self.table.setItem(row, column, item)
        denied = sum(1 for entry in self._rows if not entry["readable"])
        if self._rows:
            text = self.t("{total} teams, {denied} unreadable").format(
                total=len(self._rows), denied=denied)
            self.status_label.setText(text)
        else:
            self.status_label.setText(self.t("No custom team found."))

    # --------------------------------------------------------- actions

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self.window(), self.t("Select backup folder"),
                                                  self.dest_edit.text().strip())
        if folder:
            self.dest_edit.setText(folder)

    def _open_dest(self):
        path = Path(self.dest_edit.text().strip())
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _source_signature(self) -> dict:
        """{队伍名: {相对路径: sha256}}，用于判断"和上次是否一样"。"""
        signature = {}
        for entry in self._rows:
            if not entry["readable"]:
                continue
            files = {}
            for source_file in entry["folder"].rglob("*"):
                if not source_file.is_file() or "__pycache__" in source_file.parts:
                    continue
                try:
                    files[source_file.relative_to(entry["folder"]).as_posix()] = sha256_file(source_file)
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

        signature = self._source_signature()
        denied_names = sorted(entry["name"] for entry in self._rows if not entry["readable"])

        # 内容与上一批完全一致时不再新建目录：备份是"快照"，重复的快照没有信息量。
        previous = self._latest_manifest(dest_root)
        if previous is not None:
            previous_dir, previous_manifest = previous
            if self._same_as_previous(signature, denied_names, previous_manifest):
                message = self.t("Identical to {stamp}, skipped.").format(stamp=previous_dir.name)
                self.status_label.setText(message)
                show_toast(self.window(), message, title=self.t("Backup"), tone="neutral")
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
        for entry in self._rows:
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
        self.status_label.setText(" · ".join(parts))
        self.dest_edit.setText(str(target.parent))
