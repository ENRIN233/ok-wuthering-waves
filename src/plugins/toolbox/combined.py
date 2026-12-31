"""把「工坊离线缓存」「队伍备份」「目录权限」合并成一个工具箱页签。

顶部固定页头 + Kit Pill 分段标签切换（窄窗 <820px 自动折为两行）；主体采用
AnimatedStackedWidget 承载三个独立滚动的子页面（与「自动打本」/「任务」同一套动效与主题）。
实例化 MirrorTab 会安装工坊离线运行时补丁（install_patches），必须保留该副作用。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from ok.ui.qt.kit.feedback import StatusDot
from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import AnimatedStackedWidget
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.widget.CustomTab import CustomTab

from .backup import BackupTab
from .common import ChineseText
from .mirror import MirrorTab
from .permissions import PermissionsTab, _tr

MIRROR = "mirror"
BACKUP = "backup"
PERMISSIONS = "permissions"
HEADER_STACK_BREAKPOINT = 820


class _HealthDot(StatusDot):
    """点击警示状态点时直接切到「目录权限」子页查看不可读目录。"""

    def __init__(self, on_click, parent=None):
        super().__init__("success", parent)
        self._on_click = on_click

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.tone == "warning" and callable(self._on_click):
            self._on_click()
            return
        super().mousePressEvent(event)


class ToolboxTab(ChineseText, CustomTab):
    """工具箱：工坊离线缓存 + 队伍备份 + 目录权限。"""

    def __init__(self):
        super().__init__()
        self._header_stacked: bool | None = None
        # 外层 Tab 本身是 QScrollArea；关闭外层滚动，把独立滚动交给三个子页自身，
        # 让顶部标题与子标签分段栏保持吸顶不随内容滚走。
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.vBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.vBoxLayout.setSpacing(0)

        # MirrorTab 构造会装工坊离线补丁，先实例化保住该能力。
        self.mirror_tab = MirrorTab()
        self.backup_tab = BackupTab()
        self.permissions_tab = PermissionsTab()
        for tab in (self.mirror_tab, self.backup_tab, self.permissions_tab):
            tab.vBoxLayout.setContentsMargins(28, 6, 28, 28)
            tab.vBoxLayout.setSpacing(16)

        self._header_bar = QWidget(self.view)
        self._header_grid = QGridLayout(self._header_bar)
        self._header_grid.setContentsMargins(28, 18, 28, 12)
        self._header_grid.setHorizontalSpacing(16)
        self._header_grid.setVerticalSpacing(10)

        self._title_widget = QWidget(self._header_bar)
        title_col = QVBoxLayout(self._title_widget)
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(4)
        title_col.addWidget(Label(self.t("Toolbox"), "display", self._title_widget))
        title_col.addWidget(Label(
            _tr(
                "管理工坊离线缓存、队伍整包备份与目录权限",
                "Manage workshop offline cache, team backups, and folder permissions",
            ),
            "secondary", self._title_widget, word_wrap=True,
        ))

        self._controls_widget = QWidget(self._header_bar)
        controls_layout = QHBoxLayout(self._controls_widget)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(10)

        self.health_dot = _HealthDot(lambda: self.sub_tabs.set_current(PERMISSIONS), self._controls_widget)
        self.sub_tabs = TabStrip("pill", self._controls_widget)
        self.sub_tabs.add_tab(MIRROR, self.t("Workshop offline mirror"), icon="layers")
        self.sub_tabs.add_tab(BACKUP, self.t("Team Backup"), icon="archive")
        self.sub_tabs.add_tab(PERMISSIONS, self.permissions_tab.name, icon="check")
        self.sub_tabs.current_changed.connect(self._on_sub_tab)
        controls_layout.addWidget(self.health_dot, 0, Qt.AlignmentFlag.AlignVCenter)
        controls_layout.addWidget(self.sub_tabs, 0, Qt.AlignmentFlag.AlignVCenter)

        self.stack = AnimatedStackedWidget(Qt.Orientation.Horizontal, parent=self.view)
        self.stack.addWidget(self.mirror_tab)
        self.stack.addWidget(self.backup_tab)
        self.stack.addWidget(self.permissions_tab)

        self.add_widget(self._header_bar)
        self.add_widget(self.stack, 1)
        self.sub_tabs.set_current(MIRROR)
        self.stack.setCurrentWidget(self.mirror_tab)

        # 权限页为健康状态点的主来源；备份页修复或扫描也保持联动。
        self.permissions_tab.health_changed.connect(self._on_perm_health_changed)
        self.permissions_tab.repaired.connect(self.backup_tab.refresh)
        self.backup_tab.repair_done.connect(self._on_backup_repaired)

        orig_render_denied = self.backup_tab._render_denied

        def _synced_render_denied(*args, **kwargs):
            res = orig_render_denied(*args, **kwargs)
            self._sync_permission_health()
            return res

        self.backup_tab._render_denied = _synced_render_denied

        self._sync_permission_health()
        self._update_header_layout(force=True)

    def _on_perm_health_changed(self, _denied):
        self._sync_permission_health()

    def _on_backup_repaired(self, *_args):
        self.permissions_tab.refresh()

    def _sync_permission_health(self):
        perm_denied = list(getattr(self.permissions_tab, "_denied", None) or [])
        backup_denied = list(getattr(self.backup_tab, "_denied", None) or [])
        if getattr(self.permissions_tab, "_has_scanned", False) or perm_denied:
            denied = perm_denied
        else:
            denied = backup_denied

        if denied:
            self.health_dot.set_tone("warning")
            self.health_dot.set_pulsing(True)
            self.health_dot.setToolTip(
                self.t("{count} folder(s) unreadable").format(count=len(denied))
                + " — " + self.permissions_tab.name
            )
            self.health_dot.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.health_dot.set_tone("success")
            self.health_dot.set_pulsing(False)
            self.health_dot.setToolTip(self.t("All custom team and plugin folders are readable."))
            self.health_dot.unsetCursor()

    def _update_header_layout(self, *, force: bool = False):
        width = self.width()
        stacked = width > 0 and width < HEADER_STACK_BREAKPOINT
        if not force and stacked == self._header_stacked:
            return
        self._header_stacked = stacked
        grid = self._header_grid
        grid.removeWidget(self._title_widget)
        grid.removeWidget(self._controls_widget)
        if stacked:
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 0)
            grid.addWidget(self._title_widget, 0, 0)
            grid.addWidget(self._controls_widget, 1, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        else:
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 0)
            grid.addWidget(self._title_widget, 0, 0)
            grid.addWidget(self._controls_widget, 0, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_header_layout()

    def showEvent(self, event):
        super().showEvent(event)
        self._update_header_layout()

    def _on_sub_tab(self, key):
        targets = {
            MIRROR: self.mirror_tab,
            BACKUP: self.backup_tab,
            PERMISSIONS: self.permissions_tab,
        }
        self.stack.setCurrentWidget(targets.get(key, self.mirror_tab))

    @property
    def name(self):
        return self.t("Toolbox")

    @property
    def icon(self):
        return icon("layers")
