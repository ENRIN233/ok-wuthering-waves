"""要等的活(联网、画大图)放后台线程, 界面不卡。"""
import inspect
import threading

from PySide6.QtCore import QObject, Signal


class CancelToken:
    """Thread-safe cancellation flag shared with background workers."""

    def __init__(self):
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def is_set(self) -> bool:
        return self._event.is_set()


def _is_cancelled(cancel_token) -> bool:
    if cancel_token is None:
        return False
    is_set = getattr(cancel_token, 'is_set', None)
    if callable(is_set):
        return bool(is_set())
    cancelled = getattr(cancel_token, 'cancelled', None)
    if callable(cancelled):
        return bool(cancelled())
    if cancelled is not None:
        return bool(cancelled)
    is_cancelled = getattr(cancel_token, 'is_cancelled', None)
    if callable(is_cancelled):
        return bool(is_cancelled())
    if is_cancelled is not None:
        return bool(is_cancelled)
    return False


def _accepts_progress(work) -> bool:
    try:
        params = list(inspect.signature(work).parameters.values())
    except (TypeError, ValueError):
        return False
    if not params:
        return False
    first = params[0]
    return first.kind in (
        inspect.Parameter.POSITIONAL_ONLY,
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
    ) and first.default is inspect.Parameter.empty


class Background(QObject):
    """run(work, done): work() 在后台线程里跑, 完了 done(结果, 异常) 回到界面线程。

    支持可选 ``cancel_token`` / ``generation``（默认新任务递增代次，自动淘汰过期回调）
    以及可选 ``on_progress`` 信号。parent 没了，回调就不跑了。
    """

    on_progress = Signal(object)
    _finished = Signal(int, object, object, object, object)
    _progress = Signal(int, object, object, object)

    def __init__(self, parent):
        super().__init__(parent)
        self._lock = threading.Lock()
        self._generation = 0
        self._finished.connect(self._deliver)
        self._progress.connect(self._deliver_progress)

    @property
    def generation(self) -> int:
        with self._lock:
            return self._generation

    def next_generation(self) -> int:
        with self._lock:
            self._generation += 1
            return self._generation

    def cancel(self) -> int:
        """Advance generation so all in-flight callbacks are dropped."""
        return self.next_generation()

    def _is_current(self, task_gen: int) -> bool:
        with self._lock:
            return task_gen == self._generation

    def run(self, work, done, *, cancel_token=None, generation=None, on_progress=None, supersede=True) -> int:
        with self._lock:
            if generation is not None:
                task_gen = int(generation)
                if task_gen < self._generation:
                    return task_gen
                self._generation = task_gen
            elif supersede:
                self._generation += 1
                task_gen = self._generation
            else:
                task_gen = self._generation

        if _is_cancelled(cancel_token):
            return task_gen

        def report(value):
            if _is_cancelled(cancel_token) or not self._is_current(task_gen):
                return
            try:
                self._progress.emit(task_gen, cancel_token, on_progress, value)
            except RuntimeError:  # 等的时候窗口关了
                pass

        pass_progress = _accepts_progress(work)

        def runner():
            if _is_cancelled(cancel_token) or not self._is_current(task_gen):
                return
            try:
                result = work(report) if pass_progress else work()
                error = None
            except Exception as problem:
                result, error = None, problem
            if _is_cancelled(cancel_token) or not self._is_current(task_gen):
                return
            try:
                self._finished.emit(task_gen, cancel_token, done, result, error)
            except RuntimeError:  # 等的时候窗口关了
                pass

        threading.Thread(target=runner, name='gui_background', daemon=True).start()
        return task_gen

    def _deliver_progress(self, task_gen, cancel_token, progress_cb, value):
        if _is_cancelled(cancel_token) or not self._is_current(task_gen):
            return
        if progress_cb is not None:
            progress_cb(value)
        self.on_progress.emit(value)

    def _deliver(self, task_gen, cancel_token, done, result, error):
        if _is_cancelled(cancel_token) or not self._is_current(task_gen):
            return
        done(result, error)
