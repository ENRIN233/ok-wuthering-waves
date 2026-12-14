"""把「工坊离线缓存」和「队伍备份」合并成一个工具箱页签。

顶部固定页头 + Kit Pill 分段标签切换；主体采用 AnimatedStackedWidget 承载两个
独立滚动的子页面（与「自动打本」/「任务」同一套动效与主题）。实例化 MirrorTab
会安装工坊离线运行时补丁（install_patches），必须保留该副作用。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.motion import AnimatedStackedWidget
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.widget.CustomTab import CustomTab

from .backup import BackupTab
from .common import ChineseText
from .mirror import MirrorTab

MIRROR = "mirror"
BACKUP = "backup"


class ToolboxTab(ChineseText, CustomTab):
    """工具箱：工坊离线缓存 + 队伍备份。"""

    def __init__(self):
        super().__init__()
        # 外层 Tab 本身是 QScrollArea；关闭外层滚动，把独立滚动交给两个子页自身，
        # 让顶部标题与子标签分段栏保持吸顶不随内容滚走。
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.vBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.vBoxLayout.setSpacing(0)

        # MirrorTab 构造会装工坊离线补丁，先实例化保住该能力。
        self.mirror_tab = MirrorTab()
        self.backup_tab = BackupTab()
        for tab in (self.mirror_tab, self.backup_tab):
            tab.vBoxLayout.setContentsMargins(28, 6, 28, 28)
            tab.vBoxLayout.setSpacing(16)

        header_bar = QWidget(self.view)
        header_layout = QHBoxLayout(header_bar)
        header_layout.setContentsMargins(28, 18, 28, 12)
        header_layout.setSpacing(16)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(4)
        title_col.addWidget(Label(self.t("Toolbox"), "display", header_bar))
        title_col.addWidget(Label(self.t("Manage workshop offline cache and custom team backups"),
                                  "secondary", header_bar, word_wrap=True))
        header_layout.addLayout(title_col, 1)

        self.sub_tabs = TabStrip("pill", header_bar)
        self.sub_tabs.add_tab(MIRROR, self.t("Workshop offline mirror"), icon="layers")
        self.sub_tabs.add_tab(BACKUP, self.t("Team Backup"), icon="export")
        self.sub_tabs.current_changed.connect(self._on_sub_tab)
        header_layout.addWidget(self.sub_tabs, 0, Qt.AlignmentFlag.AlignVCenter)

        self.stack = AnimatedStackedWidget(Qt.Orientation.Horizontal, parent=self.view)
        self.stack.addWidget(self.mirror_tab)
        self.stack.addWidget(self.backup_tab)

        self.add_widget(header_bar)
        self.add_widget(self.stack, 1)
        self.sub_tabs.set_current(MIRROR)
        self.stack.setCurrentWidget(self.mirror_tab)

    def _on_sub_tab(self, key):
        target = self.mirror_tab if key == MIRROR else self.backup_tab
        self.stack.setCurrentWidget(target)

    @property
    def name(self):
        return self.t("Toolbox")

    @property
    def icon(self):
        return icon("layers")
