from ok.ui.qt.kit.dialogs import Dialog

from src.gui.MultiAccountConfigTab import MultiAccountConfigTab


class MultiAccountConfigDialog(Dialog):
    """Edit the local account plan from the normal multi-account task settings."""

    def __init__(self, parent, task):
        super().__init__(parent, task.tr('Multi-account configuration'),
                         ok_text=task.tr('Save and Close'), cancel_text=task.tr('Close'), width=1040)
        self.task = task
        self.editor = MultiAccountConfigTab(execution_owner=task, embedded=True)
        self.editor.executor = task.executor
        # Start/stop belongs to the task page, including scheduling and cancellation.
        self.editor.start_button.hide()
        self.editor.stop_button.hide()
        self.body.addWidget(self.editor)

    def _fit(self):
        window = self.parentWidget()
        if window is not None:
            self._width = min(1040, max(560, window.width() - 48))
            self.editor.setFixedHeight(min(600, max(200, window.height() - 220)))
            self.editor._sync_footer_geometry()
        super()._fit()

    def validate(self):
        # A queued/running task owns the plan. The editor already locks its inputs.
        return self.task.enabled or self.editor.save_accounts(notify=False)
