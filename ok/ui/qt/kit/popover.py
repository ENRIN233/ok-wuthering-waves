import shiboken6
from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QPainter, QPixmap, QRegion
from PySide6.QtWidgets import QApplication, QFrame, QWidget

from ok.ui.qt.kit.spring import Spring, SpringSpec, should_skip_motion
from ok.ui.qt.kit.surface import paint_ambient_shadow
from ok.ui.qt.kit.theme import theme

# Tactile macOS Control Center entrance (~3.1% velvet cushion, zero dead tail) and decisive over-targeted exit.
_POPOVER_SPRING_ENTER = SpringSpec(damping=0.74, response=0.24, epsilon=0.004, velocity_epsilon=0.08)
_POPOVER_SPRING_EXIT = SpringSpec(damping=1.0, response=0.30, epsilon=0.002, velocity_epsilon=0.02)
_EXIT_SPRING_TARGET = -0.22
_EXIT_CUTOFF_P = 0.015
_ENTER_START_OP = 0.52
_PULL_OFFSET_ENTER_PX = 28.0
_PULL_OFFSET_EXIT_PX = 32.0
_SCALE_X_START = 0.94
_SCALE_Y_START = 0.82


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _tissue_geometry(card_rect: QRectF, progress: float, *, from_top: bool,
                     closing: bool = False) -> tuple[QRectF, float, float, float]:
    """Return ``(transformed_rect, sx, sy, dy)`` for an enter or exit tissue-pull frame."""
    p = max(0.0, float(progress))
    sx = _SCALE_X_START + (1.0 - _SCALE_X_START) * p
    sy = _SCALE_Y_START + (1.0 - _SCALE_Y_START) * p
    pull = _PULL_OFFSET_EXIT_PX if closing else _PULL_OFFSET_ENTER_PX
    dy = (-pull if from_top else pull) * (1.0 - p)
    anchor_x = card_rect.center().x()
    anchor_y = card_rect.top() if from_top else card_rect.bottom()
    w = card_rect.width() * sx
    h = card_rect.height() * sy
    left = anchor_x - w * 0.5
    top = (anchor_y + dy) if from_top else (anchor_y + dy - h)
    return QRectF(left, top, w, h), sx, sy, dy


class _FloatingShadow(QWidget):
    """Mouse-transparent sibling underlay painting a cached 9-slice ambient shadow."""

    PAD = 24

    def __init__(self, target: QWidget, radius: float = 14.0):
        super().__init__(target.parentWidget())
        self._target = target
        self._radius = radius
        self._opacity = 1.0
        self._has_geo = False
        self._last_card_rect: QRectF | None = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def sync(self, opacity: float = 1.0, override_rect: QRectF | None = None) -> None:
        if not shiboken6.isValid(self._target):
            self.hide()
            return
        parent = self._target.parentWidget()
        reparented = False
        if parent is not None and self.parentWidget() is not parent:
            self.setParent(parent)
            reparented = True
            self._has_geo = False
        new_opacity = max(0.0, min(1.0, opacity))
        opacity_changed = abs(new_opacity - self._opacity) > 1e-4
        self._opacity = new_opacity
        if not self._target.isVisible() or self._opacity <= 0.02:
            self.hide()
            return
        pad = self.PAD
        if override_rect is not None:
            card_geo = override_rect.toAlignedRect()
            card_changed = (self._last_card_rect != override_rect)
            self._last_card_rect = QRectF(override_rect)
        else:
            card_geo = self._target.geometry()
            card_changed = self._last_card_rect is not None
            self._last_card_rect = None
        geo = card_geo.adjusted(-pad, -pad, pad, pad + 6)
        was_hidden = not self.isVisible()
        size_changed = (not self._has_geo) or (self.size() != geo.size())
        if size_changed:
            self.setGeometry(geo)
            self._has_geo = True
        elif self.pos() != geo.topLeft():
            self.move(geo.topLeft())
        if was_hidden:
            self.show()
        if was_hidden or reparented:
            self.stackUnder(self._target)
        if was_hidden or reparented or size_changed or opacity_changed or card_changed:
            self.update()

    def paintEvent(self, _event) -> None:
        if not shiboken6.isValid(self._target) or self._opacity <= 0.02:
            return
        painter = QPainter(self)
        pad = self.PAD
        if self._last_card_rect is not None:
            origin = self.geometry().topLeft()
            card_rect = self._last_card_rect.translated(-origin.x(), -origin.y())
        else:
            card_rect = QRectF(pad, pad, self._target.width(), self._target.height())
        base_alpha = 96 if theme.is_dark() else 46
        paint_ambient_shadow(
            painter,
            card_rect,
            self._radius,
            spread=20,
            alpha=base_alpha,
            opacity=self._opacity,
            y_offset=6.0,
        )


class _PopoverRevealOverlay(QWidget):
    """Ephemeral sibling overlay driving tissue-pull elastic scale from the anchor edge.

    Clips cleanly at the anchor seam so the frosted popover slides right out from behind
    the triggering capsule/button with zero ``QGraphicsOpacityEffect`` offscreen buffers.
    """

    def __init__(self, target: QWidget):
        super().__init__(target.parentWidget())
        self._target = target
        self._snap: QPixmap | None = None
        self._card_rect = QRectF()
        self._seam_y = 0.0
        self._from_top = True
        self._progress = 1.0
        self._opacity = 1.0
        self._closing = False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def _compute_bounds(self, parent: QWidget) -> QRect:
        # Restrict overlay strictly to the animated popover envelope (cuts Qt dirty repaint area ~79%).
        r_lo, *_ = _tissue_geometry(self._card_rect, 0.0, from_top=self._from_top, closing=True)
        r_hi, *_ = _tissue_geometry(self._card_rect, 1.06, from_top=self._from_top, closing=False)
        env = self._card_rect.united(r_lo).united(r_hi).adjusted(-6.0, -6.0, 6.0, 6.0)
        if self._from_top:
            env.setTop(max(env.top(), self._seam_y))
        else:
            env.setBottom(min(env.bottom(), self._seam_y))
        return env.toAlignedRect().intersected(parent.rect())

    def start(self, snap: QPixmap, card_rect: QRectF, *, seam_y: float, from_top: bool,
              progress: float = 0.0, opacity: float = 1.0, closing: bool = False) -> None:
        parent = self._target.parentWidget()
        if parent is None or not shiboken6.isValid(parent):
            return
        if self.parentWidget() is not parent:
            self.setParent(parent)
        self._snap = snap
        self._card_rect = QRectF(card_rect)
        self._seam_y = float(seam_y)
        self._from_top = bool(from_top)
        self._progress = max(0.0, float(progress))
        self._opacity = max(0.0, min(1.0, float(opacity)))
        self._closing = bool(closing)
        self.setGeometry(self._compute_bounds(parent))
        self.show()
        self.raise_()
        self.update()

    def update_bounds(self, card_rect: QRectF, *, seam_y: float, from_top: bool) -> None:
        self._card_rect = QRectF(card_rect)
        self._seam_y = float(seam_y)
        self._from_top = bool(from_top)
        parent = self.parentWidget()
        if parent is not None and shiboken6.isValid(parent):
            self.setGeometry(self._compute_bounds(parent))
        self.update()

    def set_frame(self, progress: float, opacity: float, *, closing: bool = False) -> None:
        self._progress = max(0.0, float(progress))
        self._opacity = max(0.0, min(1.0, float(opacity)))
        self._closing = bool(closing)
        self.update()

    def clear(self) -> None:
        self._snap = None
        self.hide()

    def paintEvent(self, _event) -> None:
        if self._snap is None or self._snap.isNull() or self._opacity <= 0.005:
            return
        _trect, sx, sy, dy = _tissue_geometry(
            self._card_rect, self._progress, from_top=self._from_top, closing=self._closing
        )
        ox = float(self.x())
        oy = float(self.y())
        anchor_x = self._card_rect.center().x() - ox
        anchor_y = (self._card_rect.top() if self._from_top else self._card_rect.bottom()) - oy

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setOpacity(self._opacity)
        painter.translate(anchor_x, anchor_y + dy)
        painter.scale(sx, sy)
        painter.translate(-anchor_x, -anchor_y)
        painter.drawPixmap(QPoint(round(self._card_rect.left() - ox), round(self._card_rect.top() - oy)), self._snap)
        painter.end()


class Popover(QFrame):
    """A floating glass card inside its window, anchored to a trigger widget.

    Uses zero ``QGraphicsOpacityEffect`` offscreen buffers; springs smoothly from
    the anchor direction and reverses cleanly if dismissed or re-toggled mid-flight.
    """

    closed = Signal()
    closing = Signal()

    def __init__(self, parent: QWidget):
        window = parent.window()
        super().__init__(window)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._anchor = None
        self._above = True
        self._active_above = True
        self._gap = 8
        self._target_x = 0
        self._target_y = 0
        self._seam_y = 0.0
        self._closing = False
        self._animating = False
        self._last_p = 1.0
        self._last_op = 1.0
        self._phase_start_p = 0.0
        self._phase_start_op = _ENTER_START_OP
        self._filter_installed = False
        self._shadow = _FloatingShadow(self, radius=14.0)
        self._reveal = _PopoverRevealOverlay(self)
        self._spring = Spring(
            1.0,
            _POPOVER_SPRING_ENTER,
            on_update=self._on_spring_step,
            on_rest=self._on_spring_rest,
            owner=self,
        )
        theme.install(self)
        self.hide()

    def _prepare_before_reveal(self) -> None:
        """Hook for subclasses (e.g. frosted glass backdrop grab) right before snapshotting."""

    def _capture_snapshot(self) -> QPixmap | None:
        if self.width() <= 1 or self.height() <= 1:
            return None
        dpr = max(1.0, float(self.devicePixelRatioF() or 1.0))
        snap = QPixmap(max(1, round(self.width() * dpr)), max(1, round(self.height() * dpr)))
        snap.setDevicePixelRatio(dpr)
        snap.fill(Qt.GlobalColor.transparent)
        try:
            self.render(snap, QPoint(0, 0), QRegion(self.rect()), QWidget.RenderFlag.DrawChildren)
        except Exception:
            return None
        return None if snap.isNull() else snap

    def _compute_seam_y(self) -> float:
        window = self.parentWidget()
        if self._anchor is None or window is None or not shiboken6.isValid(self._anchor):
            return float(self._target_y + self.height() if self._active_above else self._target_y)
        tl = self._anchor.mapTo(window, QPoint(0, 0))
        if self._active_above:
            return float(tl.y() + 2)
        return float(tl.y() + self._anchor.height() - 3)

    def _eval_opacity(self, p: float) -> float:
        if self._closing:
            # C1-continuous fade right to 0.00 before hide(), anchored at interrupt start_op (zero jump/pop).
            denom = max(0.05, self._phase_start_p)
            return self._phase_start_op * _smoothstep(p / denom)
        # On enter, ramp smoothly with C1 smoothstep so it materializes cleanly without ghosting past ~52ms.
        span = max(0.18, (1.0 - self._phase_start_p) * 0.42)
        t = (p - self._phase_start_p) / span
        return self._phase_start_op + (1.0 - self._phase_start_op) * _smoothstep(t)

    def _on_spring_step(self, value: float) -> None:
        raw_v = float(value)
        if self._closing and raw_v <= _EXIT_CUTOFF_P:
            self._last_p = 0.0
            self._last_op = 0.0
            self._spring.stop()
            self._finalize_close()
            return
        p = max(0.0, raw_v)
        op = self._eval_opacity(p)
        self._last_p = p
        self._last_op = op
        from_top = not self._active_above
        card_rect = QRectF(self._target_x, self._target_y, self.width(), self.height())
        if self._animating and shiboken6.isValid(self._reveal) and self._reveal.isVisible():
            self._reveal.set_frame(p, op, closing=self._closing)
            trect, _sx, _sy, _dy = _tissue_geometry(card_rect, p, from_top=from_top, closing=self._closing)
            if shiboken6.isValid(self._shadow):
                sh_op = op if self._closing else min(1.0, p * 1.25)
                self._shadow.sync(sh_op, override_rect=trect)
                self._shadow.stackUnder(self._reveal)
            return
        direction = 1 if self._active_above else -1
        self.move(self._target_x, round(self._target_y + direction * (1.0 - min(1.0, p)) * 6.0))
        if shiboken6.isValid(self._shadow):
            self._shadow.sync(min(1.0, op))

    def _on_spring_rest(self) -> None:
        if self._closing:
            self._last_p = 0.0
            self._last_op = 0.0
            self._animating = False
            if shiboken6.isValid(self._reveal):
                self._reveal.clear()
            self._finalize_close()
        else:
            self._last_p = 1.0
            self._last_op = 1.0
            self._animating = False
            if shiboken6.isValid(self._reveal):
                self._reveal.clear()
            self.move(self._target_x, self._target_y)
            self.raise_()
            if shiboken6.isValid(self._shadow):
                self._shadow.sync(1.0)
                self._shadow.stackUnder(self)

    def popup(self, anchor: QWidget, above: bool = True, gap: int = 8) -> None:
        """Show anchored to ``anchor``, emerging smoothly like a tissue pulled from the trigger."""
        was_closing = self._closing
        was_animating = self._animating
        self._closing = False
        self._anchor = anchor
        self._above = above
        self._gap = gap
        window = anchor.window()
        if self.parentWidget() is not window:
            self.setParent(window)
            if shiboken6.isValid(self._shadow):
                self._shadow.setParent(window)
                self._shadow._has_geo = False
            if shiboken6.isValid(self._reveal):
                self._reveal.setParent(window)
        self.reposition()
        self._prepare_before_reveal()
        self._seam_y = self._compute_seam_y()

        # Seamless velocity-continuous reversal when re-opened while pulling shut.
        if was_closing and was_animating and shiboken6.isValid(self._reveal) and self._reveal.isVisible():
            self._phase_start_p = max(0.0, min(0.95, self._last_p))
            self._phase_start_op = max(0.0, min(1.0, self._last_op))
            self._spring.set_spec(_POPOVER_SPRING_ENTER)
            self._spring.set_target(1.0)
            self.setFocus()
            self._install_event_filter()
            return

        self.show()
        self.setFocus()
        self._install_event_filter()

        if should_skip_motion(self):
            self._animating = False
            self._last_p = 1.0
            self._last_op = 1.0
            if shiboken6.isValid(self._reveal):
                self._reveal.clear()
            self.move(self._target_x, self._target_y)
            self.raise_()
            self._spring.snap(1.0, notify=False)
            if shiboken6.isValid(self._shadow):
                self._shadow.sync(1.0)
                self._shadow.stackUnder(self)
            return

        snap = self._capture_snapshot()
        if snap is None or not shiboken6.isValid(self._reveal):
            self._animating = False
            self._last_p = 1.0
            self._last_op = 1.0
            self.move(self._target_x, self._target_y)
            self.raise_()
            self._spring.snap(1.0, notify=False)
            if shiboken6.isValid(self._shadow):
                self._shadow.sync(1.0)
                self._shadow.stackUnder(self)
            return

        card_rect = QRectF(self._target_x, self._target_y, self.width(), self.height())
        # Park the real focused widget off-edge inside the window (keeps focus & Esc active, zero hideEvent).
        self.move(-self.width() - 40, self._target_y)
        self._animating = True
        self._phase_start_p = 0.0
        self._phase_start_op = _ENTER_START_OP
        self._last_p = 0.0
        self._last_op = _ENTER_START_OP
        self._reveal.start(snap, card_rect, seam_y=self._seam_y, from_top=(not self._active_above),
                           progress=0.0, opacity=_ENTER_START_OP, closing=False)
        trect, _sx, _sy, _dy = _tissue_geometry(card_rect, 0.0, from_top=(not self._active_above), closing=False)
        if shiboken6.isValid(self._shadow):
            self._shadow.sync(0.0, override_rect=trect)
            self._shadow.stackUnder(self._reveal)
        self._spring.set_spec(_POPOVER_SPRING_ENTER)
        self._spring.snap(0.0, notify=False)
        self._spring.set_target(1.0)

    def _install_event_filter(self) -> None:
        if self._filter_installed:
            return
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
            self._filter_installed = True

    def _remove_event_filter(self) -> None:
        if not self._filter_installed:
            return
        self._filter_installed = False
        app = QApplication.instance()
        if app is not None and shiboken6.isValid(self):
            app.removeEventFilter(self)

    def reposition(self) -> None:
        """Re-measure and re-place the popover, e.g. after its content changed."""
        if self._anchor is None:
            return
        window = self.parentWidget()
        layout = self.layout()
        if layout is not None:
            self._activate_subtree(self)
            height = layout.totalHeightForWidth(self.width()) if layout.hasHeightForWidth() \
                else layout.totalSizeHint().height()
            self.resize(self.width(), min(height, window.height() - 16))
        else:
            self.adjustSize()
        top_left = self._anchor.mapTo(window, QPoint(0, 0))
        x = max(8, min(top_left.x(), window.width() - self.width() - 8))
        space_above = max(0, top_left.y() - self._gap - 8)
        space_below = max(0, window.height() - (top_left.y() + self._anchor.height() + self._gap) - 8)
        use_above = self._above
        if use_above and self.height() > space_above and space_below > space_above:
            use_above = False
        elif not use_above and self.height() > space_below and space_above > space_below:
            use_above = True
        self._active_above = use_above
        if use_above:
            y = top_left.y() - self.height() - self._gap
        else:
            y = top_left.y() + self._anchor.height() + self._gap
        self._target_x = x
        self._target_y = max(8, min(y, window.height() - self.height() - 8))
        self._seam_y = self._compute_seam_y()
        if self._animating:
            self.move(-self.width() - 40, self._target_y)
            if shiboken6.isValid(self._reveal) and self._reveal.isVisible():
                self._reveal.update_bounds(
                    QRectF(self._target_x, self._target_y, self.width(), self.height()),
                    seam_y=self._seam_y,
                    from_top=(not self._active_above),
                )
            return
        self.move(self._target_x, self._target_y)
        if self.isVisible() and not self._spring.is_running():
            self._shadow.sync(1.0)

    @staticmethod
    def _activate_subtree(widget: QWidget) -> None:
        # Ensure newly created children (e.g. pickChip / pickHead) are polished and
        # activate deepest visible layouts first so nested FlowLayout / chip bars
        # never feed stale 0px heights to outer popovers.
        widget.ensurePolished()
        lay = widget.layout()
        if lay is None:
            return
        for idx in range(lay.count()):
            child = lay.itemAt(idx).widget()
            if child is not None and not child.isHidden():
                Popover._activate_subtree(child)
        lay.invalidate()
        lay.activate()

    def toggle(self, anchor: QWidget, above: bool = True) -> None:
        if self.isVisible() and not self._closing:
            self.dismiss()
        else:
            self.popup(anchor, above)

    def dismiss(self) -> None:
        """Continuous decisive exit pulling the card back into its anchor and fading cleanly to 0."""
        if not self.isVisible() or self._closing:
            return
        if should_skip_motion(self):
            self.close_popover()
            return
        self._closing = True
        self.closing.emit()
        if not self._animating:
            snap = self._capture_snapshot()
            if snap is not None and shiboken6.isValid(self._reveal):
                self._seam_y = self._compute_seam_y()
                card_rect = QRectF(self._target_x, self._target_y, self.width(), self.height())
                self.move(-self.width() - 40, self._target_y)
                self._animating = True
                self._phase_start_p = 1.0
                self._phase_start_op = 1.0
                self._last_p = 1.0
                self._last_op = 1.0
                self._reveal.start(snap, card_rect, seam_y=self._seam_y,
                                   from_top=(not self._active_above), progress=1.0, opacity=1.0, closing=True)
                if shiboken6.isValid(self._shadow):
                    self._shadow.stackUnder(self._reveal)
                self._spring.snap(1.0, notify=False)
            else:
                self._finalize_close()
                return
        else:
            # Capture exact live progress/opacity so mid-open cancellation has zero discontinuity.
            self._phase_start_p = max(0.05, self._last_p)
            self._phase_start_op = max(0.0, min(1.0, self._last_op))
        # Over-target past 0.0 so the card glides decisively through the seam with zero asymptotic stall.
        self._spring.set_spec(_POPOVER_SPRING_EXIT)
        self._spring.set_target(_EXIT_SPRING_TARGET)
        if not self._spring.is_running() and self._closing:
            self._finalize_close()

    def close_popover(self) -> None:
        """Immediate synchronous close (safe for teardown and programmatic callers)."""
        self._closing = False
        self._animating = False
        self._spring.stop()
        if shiboken6.isValid(self._reveal):
            self._reveal.clear()
        self._finalize_close()

    def _finalize_close(self) -> None:
        self._closing = False
        self._animating = False
        self._remove_event_filter()
        if shiboken6.isValid(self._reveal):
            self._reveal.clear()
        if shiboken6.isValid(self._shadow):
            self._shadow.hide()
        if not self.isVisible():
            return
        self.hide()
        self.move(self._target_x, self._target_y)
        self.closed.emit()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._remove_event_filter()
        self._animating = False
        if shiboken6.isValid(self._reveal):
            self._reveal.clear()
        if shiboken6.isValid(self._shadow):
            self._shadow.hide()

    def closeEvent(self, event) -> None:
        self._remove_event_filter()
        super().closeEvent(event)

    def eventFilter(self, watched, event) -> bool:
        if not self.isVisible() or self._closing:
            return False
        etype = event.type()
        if watched is self.parentWidget() and etype == QEvent.Type.Resize:
            self.reposition()
            return False
        if etype in (QEvent.Type.WindowDeactivate, QEvent.Type.ApplicationDeactivate):
            if watched is self.parentWidget() or etype == QEvent.Type.ApplicationDeactivate:
                self.dismiss()
            return False
        if etype == QEvent.Type.MouseButtonPress and isinstance(watched, QWidget) and watched.isWindow() is False:
            if not self._contains(watched) and not self._is_anchor(watched) and not self._is_own_popup(watched):
                self.dismiss()
        return False

    def _contains(self, widget: QWidget) -> bool:
        return widget is self or self.isAncestorOf(widget)

    def _is_anchor(self, widget: QWidget) -> bool:
        anchor = self._anchor
        return anchor is not None and (widget is anchor or anchor.isAncestorOf(widget))

    def _is_own_popup(self, widget: QWidget) -> bool:
        window = widget.window()
        parent = window.parentWidget() if window is not None else None
        return parent is not None and self._contains(parent)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.dismiss()
        else:
            super().keyPressEvent(event)
