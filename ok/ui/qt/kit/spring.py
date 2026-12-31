"""Apple-style analytical spring physics and single-timer frame clock for Qt.

Implements WWDC *Designing Fluid Interfaces* dual-parameter springs
(``damping`` ratio + ``response`` time in seconds) using exact closed-form
solutions of the damped harmonic oscillator, driven by one shared display-rate
``FrameClock`` that stops completely at idle (0% idle CPU) and yields
automatically when combat automation runs in the background (0% GIL contention).
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import shiboken6
from PySide6.QtCore import QObject, QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QGuiApplication


@dataclass(frozen=True)
class SpringSpec:
    """Designer-facing spring parameters: ``damping`` ratio and ``response`` (seconds)."""

    damping: float = 1.0
    response: float = 0.30
    epsilon: float = 0.0015
    velocity_epsilon: float = 0.025


# Shared physical motion tokens across the kit
SPRING_MICRO = SpringSpec(damping=1.0, response=0.14, epsilon=0.002, velocity_epsilon=0.03)
SPRING_SNAPPY = SpringSpec(damping=1.0, response=0.20, epsilon=0.0015, velocity_epsilon=0.025)
SPRING_FLUID = SpringSpec(damping=1.0, response=0.28, epsilon=0.001, velocity_epsilon=0.02)
SPRING_GENTLE = SpringSpec(damping=1.0, response=0.36, epsilon=0.001, velocity_epsilon=0.02)
# Reserve under-damped bounce strictly for gesture/momentum releases
SPRING_MOMENTUM = SpringSpec(damping=0.84, response=0.32, epsilon=0.001, velocity_epsilon=0.02)


def project_momentum(value: float, velocity: float, deceleration_rate: float = 0.998) -> float:
    """Project resting endpoint from release ``velocity`` (px/s), WWDC 2018 formula."""
    if deceleration_rate >= 1.0 or deceleration_rate <= 0.0:
        return value
    return value + (velocity / 1000.0) * deceleration_rate / (1.0 - deceleration_rate)


def rubberband(overshoot: float, dimension: float, constant: float = 0.55) -> float:
    """Progressive Apple rubber-band resistance past a boundary."""
    if dimension <= 0.0 or overshoot == 0.0:
        return 0.0
    sign = 1.0 if overshoot > 0.0 else -1.0
    abs_over = abs(overshoot)
    return sign * (abs_over * dimension * constant) / (dimension + constant * abs_over)


def should_skip_motion(widget=None) -> bool:
    """Return True when animations should snap directly to target with zero frame cost.

    Triggers when:
    - User selected reduced motion in UI settings;
    - ``widget`` is invisible;
    - Combat/task executor is actively running while the OK-WW window is minimized or
      in the background (guarantees zero GIL / CPU competition with game macros).
    """
    from ok.ui.qt.kit.theme import theme

    reduced_fn = getattr(theme, "effective_reduced_motion", None)
    if reduced_fn() if callable(reduced_fn) else theme.reduced_motion():
        return True
    if widget is not None:
        if not shiboken6.isValid(widget) or not widget.isVisible():
            return True
        win = widget.window()
        if win is not None and shiboken6.isValid(win):
            if win.isMinimized():
                return True
            try:
                from ok import og
                executor = getattr(og, "executor", None)
                if executor is not None and not getattr(executor, "paused", True) and not win.isActiveWindow():
                    return True
            except Exception:
                pass
    return False


def _solve_spring(x0: float, v0: float, dt: float, damping: float, response: float) -> tuple[float, float]:
    """Exact closed-form displacement ``x(dt)`` and velocity ``v(dt)`` relative to target=0."""
    omega = 2.0 * math.pi / max(0.02, response)
    zeta = max(0.05, damping)

    if abs(zeta - 1.0) < 1e-4:
        # Critically damped
        exp_term = math.exp(-omega * dt)
        c1 = x0
        c2 = v0 + omega * x0
        x = (c1 + c2 * dt) * exp_term
        v = (c2 - omega * (c1 + c2 * dt)) * exp_term
        return x, v

    if zeta < 1.0:
        # Under-damped
        omega_d = omega * math.sqrt(1.0 - zeta * zeta)
        exp_term = math.exp(-zeta * omega * dt)
        cos_d = math.cos(omega_d * dt)
        sin_d = math.sin(omega_d * dt)
        c1 = x0
        c2 = (v0 + zeta * omega * x0) / omega_d
        x = exp_term * (c1 * cos_d + c2 * sin_d)
        v = exp_term * (
            (c2 * omega_d - c1 * zeta * omega) * cos_d
            - (c1 * omega_d + c2 * zeta * omega) * sin_d
        )
        return x, v

    # Over-damped
    root = math.sqrt(zeta * zeta - 1.0)
    r1 = -omega * (zeta - root)
    r2 = -omega * (zeta + root)
    denom = r1 - r2
    c1 = (v0 - r2 * x0) / denom
    c2 = x0 - c1
    e1 = math.exp(r1 * dt)
    e2 = math.exp(r2 * dt)
    x = c1 * e1 + c2 * e2
    v = c1 * r1 * e1 + c2 * r2 * e2
    return x, v


class _FrameClock(QObject):
    """Single shared high-precision animation clock; auto-stops when idle."""

    _SCREEN_SYNC_INTERVAL_SEC = 0.5

    def __init__(self):
        super().__init__()
        self._timer = None
        self._items = []
        self._throttle: dict[int, list[float]] = {}
        self._last_time = 0.0
        self._last_screen_sync = 0.0
        self._watched_handle = None

    def _ensure_timer(self) -> QTimer | None:
        app = QGuiApplication.instance()
        if app is None:
            return None
        if self._timer is None or not shiboken6.isValid(self._timer):
            self._timer = QTimer()
            self._timer.setTimerType(Qt.TimerType.PreciseTimer)
            self._timer.timeout.connect(self._tick)
        return self._timer

    def _watch_window_handle(self, handle) -> None:
        if handle is self._watched_handle:
            return
        old = self._watched_handle
        if old is not None and shiboken6.isValid(old):
            try:
                old.screenChanged.disconnect(self._on_screen_changed)
            except (RuntimeError, TypeError):
                pass
        self._watched_handle = None
        if handle is not None and shiboken6.isValid(handle):
            try:
                handle.screenChanged.connect(self._on_screen_changed)
                self._watched_handle = handle
            except (RuntimeError, TypeError):
                self._watched_handle = None

    def _on_screen_changed(self, _screen=None) -> None:
        if self._timer is not None and shiboken6.isValid(self._timer):
            self._sync_interval(self._timer)

    def _resolve_active_screen(self):
        fallback_screen = None
        fallback_handle = None
        active_screen = None
        active_handle = None
        for item in self._items:
            owner = getattr(item, "_owner", None)
            if owner is None or not shiboken6.isValid(owner):
                continue
            screen = owner.screen() if hasattr(owner, "screen") else None
            win = owner.window() if hasattr(owner, "window") else None
            handle = win.windowHandle() if (win is not None and shiboken6.isValid(win) and hasattr(win, "windowHandle")) else None
            if fallback_screen is None and screen is not None:
                fallback_screen = screen
            if fallback_handle is None and handle is not None:
                fallback_handle = handle
            if win is not None and shiboken6.isValid(win) and hasattr(win, "isActiveWindow") and win.isActiveWindow():
                if screen is not None:
                    active_screen = screen
                if handle is not None:
                    active_handle = handle
                break
        screen = active_screen or fallback_screen
        handle = active_handle or fallback_handle
        if screen is None and QGuiApplication.instance():
            screen = QGuiApplication.primaryScreen()
        return screen, handle

    def _sync_interval(self, timer: QTimer) -> None:
        screen, handle = self._resolve_active_screen()
        self._watch_window_handle(handle)
        rate = screen.refreshRate() if screen is not None else 0.0
        if not rate or rate <= 0.0:
            rate = 60.0
        target_fps = max(60.0, min(165.0, float(rate)))
        interval = max(6, min(16, round(1000.0 / target_fps)))
        if timer.interval() != interval:
            timer.setInterval(interval)
        self._last_screen_sync = time.perf_counter()

    def add(self, stepper, min_interval_ms: float = 0.0) -> None:
        if stepper not in self._items:
            self._items.append(stepper)
        min_sec = max(0.0, float(min_interval_ms) / 1000.0)
        key = id(stepper)
        if min_sec > 0.0:
            entry = self._throttle.get(key)
            if entry is None:
                self._throttle[key] = [min_sec, 0.0]
            else:
                entry[0] = min_sec
        else:
            self._throttle.pop(key, None)
        timer = self._ensure_timer()
        if timer is None:
            return
        if not timer.isActive():
            self._sync_interval(timer)
            self._last_time = time.perf_counter()
            timer.start()
        elif self._watched_handle is None:
            self._sync_interval(timer)

    def remove(self, stepper) -> None:
        self._throttle.pop(id(stepper), None)
        try:
            self._items.remove(stepper)
        except ValueError:
            pass
        if not self._items:
            self._watch_window_handle(None)
            if self._timer is not None and shiboken6.isValid(self._timer):
                self._timer.stop()

    def is_active(self) -> bool:
        return bool(self._items) and self._timer is not None and shiboken6.isValid(self._timer) and self._timer.isActive()

    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(0.050, max(0.0005, now - self._last_time))
        self._last_time = now
        if not self._items:
            self._watch_window_handle(None)
            if self._timer is not None and shiboken6.isValid(self._timer):
                self._timer.stop()
            return
        if (self._timer is not None and shiboken6.isValid(self._timer)
                and (now - self._last_screen_sync) >= self._SCREEN_SYNC_INTERVAL_SEC):
            self._sync_interval(self._timer)
        finished_ids = set()
        for item in list(self._items):
            key = id(item)
            step_dt = dt
            entry = self._throttle.get(key)
            if entry is not None:
                entry[1] += dt
                if entry[1] + 1e-6 < entry[0]:
                    continue
                step_dt = entry[1]
                entry[1] = 0.0
            if not item._advance(step_dt) and not getattr(item, "_running", False):
                finished_ids.add(key)
        if finished_ids:
            for key in finished_ids:
                self._throttle.pop(key, None)
            self._items = [item for item in self._items if id(item) not in finished_ids]
        if not self._items:
            self._watch_window_handle(None)
            if self._timer is not None and shiboken6.isValid(self._timer):
                self._timer.stop()


frame_clock = _FrameClock()


class Spring:
    """1D interruptible spring preserving live position and velocity on retarget."""

    def __init__(self, initial: float = 0.0, spec: SpringSpec = SPRING_FLUID,
                 on_update=None, on_rest=None, owner: QObject = None):
        self._value = float(initial)
        self._target = float(initial)
        self._velocity = 0.0
        self._spec = spec
        self._on_update = on_update
        self._on_rest = on_rest
        self._owner = owner
        self._running = False

    @property
    def value(self) -> float:
        return self._value

    @property
    def target(self) -> float:
        return self._target

    @property
    def velocity(self) -> float:
        return self._velocity

    @property
    def spec(self) -> SpringSpec:
        return self._spec

    def set_spec(self, spec: SpringSpec) -> None:
        self._spec = spec

    def is_running(self) -> bool:
        return self._running

    def stop(self) -> None:
        if self._running:
            self._running = False
            frame_clock.remove(self)
        self._velocity = 0.0

    def snap(self, value: float, *, notify: bool = True) -> None:
        self.stop()
        changed = self._value != float(value) or self._target != float(value)
        self._value = self._target = float(value)
        if notify and changed and self._on_update is not None:
            self._on_update(self._value)

    def set_target(self, target: float, *, velocity: float = None, add_velocity: float = 0.0,
                   snap: bool = False) -> None:
        target = float(target)
        self._target = target
        if velocity is not None:
            self._velocity = float(velocity)
        if add_velocity:
            self._velocity += float(add_velocity)

        if snap or should_skip_motion(self._owner if isinstance(self._owner, QObject) else None):
            was_running = self._running
            self.stop()
            changed = self._value != target
            self._value = target
            if changed and self._on_update is not None:
                self._on_update(self._value)
            if (changed or was_running) and self._on_rest is not None:
                self._on_rest()
            return

        spec = self._spec
        if abs(self._target - self._value) <= spec.epsilon and abs(self._velocity) <= spec.velocity_epsilon:
            self.stop()
            if self._value != target:
                self._value = target
                if self._on_update is not None:
                    self._on_update(self._value)
            return

        if not self._running:
            self._running = True
            frame_clock.add(self)

    def _advance(self, dt: float) -> bool:
        if self._owner is not None and not shiboken6.isValid(self._owner):
            self._running = False
            return False
        if not self._running:
            return False

        # If automation took focus mid-animation, finish immediately on this tick.
        if should_skip_motion(self._owner):
            self._running = False
            self._velocity = 0.0
            self._value = self._target
            if self._on_update is not None:
                self._on_update(self._value)
            if self._on_rest is not None:
                self._on_rest()
            return False

        spec = self._spec
        disp = self._value - self._target
        new_disp, new_vel = _solve_spring(disp, self._velocity, dt, spec.damping, spec.response)
        settled = abs(new_disp) <= spec.epsilon and abs(new_vel) <= spec.velocity_epsilon
        if settled:
            self._value = self._target
            self._velocity = 0.0
            self._running = False
        else:
            self._value = self._target + new_disp
            self._velocity = new_vel

        if self._on_update is not None:
            try:
                self._on_update(self._value)
            except RuntimeError:
                self._running = False
                return False

        if settled and self._on_rest is not None:
            try:
                self._on_rest()
            except RuntimeError:
                pass
        return not settled


class RectSpring:
    """4-channel velocity-continuous spring for ``QRectF`` indicators (Apple §3 independent axes)."""

    def __init__(self, spec: SpringSpec = SPRING_FLUID, on_update=None, on_rest=None, owner: QObject = None):
        self._spec = spec
        self._on_update = on_update
        self._on_rest = on_rest
        self._owner = owner
        self._initialized = False
        self._running = False
        # [x, y, w, h] state and velocities
        self._vals = [0.0, 0.0, 0.0, 0.0]
        self._targets = [0.0, 0.0, 0.0, 0.0]
        self._vels = [0.0, 0.0, 0.0, 0.0]

    def is_running(self) -> bool:
        return self._running

    def is_initialized(self) -> bool:
        return self._initialized

    def clear(self) -> None:
        self.stop()
        self._initialized = False

    def stop(self) -> None:
        if self._running:
            self._running = False
            frame_clock.remove(self)
        self._vels = [0.0, 0.0, 0.0, 0.0]

    def velocity(self) -> QPointF:
        return QPointF(self._vels[0], self._vels[1])

    def rect(self) -> QRectF | None:
        if not self._initialized:
            return None
        return QRectF(self._vals[0], self._vals[1], max(0.0, self._vals[2]), max(0.0, self._vals[3]))

    def snap(self, rect: QRectF) -> None:
        self.stop()
        self._vals = [rect.x(), rect.y(), rect.width(), rect.height()]
        self._targets = list(self._vals)
        self._initialized = True

    def _thresholds(self) -> tuple[float, float]:
        spec = self._spec
        return max(0.25, spec.epsilon), max(2.0, spec.velocity_epsilon)

    def set_target(self, rect: QRectF, *, animate: bool = True,
                   velocity: tuple[float, ...] | QPointF | None = None) -> None:
        target = [rect.x(), rect.y(), rect.width(), rect.height()]
        if not self._initialized or not animate or should_skip_motion(self._owner):
            changed = not self._initialized or self._vals != target
            self.snap(rect)
            if changed and self._on_update is not None:
                self._on_update(self.rect())
            return

        self._targets = target
        if velocity is not None:
            if isinstance(velocity, QPointF):
                self._vels[0] = float(velocity.x())
                self._vels[1] = float(velocity.y())
            else:
                vals = tuple(float(v) for v in velocity)
                if len(vals) == 2:
                    self._vels[0], self._vels[1] = vals
                elif len(vals) == 4:
                    self._vels = list(vals)
                else:
                    raise ValueError("velocity must be a QPointF, 2-tuple, or 4-tuple")
        pos_eps, vel_eps = self._thresholds()
        if all(abs(t - v) <= pos_eps and abs(vel) <= vel_eps
               for v, t, vel in zip(self._vals, self._targets, self._vels)):
            self.stop()
            if self._vals != target:
                self._vals = list(target)
                if self._on_update is not None:
                    self._on_update(self.rect())
            return

        if not self._running:
            self._running = True
            frame_clock.add(self)

    def _advance(self, dt: float) -> bool:
        if self._owner is not None and not shiboken6.isValid(self._owner):
            self._running = False
            return False
        if not self._running:
            return False
        if should_skip_motion(self._owner):
            self._running = False
            self._vels = [0.0, 0.0, 0.0, 0.0]
            self._vals = list(self._targets)
            if self._on_update is not None:
                self._on_update(self.rect())
            if self._on_rest is not None:
                self._on_rest()
            return False

        spec = self._spec
        pos_eps, vel_eps = self._thresholds()
        all_settled = True
        for i in range(4):
            disp = self._vals[i] - self._targets[i]
            nd, nv = _solve_spring(disp, self._vels[i], dt, spec.damping, spec.response)
            if abs(nd) <= pos_eps and abs(nv) <= vel_eps:
                self._vals[i] = self._targets[i]
                self._vels[i] = 0.0
            else:
                self._vals[i] = self._targets[i] + nd
                self._vels[i] = nv
                all_settled = False

        if all_settled:
            self._running = False

        if self._on_update is not None:
            try:
                self._on_update(self.rect())
            except RuntimeError:
                self._running = False
                return False

        if all_settled and self._on_rest is not None:
            try:
                self._on_rest()
            except RuntimeError:
                pass
        return not all_settled
