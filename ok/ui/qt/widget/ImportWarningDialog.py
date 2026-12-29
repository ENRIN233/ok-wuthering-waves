from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QCheckBox

from ok.ui.qt.common.config import cfg
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.theme import set_style_property


def _dont_show_again_text() -> str:
    name = str(cfg.language.value.name() or "").lower()
    if name in ("zh_tw", "zh_hk", "zh_mo") or "hant" in name:
        return "不再提示"
    if name.startswith("zh"):
        return "不再提示"
    if name.startswith("ja"):
        return "今後表示しない"
    if name.startswith("ko"):
        return "다시 표시하지 않음"
    if name.startswith("es"):
        return "No volver a mostrar"
    return "Don't show again"


class ImportWarningDialog(Dialog):
    """Shared acknowledgement for installing third-party scripts and plugins.

    Confirm unlocks after a 15 second countdown once the risk box is checked.
    Checking "Don't show again" and confirming persists ``skip_import_warning``
    so subsequent installs skip this dialog.
    """

    def __init__(self, parent=None):
        super().__init__(parent, self.tr('Warning'), self.tr(
            'Make sure that you trust the script publisher, unverified script can and not limited to steal your '
            'account/ data money, destroy your data, harm/ controlling your computer.'), danger=True, width=480)
        self.titleLabel = self.title_label
        self.warning_label = self.message_label
        set_style_property(self.warning_label, "tone", "danger")
        self.check_box = QCheckBox(self.tr('I understand the risks and want to import this script.'), self.panel)
        self.body.addWidget(self.check_box)
        self.dont_show_again = QCheckBox(_dont_show_again_text(), self.panel)
        self.body.addWidget(self.dont_show_again)
        self.yesButton = self.ok_button
        self.cancelButton = self.cancel_button
        self.cancelButton.setText(self.tr('Cancel'))
        self.countdown = 15
        if hasattr(QFont, "Tag") and hasattr(self.yesButton._text_label.font(), "setFeature"):
            bf = QFont(self.yesButton._text_label.font())
            bf.setFeature(QFont.Tag("tnum"), 1)
            self.yesButton._text_label.setFont(bf)
        self.yesButton.setText(self.tr('Confirm') + f' ({self.countdown})')
        self.yesButton.setEnabled(False)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_countdown)
        self.accepted.connect(self.timer.stop)
        self.rejected.connect(self.timer.stop)
        self.check_box.toggled.connect(self.check_state_changed)

    @classmethod
    def confirm_import(cls, parent=None) -> bool:
        """Show the warning unless the user previously chose not to see it again."""
        if cfg.skip_import_warning:
            return True
        dialog = cls(parent)
        try:
            accepted = bool(dialog.exec())
            if accepted and dialog.dont_show_again.isChecked():
                cfg.set_skip_import_warning(True)
            return accepted
        finally:
            dialog.deleteLater()

    def open(self) -> None:
        if self.countdown > 0 and not self.timer.isActive():
            self.timer.start()
        super().open()

    def update_countdown(self):
        self.countdown -= 1
        if self.countdown > 0:
            self.yesButton.setText(self.tr('Confirm') + f' ({self.countdown})')
        else:
            self.timer.stop()
            self.yesButton.setText(self.tr('Confirm'))
            self.check_state_changed()

    def check_state_changed(self, *_args):
        self.yesButton.setEnabled(self.countdown <= 0 and self.check_box.isChecked())
