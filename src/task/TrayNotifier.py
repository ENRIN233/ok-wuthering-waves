"""Fork-side enhanced Windows tray notifications.

Listens to the framework's existing task lifecycle signals and pops a tray
balloon for task start / completion / interruption. Error notifications are
already emitted with tray=True by the framework (TaskExecutor), so this module
never duplicates them.

All notification logic lives in the fork's src/ tree so the vendored ok/
framework stays a pure upstream copy and survives future ok-script upgrades.
"""
from ok import Logger
from ok.core.events import communicate

logger = Logger.get_logger(__name__)

CONFIG_NAME = 'Tray Notification'
ENABLED = 'Enable Enhanced Tray Notification'
ON_START = 'Notify On Task Start'
ON_COMPLETE = 'Notify On Task Complete'
ON_INTERRUPT = 'Notify On Task Interrupted'
ON_OTHER = 'Notify On Other Alerts'

DEFAULTS = {
    ENABLED: False,
    ON_START: True,
    ON_COMPLETE: True,
    ON_INTERRUPT: True,
    ON_OTHER: False,
}


def _tr(key):
    """Translate through the framework app when available."""
    try:
        from ok import og
        app = getattr(og, 'app', None)
        if app is not None:
            return app.tr(key)
    except Exception:
        pass
    return key


class TrayNotifier:
    """Connect task lifecycle signals and show tray balloons per config.

    Instantiated from Globals (fork's my_app) so no change to ok/ is needed.
    """

    def __init__(self, global_config=None):
        self._global_config = global_config
        self._connected = False
        self._active_task_ids = set()
        try:
            communicate.task.connect(self._on_task)
            communicate.task_done.connect(self._on_task_done)
            communicate.notification.connect(self._on_notification)
            self._connected = True
        except Exception as e:
            logger.error(f'TrayNotifier signal connect failed: {e}')

    def _config(self):
        if self._global_config is not None:
            return self._global_config.get_config(CONFIG_NAME)
        try:
            from ok import og
            # og.global_config is the global singleton set by OK.__init__
            # in both GUI and headless modes; app/main_window are fallbacks.
            gc = getattr(og, 'global_config', None)
            if gc is None:
                app = getattr(og, 'app', None)
                gc = getattr(app, 'global_config', None) if app else None
            if gc is None:
                window = getattr(og, 'main_window', None)
                gc = getattr(window, 'global_config', None) if window else None
            if gc is not None:
                return gc.get_config(CONFIG_NAME)
        except Exception:
            pass
        return None

    def _enabled(self, key):
        cfg = self._config()
        if cfg is None:
            return False
        if not cfg.get(ENABLED, False):
            return False
        return bool(cfg.get(key, DEFAULTS.get(key, False)))

    def _manager(self):
        """Find the notification manager in both GUI and headless modes.

        GUI mode: MainWindow owns the manager (with a TraySystemNotifier bound
        to the visible Qt tray icon); og.app has no notification_manager.
        Headless mode: HeadlessApp owns it (with WindowsSystemNotifier).
        """
        try:
            from ok import og
            window = getattr(og, 'main_window', None)
            manager = getattr(window, 'notification_manager', None) if window else None
            if manager is not None:
                return manager
            app = getattr(og, 'app', None)
            return getattr(app, 'notification_manager', None) if app else None
        except Exception:
            return None

    def _show(self, title, message, error=False):
        """弹一条系统托盘气泡。

        优先走 notification manager 系统通道；为避免被框架「通知」页里的
        System Notification 开关二次拦截，这里直接用它的 system_notifier，
        并在拿不到 manager 时回落到主窗口的托盘图标。
        """
        title = _tr(title) if title else ''
        message = _tr(message)
        shown = False
        try:
            manager = self._manager()
            notifier = getattr(manager, 'system_notifier', None) if manager else None
            if notifier is not None:
                notifier.show(title, message, error)
                shown = True
                logger.info(f'TrayNotifier shown via manager: {title} / {message}')
        except Exception as e:
            logger.debug(f'TrayNotifier manager show failed: {e}')
        if not shown:
            try:
                from ok import og
                window = getattr(og, 'main_window', None)
                tray = getattr(window, 'tray', None) if window else None
                if tray is not None:
                    from PySide6.QtGui import QSystemTrayIcon
                    tray.showMessage(title, message, QSystemTrayIcon.Information, 5000)
                    shown = True
                    logger.info(f'TrayNotifier shown via tray fallback: {title} / {message}')
            except Exception as e:
                logger.debug(f'TrayNotifier tray fallback failed: {e}')
        if not shown:
            logger.warning(f'TrayNotifier dropped (no system notifier / tray): {title} / {message}')

    def test_notification(self):
        """手动发一条测试气泡，便于验证系统通知是否被 Windows 屏蔽。"""
        self._show('Task completed', 'Tray notification test / 托盘通知测试')

    def _on_task(self, task):
        # TaskExecutor emits task with running=True at start and running=False
        # in _finish_task; GUI emits may carry objects without `running`.
        if task is None:
            self._active_task_ids.clear()
            return
        task_id = id(task)
        if not getattr(task, 'running', False):
            self._active_task_ids.discard(task_id)
            return
        if task_id in self._active_task_ids:
            return
        self._active_task_ids.add(task_id)
        enabled = self._enabled(ON_START)
        name = getattr(task, 'name', '') or task.__class__.__name__
        logger.info(f'TrayNotifier task start signal: {name}, notify={enabled}')
        if enabled:
            self._show('Task started', name)

    def _on_task_done(self, task):
        if task is None:
            return
        self._active_task_ids.discard(id(task))
        enabled = self._enabled(ON_COMPLETE)
        name = getattr(task, 'name', '') or task.__class__.__name__
        logger.info(f'TrayNotifier task done signal: {name}, notify={enabled}')
        if enabled:
            self._show('Task completed', name)

    def _on_notification(self, message, title=None, error=False, tray=False,
                         show_tab=None, params=None, images=None):
        # The framework already pops a tray balloon for error=True notifications
        # (TaskExecutor emits them with tray=True). Avoid duplicates.
        if error:
            return
        if message == 'Stopped':
            self._active_task_ids.clear()
            if self._enabled(ON_INTERRUPT):
                self._show('Task interrupted', title or '')
            return
        if not tray and self._enabled(ON_OTHER):
            self._show('Notification', title or '')
