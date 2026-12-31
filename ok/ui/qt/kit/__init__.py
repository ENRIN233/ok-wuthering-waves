"""ok-script's own PySide6 widget kit.

Built only on the Qt modules ok-pyside-minimal ships (QtCore, QtGui,
QtWidgets, QtSvg). Call ``theme.install(root)`` on a top-level widget to style it and
its children; plain Qt inputs inside it are styled too.
"""

from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.cards import Card, SettingGroup, SettingRow
from ok.ui.qt.kit.components import EmptyState, NoticeBanner, SearchInput, SectionHeader
from ok.ui.qt.kit.dialogs import Dialog, confirm
from ok.ui.qt.kit.feedback import Pill, ProgressRing, StatusDot, Toast, set_toast_anchor, set_toast_top_margin, show_toast
from ok.ui.qt.kit.icons import ICON_NAMES, icon, load_icon
from ok.ui.qt.kit.inputs import ComboBox, NumberBox
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.layout import FlowLayout
from ok.ui.qt.kit.motion import AnimatedStackedWidget, CollapsiblePane, RotatingChevron, SlidingIndicator
from ok.ui.qt.kit.navigation import NavigationView, NavItem
from ok.ui.qt.kit.options import OptionCard, OptionGroup
from ok.ui.qt.kit.popover import Popover
from ok.ui.qt.kit.smooth_scroll import install_smooth_scroll, scroll_to_smooth
from ok.ui.qt.kit.spring import (
    SPRING_FLUID,
    SPRING_GENTLE,
    SPRING_MICRO,
    SPRING_MOMENTUM,
    SPRING_SNAPPY,
    Spring,
    SpringSpec,
)
from ok.ui.qt.kit.surface import install_scroll_edge
from ok.ui.qt.kit.switch import Switch
from ok.ui.qt.kit.table import Table
from ok.ui.qt.kit.tabs import TabItem, TabStrip
from ok.ui.qt.kit.theme import Theme, theme
from ok.ui.qt.kit.window import ContentLayer, KitWindow, TitleBar

__all__ = [
    "AnimatedStackedWidget", "Button", "Card", "CollapsiblePane", "ComboBox", "ContentLayer", "Dialog", "EmptyState",
    "FlowLayout", "ICON_NAMES", "KitWindow", "Label", "NavItem", "NavigationView", "NoticeBanner", "NumberBox",
    "OptionCard", "OptionGroup", "Pill", "Popover", "ProgressRing", "RotatingChevron", "SPRING_FLUID",
    "SPRING_GENTLE", "SPRING_MICRO", "SPRING_MOMENTUM", "SPRING_SNAPPY", "SearchInput", "SectionHeader",
    "SettingGroup", "SettingRow", "SlidingIndicator", "Spring", "SpringSpec", "StatusDot", "Switch", "TabItem",
    "TabStrip", "Table", "Theme", "TitleBar", "Toast", "confirm", "icon", "install_scroll_edge", "install_smooth_scroll",
    "load_icon", "scroll_to_smooth", "set_toast_anchor", "set_toast_top_margin", "show_toast", "theme",
]
