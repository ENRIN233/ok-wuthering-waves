import re

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat

from ok.ui.qt.kit.theme import theme


_KEYWORDS = (
    "and", "as", "assert", "break", "class", "continue", "def",
    "del", "elif", "else", "except", "False", "finally", "for",
    "from", "global", "if", "import", "in", "is", "lambda", "None",
    "nonlocal", "not", "or", "pass", "raise", "return", "True",
    "try", "while", "with", "yield",
)
_KEYWORD_RE = re.compile(r"\b(?:" + "|".join(_KEYWORDS) + r")\b")
_FUNC_RE = re.compile(r"\b[A-Za-z0-9_]+(?=\()")
_SELF_RE = re.compile(r"\bself\b")
_STR_DQ_RE = re.compile(r'"[^"]*"')
_STR_SQ_RE = re.compile(r"'[^']*'")
_COMMENT_RE = re.compile(r"#[^\n]*")


class PythonHighlighter(QSyntaxHighlighter):
    """Theme-aware Python syntax highlighter for QTextDocument-based editors."""

    def __init__(self, document):
        super().__init__(document)
        self.compiledRules = []
        self._build_rules()
        theme.changed.connect(self._on_theme_changed)

    def _build_rules(self):
        dark = theme.is_dark()
        keyword_fmt = QTextCharFormat()
        keyword_fmt.setForeground(QColor("#569CD6" if dark else "#005CC5"))
        keyword_fmt.setFontWeight(QFont.Weight.Bold)

        function_fmt = QTextCharFormat()
        function_fmt.setForeground(QColor("#4EC9B0" if dark else "#6F42C1"))
        function_fmt.setFontWeight(QFont.Weight.Bold)

        self_fmt = QTextCharFormat()
        self_fmt.setForeground(QColor("#C586C0" if dark else "#953800"))
        self_fmt.setFontItalic(True)

        string_fmt = QTextCharFormat()
        string_fmt.setForeground(QColor("#D69D85" if dark else "#032F62"))

        comment_fmt = QTextCharFormat()
        comment_fmt.setForeground(QColor("#6A9955" if dark else "#57606A"))

        self.compiledRules = [
            (_KEYWORD_RE, keyword_fmt),
            (_FUNC_RE, function_fmt),
            (_SELF_RE, self_fmt),
            (_STR_DQ_RE, string_fmt),
            (_STR_SQ_RE, string_fmt),
            (_COMMENT_RE, comment_fmt),
        ]

    def _on_theme_changed(self):
        self._build_rules()
        self.rehighlight()

    def highlightBlock(self, text):
        for pattern, text_format in self.compiledRules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), text_format)
