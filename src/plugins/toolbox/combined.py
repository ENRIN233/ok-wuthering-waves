"""把「队伍备份」和「工坊离线缓存」合并成一个工具箱页签。

两个原页签的卡片原样保留，用项目自带的 TabStrip 子标签切换（与自动打本
等页签同一套组件，主题样式一致）。实例化 MirrorTab 会安装工坊离线运行时
补丁（install_patches），必须保留该副作用。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ok.ui.qt.kit.icons import icon
from ok.ui.qt.kit.tabs import TabStrip
from ok.ui.qt.widget.CustomTab import CustomTab

from .backup import BackupTab
from .common import ChineseText
from .mirror import MirrorTab

MIRROR = "mirror"
BACKUP = "backup"


def _move_cards_into_host(source):
    """把源 Tab 的所有卡片搬进一个透明 QWidget（保留卡片 widget 本身）。"""
    host = QWidget()
    # 不设内联 stylesheet：父控件的 stylesheet 会级联到子控件，
    # 其中的 border:0 会覆盖 Card/Button 全局 qss 的描边。
    # 裸 QWidget 默认不画背景（autoFillBackground=False），天然透明，
    # 直接用全局主题样式即可，背景透明且子控件描边保留。
    host.setObjectName("scrollContents")
    layout = QVBoxLayout(host)
    layout.setContentsMargins(28, 20, 28, 28)
    layout.setSpacing(24)
    layout.setAlignment(Qt.AlignTop)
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

        self.mirror_host = _move_cards_into_host(self.mirror_tab)
        self.backup_host = _move_cards_into_host(self.backup_tab)

        self.sub_tabs = TabStrip('underline')
        self.sub_tabs.add_tab(MIRROR, self.t("Workshop offline mirror"))
        self.sub_tabs.add_tab(BACKUP, self.t("Team Backup"))
        self.sub_tabs.current_changed.connect(self._on_sub_tab)
        self.add_widget(self.sub_tabs)
        self.add_widget(self.mirror_host)
        self.add_widget(self.backup_host)
        self.backup_host.hide()
        self.sub_tabs.set_current(MIRROR)

    def _on_sub_tab(self, key):
        self.mirror_host.setVisible(key == MIRROR)
        self.backup_host.setVisible(key == BACKUP)

    @property
    def name(self):
        return self.t("Toolbox")

    @property
    def icon(self):
        return icon("layers")
