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
from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPalette


class Theme(Enum):
    LIGHT = "light"
    DARK = "dark"
    AUTO = "auto"


DEFAULT_ACCENT = "#7C5CFF"

FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI", "PingFang SC", sans-serif'
MONO_FONT_FAMILY = '"Cascadia Mono", "JetBrains Mono", Consolas, monospace'

RADIUS = {
    "xs": 4,
    "sm": 6,
    "md": 8,
    "lg": 10,
    "xl": 12,
    "xxl": 14,
    "dialog": 16,
    "island": 19,
}

SPACE = {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 20,
    "xxl": 24,
}

DARK_TOKENS = {
    "window": "#0C0D13",
    "sidebar": "#090A0F",
    "surface": "#161822",
    "surface_alt": "#1B1E2A",
    "elevated": "#212534",
    "inset": "#0F1118",
    "control": "#202330",
    "control_hover": "#2A2E3F",
    "control_pressed": "#191C27",
    "border": "#242836",
    "border_strong": "#33384C",
    "separator": "#1E212E",
    "specular": "rgba(255, 255, 255, 22)",
    "text": "#F2F3F7",
    "text_secondary": "#A4A9B9",
    "text_tertiary": "#949AB0",
    "text_disabled": "#585D70",
    "text_nav": "#CFCFDA",
    "text_dialog": "#D4D4DD",
    "switch_off": "#484D60",
    "scrim": "rgba(4, 5, 10, 152)",
    "shadow": "#000000",
    "success": "#4ADE80",
    "warning": "#F6BE4F",
    "danger": "#FB7185",
    "info": "#60A5FA",
    "info_soft": "rgba(96, 165, 250, 31)",
    "info_line": "rgba(96, 165, 250, 89)",
}

LIGHT_PALETTES = {
    "porcelain": {
        "window": "#EDF1F7",
        "sidebar": "#DFE5EF",
        "surface": "#FFFFFF",
        "surface_alt": "#F5F8FC",
        "elevated": "#FFFFFF",
        "inset": "#E4E9F2",
        "control": "#F6F8FC",
        "control_hover": "#EBF0F8",
        "control_pressed": "#DDE4F0",
        "border": "#D2DAE6",
        "border_strong": "#B8C4D6",
        "separator": "#DCE2EC",
        "specular": "rgba(255, 255, 255, 235)",
        "text": "#121826",
        "text_secondary": "#4B5567",
        "text_tertiary": "#647084",
        "text_disabled": "#9AA4B5",
        "text_nav": "#121826",
        "text_dialog": "#333D4E",
        "switch_off": "#8793A6",
        "scrim": "rgba(15, 23, 42, 96)",
        "shadow": "#000000",
        "success": "#0F7B43",
        "warning": "#A16207",
        "danger": "#C81E3A",
        "info": "#0F6CE8",
        "info_soft": "rgba(15, 108, 232, 26)",
        "info_line": "rgba(15, 108, 232, 86)",
    },
    "wuthering": {
        "window": "#E9EFF2",
        "sidebar": "#D9E2E6",
        "surface": "#FFFFFF",
        "surface_alt": "#F3F7F9",
        "elevated": "#FFFFFF",
        "inset": "#DFE7EC",
        "control": "#F3F7F9",
        "control_hover": "#E6EEF2",
        "control_pressed": "#D7E3E8",
        "border": "#C9D5DC",
        "border_strong": "#ACBEC8",
        "separator": "#D4DFE5",
        "specular": "rgba(255, 255, 255, 235)",
        "text": "#101E26",
        "text_secondary": "#445864",
        "text_tertiary": "#5E7380",
        "text_disabled": "#93A4AE",
        "text_nav": "#101E26",
        "text_dialog": "#2F424D",
        "switch_off": "#7F94A0",
        "scrim": "rgba(16, 30, 38, 96)",
        "shadow": "#000000",
        "success": "#127256",
        "warning": "#A66D12",
        "danger": "#C2314A",
        "info": "#0E7490",
        "info_soft": "rgba(14, 116, 144, 26)",
        "info_line": "rgba(14, 116, 144, 86)",
    },
}
LIGHT_PALETTE_ACCENTS = {
    "porcelain": "#0F6CE8",
    "wuthering": "#0E7490",
}
DEFAULT_LIGHT_PALETTE = "porcelain"

# Kept for backward compatibility with callers importing LIGHT_TOKENS directly.
LIGHT_TOKENS = LIGHT_PALETTES[DEFAULT_LIGHT_PALETTE]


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


def readable_accent_on(accent: QColor, bg: QColor, minimum: float = 4.5) -> QColor:
    """Lighten ``accent`` on dark ``bg`` or darken it on light ``bg`` until contrast hits ``minimum``."""

    color = QColor(accent)
    background = QColor(bg)
    lighten = contrast_ratio(background, QColor("#FFFFFF")) >= contrast_ratio(background, QColor("#000000"))
    step = 0.025 if lighten else -0.025
    for _ in range(40):
        if contrast_ratio(color, background) >= minimum:
            return color
        h, s, l, a = color.getHslF()
        if h < 0.0:
            h = 0.0
        next_l = min(1.0, max(0.0, l + step))
        if next_l == l:
            return color
        color = QColor.fromHslF(h, s, next_l, a)
    return color


_SPI_GETCLIENTAREAANIMATION = 0x1042
_SPI_GETHIGHCONTRAST = 0x0042
_HCF_HIGHCONTRASTON = 0x00000001
_PERSONALIZE_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def _read_os_reduced_motion() -> bool:
    """Read Windows ``SPI_GETCLIENTAREAANIMATION``; fails safe to ``False``."""

    if sys.platform != "win32":
        return False
    try:
        import ctypes
        enabled = ctypes.c_int(1)
        ok = ctypes.windll.user32.SystemParametersInfoW(
            _SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(enabled), 0
        )
        return bool(ok) and not bool(enabled.value)
    except Exception:
        return False


def _read_os_reduced_transparency() -> bool:
    """Read Windows ``EnableTransparency`` registry value; fails safe to ``False``."""

    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _PERSONALIZE_KEY) as key:
            value, _ = winreg.QueryValueEx(key, "EnableTransparency")
        return int(value) == 0
    except Exception:
        return False


def _read_os_high_contrast() -> bool:
    """Read Windows ``SPI_GETHIGHCONTRAST``; fails safe to ``False``."""

    if sys.platform != "win32":
        return False
    try:
        import ctypes

        class _HIGHCONTRASTW(ctypes.Structure):
            _fields_ = [
                ("cbSize", ctypes.c_uint),
                ("dwFlags", ctypes.c_uint),
                ("lpszDefaultScheme", ctypes.c_wchar_p),
            ]

        hc = _HIGHCONTRASTW()
        hc.cbSize = ctypes.sizeof(hc)
        ok = ctypes.windll.user32.SystemParametersInfoW(
            _SPI_GETHIGHCONTRAST, hc.cbSize, ctypes.byref(hc), 0
        )
        return bool(ok) and bool(hc.dwFlags & _HCF_HIGHCONTRASTON)
    except Exception:
        return False


class _RootFilter(QObject):
    """Defers stylesheet application for hidden top-level roots until ``Show``."""

    def __init__(self, manager: "ThemeManager", root):
        super().__init__(root)
        self._manager = manager
        self._root_ref = weakref.ref(root)
        self._root_id = id(root)
        self._dirty = False
        root.installEventFilter(self)
        root.destroyed.connect(self._on_destroyed)

    def root(self):
        obj = self._root_ref()
        return obj if obj is not None and shiboken6.isValid(obj) else None

    def _on_destroyed(self, *_args) -> None:
        self._manager._forget_filter(self)

    def eventFilter(self, _watched, event) -> bool:
        if event.type() == QEvent.Type.Show and self._dirty:
            self._dirty = False
            root = self.root()
            if root is not None:
                if not root.isWindow() and self._manager._is_window_registered(root):
                    self._manager._remove_root_ref(root)
                else:
                    self._manager._apply(root)
        return False


def rgba(color: QColor, alpha: float) -> str:
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {round(alpha * 255)})"


class ThemeManager(QObject):
    """Current theme and accent, plus the roots that receive the stylesheet."""

    changed = Signal()

    def __init__(self):
        super().__init__()
        self._mode = Theme.AUTO
        self._accent = QColor(DEFAULT_ACCENT)
        self._light_palette = DEFAULT_LIGHT_PALETTE
        self._use_light_palette_accent = True
        self._roots = []
        self._root_filters = {}
        self._watching_system = False
        self._backdrop = Backdrop.NONE
        self._motion_mode = "fluid"
        self._motion_mode_explicit = False
        self._a11y_cache = None
        self._is_dark_cache = None
        self._accent_cache = None
        self._primary_bg_cache = None
        self._accent_text_cache = None
        self._tokens_cache = None
        self._colors_cache = {}
        self._stylesheet_cache = None
        self._palette_cache = None

    def _invalidate_cache(self) -> None:
        self._a11y_cache = None
        self._is_dark_cache = None
        self._accent_cache = None
        self._primary_bg_cache = None
        self._accent_text_cache = None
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

    def _accessibility(self) -> tuple[bool, bool, bool]:
        if self._a11y_cache is None:
            self._a11y_cache = (
                _read_os_reduced_motion(),
                _read_os_reduced_transparency(),
                _read_os_high_contrast(),
            )
        return self._a11y_cache

    def motion_mode(self) -> str:
        return self._motion_mode

    def reduced_motion(self) -> bool:
        return self._motion_mode == "reduced"

    def effective_reduced_motion(self) -> bool:
        """Return whether motion should be reduced; manual ``motion_mode`` takes priority."""

        if self._motion_mode_explicit:
            return self._motion_mode == "reduced"
        return self._accessibility()[0]

    def reduced_transparency(self) -> bool:
        """Return whether Windows transparency effects are disabled."""

        return self._accessibility()[1]

    def high_contrast(self) -> bool:
        """Return whether Windows high-contrast mode is active."""

        return self._accessibility()[2]

    def set_motion_mode(self, mode: str) -> None:
        normalized = "reduced" if str(mode).lower() == "reduced" else "fluid"
        changed = (normalized != self._motion_mode) or (not self._motion_mode_explicit)
        self._motion_mode = normalized
        self._motion_mode_explicit = True
        if changed:
            self.changed.emit()

    def light_palette(self) -> str:
        return self._light_palette

    def _active_light_tokens(self) -> dict:
        return LIGHT_PALETTES.get(self._light_palette, LIGHT_PALETTES[DEFAULT_LIGHT_PALETTE])

    def _effective_accent(self) -> QColor:
        if not self.is_dark() and self._use_light_palette_accent:
            return QColor(LIGHT_PALETTE_ACCENTS.get(self._light_palette, LIGHT_PALETTE_ACCENTS[DEFAULT_LIGHT_PALETTE]))
        return QColor(self._accent)

    def set_light_palette(self, palette: str) -> None:
        key = str(palette or "").lower()
        if key not in LIGHT_PALETTES:
            key = DEFAULT_LIGHT_PALETTE
        if key == self._light_palette and self._use_light_palette_accent:
            return
        self._light_palette = key
        self._use_light_palette_accent = True
        self._refresh()

    def set_all(self, mode=None, backdrop=None, accent=None, motion=None, light_palette=None) -> None:
        """Apply theme mode, backdrop, accent, light palette and motion mode together with a single refresh."""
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
        if light_palette is not None:
            lp = str(light_palette or "").lower()
            if lp not in LIGHT_PALETTES:
                lp = DEFAULT_LIGHT_PALETTE
            if lp != self._light_palette or not self._use_light_palette_accent:
                self._light_palette = lp
                self._use_light_palette_accent = True
                changed = True
        if accent is not None:
            color = QColor(accent)
            if color.isValid() and color != self._accent:
                self._accent = color
                changed = True
        if motion is not None:
            normalized = "reduced" if str(motion).lower() == "reduced" else "fluid"
            if normalized != self._motion_mode or not self._motion_mode_explicit:
                self._motion_mode = normalized
                self._motion_mode_explicit = True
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
            eff = self._effective_accent()
            self._accent_cache = eff if self.is_dark() else readable_accent(eff)
        return QColor(self._accent_cache)

    def primary_bg(self) -> QColor:
        """The accent darkened as needed so white text on it reaches 4.5:1 contrast."""

        if self._primary_bg_cache is None:
            self._primary_bg_cache = readable_accent(self._effective_accent(), 4.5)
        return QColor(self._primary_bg_cache)

    def accent_text(self) -> QColor:
        """The accent adjusted so text on ``surface`` reaches 4.5:1 contrast."""

        if self._accent_text_cache is None:
            base = DARK_TOKENS if self.is_dark() else self._active_light_tokens()
            self._accent_text_cache = readable_accent_on(self._effective_accent(), QColor(base["surface"]), 4.5)
        return QColor(self._accent_text_cache)

    def set_accent(self, color) -> None:
        color = QColor(color)
        if not color.isValid():
            return
        changed = (color != self._accent) or self._use_light_palette_accent
        if not changed:
            return
        self._accent = color
        self._use_light_palette_accent = False
        self._refresh()

    def _tokens_view(self) -> dict:
        if self._tokens_cache is None:
            base = DARK_TOKENS if self.is_dark() else self._active_light_tokens()
            self._tokens_cache = {
                **base,
                "primary_bg": self.primary_bg().name(),
                "accent_text": self.accent_text().name(),
            }
        return self._tokens_cache

    def tokens(self) -> dict:
        return dict(self._tokens_view())

    def color(self, name: str) -> QColor:
        if name == "accent":
            return self.accent()
        if name == "primary_bg":
            return self.primary_bg()
        if name == "accent_text":
            return self.accent_text()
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

    def _is_window_registered(self, widget) -> bool:
        if not hasattr(widget, "window"):
            return False
        top = widget.window()
        if top is None or top is widget:
            return False
        return any(ref() is top for ref in self._live_roots())

    def _ensure_filter(self, root):
        key = id(root)
        flt = self._root_filters.get(key)
        if flt is not None and shiboken6.isValid(flt) and flt.root() is root:
            return flt
        flt = _RootFilter(self, root)
        self._root_filters[key] = flt
        return flt

    def _forget_filter(self, flt: _RootFilter) -> None:
        if self._root_filters.get(flt._root_id) is flt:
            self._root_filters.pop(flt._root_id, None)
        self._roots = [
            ref for ref in self._roots
            if ref is not flt._root_ref and ref() is not None and shiboken6.isValid(ref())
        ]

    def _remove_root_ref(self, root) -> None:
        self._roots = [ref for ref in self._live_roots() if ref() is not root]

    def install(self, root) -> None:
        """Apply the kit stylesheet to ``root`` now and on every theme change.

        ``root`` is a top-level kit widget, or the ``QApplication`` once the
        whole app uses the kit.
        """

        self._watch_system()
        is_widget = hasattr(root, "isWindow") and hasattr(root, "isVisible")
        if is_widget and not root.isWindow() and self._is_window_registered(root):
            return
        if not any(ref() is root for ref in self._live_roots()):
            self._roots.append(weakref.ref(root))
        if is_widget:
            flt = self._ensure_filter(root)
            if root.isWindow() and not root.isVisible():
                flt._dirty = True
                return
            flt._dirty = False
        self._apply(root)

    def uninstall(self, root) -> None:
        self._remove_root_ref(root)
        flt = self._root_filters.pop(id(root), None)
        if flt is not None and shiboken6.isValid(flt):
            flt._dirty = False
            if shiboken6.isValid(root):
                root.removeEventFilter(flt)
                try:
                    root.destroyed.disconnect(flt._on_destroyed)
                except (RuntimeError, TypeError):
                    pass
            flt.setParent(None)
            flt.deleteLater()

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
            palette.setColor(QPalette.ColorRole.Highlight, self.primary_bg())
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
            link = self.accent_text()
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
            root = ref()
            is_widget = hasattr(root, "isWindow") and hasattr(root, "isVisible")
            if is_widget:
                if not root.isWindow() and self._is_window_registered(root):
                    continue
                if root.isWindow() and not root.isVisible():
                    self._ensure_filter(root)._dirty = True
                    continue
                flt = self._root_filters.get(id(root))
                if flt is not None and shiboken6.isValid(flt) and flt.root() is root:
                    flt._dirty = False
            self._apply(root)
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


def effective_reduced_motion() -> bool:
    return theme.effective_reduced_motion()


def reduced_transparency() -> bool:
    return theme.reduced_transparency()


def high_contrast() -> bool:
    return theme.high_contrast()


def set_style_property(widget, name: str, value) -> None:
    """Set a property used by stylesheet selectors and re-evaluate the style."""

    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()
