"""Theme state, color tokens and stylesheet installation for the kit.

A single :data:`theme` manager owns the current mode (light, dark or
following the system) and the accent color. Widgets read colors through
:meth:`ThemeManager.color` when they paint, and roots registered with
:meth:`ThemeManager.install` receive the generated stylesheet whenever the
theme changes. Installing on a root widget instead of the application keeps
the kit from restyling widgets that are not part of it.
"""

import sys
import weakref
from enum import Enum

import shiboken6
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QFontDatabase, QGuiApplication, QPalette


class Theme(Enum):
    LIGHT = "light"
    DARK = "dark"
    AUTO = "auto"


DEFAULT_ACCENT = "#7C5CFF"

FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI", "PingFang SC", sans-serif'
# Put Noto Sans SC first when installed so Qt DirectWrite selects true Medium (500)
# instead of dropping 500 to 400 or jumping 600 to heavy YaHei Bold (700).
FONT_FAMILY_NOTO = '"Noto Sans SC", "Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI", "PingFang SC", sans-serif'
MONO_FONT_FAMILY = '"Cascadia Mono", "JetBrains Mono", Consolas, monospace'

DARK_TOKENS = {
    "window": "#0D0E14",
    "sidebar": "#0A0B10",
    "surface": "#151720",
    "surface_alt": "#1A1D28",
    "elevated": "#1E2230",
    "inset": "#101219",
    "control": "#202330",
    "control_hover": "#2A2E3F",
    "control_pressed": "#191C27",
    "border": "#242836",
    "border_strong": "#33384C",
    "separator": "#1E212E",
    "specular": "rgba(255, 255, 255, 22)",
    "text": "#F2F3F7",
    "text_secondary": "#A4A9B9",
    "text_tertiary": "#7F8598",
    "text_disabled": "#585D70",
    "switch_off": "#484D60",
    "scrim": "rgba(4, 5, 10, 152)",
    "shadow": "#000000",
    "success": "#4ADE80",
    "warning": "#F6BE4F",
    "danger": "#FB7185",
}

LIGHT_TOKENS = {
    "window": "#F3F4F8",
    "sidebar": "#EAECEF",
    "surface": "#FFFFFF",
    "surface_alt": "#F8F9FC",
    "elevated": "#FFFFFF",
    "inset": "#F4F5FA",
    "control": "#FFFFFF",
    "control_hover": "#EEF0F6",
    "control_pressed": "#E4E7F0",
    "border": "#E1E4ED",
    "border_strong": "#CFD4E1",
    "separator": "#E7E9F0",
    "specular": "rgba(255, 255, 255, 225)",
    "text": "#14151A",
    "text_secondary": "#525665",
    "text_tertiary": "#717688",
    "text_disabled": "#A1A6B5",
    "switch_off": "#8D92A0",
    "scrim": "rgba(15, 18, 28, 96)",
    "shadow": "#000000",
    "success": "#16803C",
    "warning": "#9A6700",
    "danger": "#C81E3A",
}


class Backdrop(Enum):
    """The DWM material drawn behind kit windows."""

    NONE = "none"
    MICA = "mica"
    ACRYLIC = "acrylic"


# With a backdrop only the window frame (title bar, run bar, sidebar) shows the
# material, under one tint of the sidebar color at this opacity. Page content
# sits on an opaque layer (see ContentLayer), so cards, inputs and text keep
# their normal colors. Acrylic shows whatever is behind the window, so it gets
# a stronger tint than Mica to keep the frame readable.
BACKDROP_TINT = {
    (Backdrop.MICA, False): 0.35, (Backdrop.MICA, True): 0.45,
    (Backdrop.ACRYLIC, False): 0.8, (Backdrop.ACRYLIC, True): 0.65,
}

MICA_MIN_BUILD = 22000  # Windows 11 21H2, through an undocumented attribute
SYSTEMBACKDROP_MIN_BUILD = 22523  # DWMWA_SYSTEMBACKDROP_TYPE (Mica and Acrylic)


def _windows_build() -> int:
    return sys.getwindowsversion().build if sys.platform == "win32" else 0


def backdrop_supported(backdrop) -> bool:
    """Whether DWM on this system can draw ``backdrop``."""

    backdrop = Backdrop(backdrop)
    if backdrop == Backdrop.NONE:
        return True
    if backdrop == Backdrop.MICA:
        return _windows_build() >= MICA_MIN_BUILD
    return _windows_build() >= SYSTEMBACKDROP_MIN_BUILD


def supported_backdrops() -> list:
    return [backdrop for backdrop in Backdrop if backdrop_supported(backdrop)]


def _channel(value: float) -> float:
    value /= 255
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def relative_luminance(color: QColor) -> float:
    return 0.2126 * _channel(color.red()) + 0.7152 * _channel(color.green()) + 0.0722 * _channel(color.blue())


def contrast_ratio(a: QColor, b: QColor) -> float:
    la, lb = relative_luminance(a), relative_luminance(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


def readable_accent(accent: QColor, minimum: float = 4.5) -> QColor:
    """Darken ``accent`` until white text on it reaches ``minimum`` contrast."""

    white = QColor("#FFFFFF")
    color = QColor(accent)
    for _ in range(40):
        if contrast_ratio(color, white) >= minimum:
            return color
        h, s, l, a = color.getHslF()
        color = QColor.fromHslF(h, s, max(0.0, l - 0.025), a)
    return color


def rgba(color: QColor, alpha: float) -> str:
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {round(alpha * 255)})"


class ThemeManager(QObject):
    """Current theme and accent, plus the roots that receive the stylesheet."""

    changed = Signal()

    def __init__(self):
        super().__init__()
        self._mode = Theme.AUTO
        self._accent = QColor(DEFAULT_ACCENT)
        self._roots = []
        self._watching_system = False
        self._backdrop = Backdrop.NONE
        self._motion_mode = "fluid"
        self._has_noto_sc_cache = None
        self._is_dark_cache = None
        self._accent_cache = None
        self._tokens_cache = None
        self._colors_cache = {}
        self._stylesheet_cache = None
        self._palette_cache = None

    def _invalidate_cache(self) -> None:
        self._is_dark_cache = None
        self._accent_cache = None
        self._tokens_cache = None
        self._colors_cache.clear()
        self._stylesheet_cache = None
        self._palette_cache = None

    @property
    def mode(self) -> Theme:
        return self._mode

    def backdrop(self) -> Backdrop:
        """The material kit windows draw on; NONE when unsupported."""

        return self._backdrop

    def set_backdrop(self, backdrop) -> None:
        backdrop = Backdrop(backdrop)
        # Windows 11 before 22H2 has Mica but no Acrylic; older systems have neither.
        if backdrop == Backdrop.ACRYLIC and not backdrop_supported(backdrop):
            backdrop = Backdrop.MICA
        if not backdrop_supported(backdrop):
            backdrop = Backdrop.NONE
        if backdrop == self._backdrop:
            return
        self._backdrop = backdrop
        self._refresh()

    def background(self, name: str) -> QColor:
        """The fill for a window-level background, adjusted for the backdrop.

        ``window``: the whole window (under the frame); ``sidebar``: the frame
        parts (sidebar, title bar, run bar); ``layer``: the panel page content
        sits on. Without a backdrop these are the plain tokens, and the layer is
        transparent so the window color shows.
        """

        if self._backdrop == Backdrop.NONE:
            return QColor(0, 0, 0, 0) if name == "layer" else self.color(name)
        if name == "layer":
            return self.color("window")
        if name == "sidebar":
            return QColor(0, 0, 0, 0)
        return self.frame_tint(self._backdrop)

    def frame_tint(self, backdrop) -> QColor:
        """The tint laid over ``backdrop`` in the window frame."""

        color = self.color("sidebar")
        color.setAlphaF(BACKDROP_TINT[(Backdrop(backdrop), self.is_dark())])
        return color

    def _has_noto_sc(self) -> bool:
        if self._has_noto_sc_cache is None:
            if QGuiApplication.instance() is None:
                return False
            fams = QFontDatabase.families()
            if not fams:
                # Offscreen font db may return empty before platform fonts load; do not pin False forever.
                return False
            self._has_noto_sc_cache = "Noto Sans SC" in fams
        return self._has_noto_sc_cache

    def font_family(self) -> str:
        return FONT_FAMILY_NOTO if self._has_noto_sc() else FONT_FAMILY

    def strong_weight(self) -> int:
        """Crisp medium weight for dense CJK strokes when Noto Sans SC is available."""
        return 500 if self._has_noto_sc() else 600

    def motion_mode(self) -> str:
        return self._motion_mode

    def reduced_motion(self) -> bool:
        return self._motion_mode == "reduced"

    def set_motion_mode(self, mode: str) -> None:
        normalized = "reduced" if str(mode).lower() == "reduced" else "fluid"
        if normalized == self._motion_mode:
            return
        self._motion_mode = normalized
        self.changed.emit()

    def set_all(self, mode=None, backdrop=None, accent=None, motion=None) -> None:
        """Apply theme mode, backdrop, accent and motion mode together with a single refresh."""
        changed = False
        if mode is not None:
            mode = Theme(mode)
            if mode != self._mode:
                self._mode = mode
                self._watch_system()
                changed = True
        if backdrop is not None:
            backdrop = Backdrop(backdrop)
            if backdrop == Backdrop.ACRYLIC and not backdrop_supported(backdrop):
                backdrop = Backdrop.MICA
            if not backdrop_supported(backdrop):
                backdrop = Backdrop.NONE
            if backdrop != self._backdrop:
                self._backdrop = backdrop
                changed = True
        if accent is not None:
            color = QColor(accent)
            if color.isValid() and color != self._accent:
                self._accent = color
                changed = True
        if motion is not None:
            normalized = "reduced" if str(motion).lower() == "reduced" else "fluid"
            if normalized != self._motion_mode:
                self._motion_mode = normalized
                changed = True
        if changed:
            self._refresh()

    def set_theme(self, mode: Theme) -> None:
        mode = Theme(mode)
        if mode == self._mode:
            return
        self._mode = mode
        self._watch_system()
        self._refresh()

    def is_dark(self) -> bool:
        if self._is_dark_cache is None:
            if self._mode == Theme.AUTO:
                hints = QGuiApplication.styleHints() if QGuiApplication.instance() else None
                self._is_dark_cache = bool(hints and hints.colorScheme() == Qt.ColorScheme.Dark)
            else:
                self._is_dark_cache = self._mode == Theme.DARK
        return self._is_dark_cache

    def accent(self) -> QColor:
        """The accent as used for fills behind white text in this theme."""

        if self._accent_cache is None:
            self._accent_cache = QColor(self._accent) if self.is_dark() else readable_accent(self._accent)
        return QColor(self._accent_cache)

    def set_accent(self, color) -> None:
        color = QColor(color)
        if not color.isValid() or color == self._accent:
            return
        self._accent = color
        self._refresh()

    def _tokens_view(self) -> dict:
        if self._tokens_cache is None:
            self._tokens_cache = DARK_TOKENS if self.is_dark() else LIGHT_TOKENS
        return self._tokens_cache

    def tokens(self) -> dict:
        return dict(self._tokens_view())

    def color(self, name: str) -> QColor:
        if name == "accent":
            return self.accent()
        if name == "on_accent":
            return QColor("#FFFFFF")
        cached = self._colors_cache.get(name)
        if cached is None:
            value = self._tokens_view()[name]
            if value.startswith("rgba"):
                r, g, b, a = (int(part) for part in value[5:-1].split(","))
                cached = QColor(r, g, b, a)
            else:
                cached = QColor(value)
            self._colors_cache[name] = cached
        return QColor(cached)

    def install(self, root) -> None:
        """Apply the kit stylesheet to ``root`` now and on every theme change.

        ``root`` is a top-level kit widget, or the ``QApplication`` once the
        whole app uses the kit.
        """

        self._watch_system()
        if not any(ref() is root for ref in self._roots):
            self._roots.append(weakref.ref(root))
        self._apply(root)

    def uninstall(self, root) -> None:
        self._roots = [ref for ref in self._live_roots() if ref() is not root]

    def _live_roots(self) -> list:
        # A root's Python wrapper can outlive its deleted C++ widget.
        return [ref for ref in self._roots if ref() is not None and shiboken6.isValid(ref())]

    def stylesheet(self) -> str:
        if self._stylesheet_cache is None:
            from ok.ui.qt.kit.qss import build_stylesheet
            self._stylesheet_cache = build_stylesheet(self)
        return self._stylesheet_cache

    def palette(self) -> QPalette:
        if self._palette_cache is None:
            palette = QPalette()
            roles = {
                QPalette.ColorRole.Window: "window",
                QPalette.ColorRole.WindowText: "text",
                QPalette.ColorRole.Base: "control",
                QPalette.ColorRole.AlternateBase: "surface_alt",
                QPalette.ColorRole.Text: "text",
                QPalette.ColorRole.Button: "control",
                QPalette.ColorRole.ButtonText: "text",
                QPalette.ColorRole.ToolTipBase: "surface_alt",
                QPalette.ColorRole.ToolTipText: "text",
                QPalette.ColorRole.PlaceholderText: "text_tertiary",
            }
            for role, token in roles.items():
                palette.setColor(role, self.color(token))
            palette.setColor(QPalette.ColorRole.Highlight, self.accent())
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
            link = self.accent().lighter(125) if self.is_dark() else self.accent()
            if contrast_ratio(link, self.color("surface_alt")) < 4.5:
                link = self.color("text")
            palette.setColor(QPalette.ColorRole.Link, link)
            palette.setColor(QPalette.ColorRole.LinkVisited, link)
            palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, self.color("text_disabled"))
            palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, self.color("text_disabled"))
            palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, self.color("text_disabled"))
            self._palette_cache = palette
        return QPalette(self._palette_cache)

    def _apply(self, root) -> None:
        root.setPalette(self.palette())
        root.setStyleSheet(self.stylesheet())

    def _refresh(self) -> None:
        self._invalidate_cache()
        self._roots = self._live_roots()
        for ref in self._roots:
            self._apply(ref())
        self.changed.emit()

    def _watch_system(self) -> None:
        if self._watching_system or QGuiApplication.instance() is None:
            return
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_scheme_changed)
        self._watching_system = True

    def _on_system_scheme_changed(self, _scheme) -> None:
        if self._mode == Theme.AUTO:
            self._invalidate_cache()
            self._refresh()


theme = ThemeManager()


def set_style_property(widget, name: str, value) -> None:
    """Set a property used by stylesheet selectors and re-evaluate the style."""

    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()
