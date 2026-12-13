"""把「队伍备份」和「工坊离线缓存」合并成一个工具箱页签。

两个原页签的功能卡片原样保留，用子标签页切换。实例化 MirrorTab 会
安装工坊离线运行时补丁（install_patches），必须保留该副作用。
"""

from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

from ok.ui.qt.kit.icons import icon
from ok.ui.qt.widget.CustomTab import CustomTab

from .backup import BackupTab
from .common import ChineseText
from .mirror import MirrorTab


def _move_cards_into_host(source):
    """把源 Tab 的所有卡片搬进一个普通 QWidget（保留卡片 widget 本身）。"""
    host = QWidget()
    layout = QVBoxLayout(host)
    layout.setContentsMargins(28, 20, 28, 28)
    layout.setSpacing(24)
    while source.vBoxLayout.count():
        item = source.vBoxLayout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(host)
            layout.addWidget(widget)
    return host


class ToolboxTab(ChineseText, CustomTab):
    """队伍备份 + 工坊离线缓存（子标签页）。"""

    def __init__(self):
        super().__init__()
        # MirrorTab 构造会装工坊离线补丁，先实例化保住该能力。
        self.mirror_tab = MirrorTab()
        self.backup_tab = BackupTab()

        mirror_host = _move_cards_into_host(self.mirror_tab)
        backup_host = _move_cards_into_host(self.backup_tab)

        self.sub_tabs = QTabWidget(self.view)
        self.sub_tabs.addTab(mirror_host, self.t("Workshop offline mirror"))
        self.sub_tabs.addTab(backup_host, self.t("Team Backup"))
        self.vBoxLayout.addWidget(self.sub_tabs)

    @property
    def name(self):
        return self.t("Toolbox")

    @property
    def icon(self):
        return icon("layers")
