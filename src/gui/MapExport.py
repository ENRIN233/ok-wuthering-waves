"""「悬浮大地图」页的「导出 / 上传」窗口: 先在地图上看清楚这条路线, 填好作者和版本, 再存成文件, 或者交到路线工坊。

工坊是玩家自己登录 GitHub 交的, 这里只把文件备好、打开投稿页(见 mapoverlay.workshop)。
"""
import math
import subprocess
from itertools import pairwise
from pathlib import Path

from PySide6.QtCore import QRectF, QStandardPaths, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPainter
from PySide6.QtWidgets import (QApplication, QFileDialog, QFrame, QHBoxLayout, QLineEdit, QStackedWidget,
                               QVBoxLayout, QWidget)

from ok import Config
from ok.ui.qt.kit.buttons import Button
from ok.ui.qt.kit.dialogs import Dialog
from ok.ui.qt.kit.feedback import Pill, StatusDot, show_toast
from ok.ui.qt.kit.labels import Label
from ok.ui.qt.kit.theme import theme
from src.char.TeamDetails import load_export_drafts
from src.gui.MapRoutePicture import RoutePicture
from src.gui.MapWorkshop import signature
from src.mapoverlay import workshop
from src.mapoverlay.draw import draw_set
from src.mapoverlay.host import map_folder
from src.mapoverlay.trails import FIRST_VERSION, MOST_AUTHOR, SIGN, clean_version, name, one_line, spread, where
from src.mapoverlay.world import ALL

WIDE, PICTURE = 860, (500, 400)
JUMP = 900  # 两点隔了这么多米, 是传送过去的
FILES = '悬浮地图路线 (*.json)'


def walk_text(points):
    """跑一圈多远, 只有一个点是空的。points 见 trails.points。"""
    steps = [math.dist(start[:2], end[:2]) for start, end in pairwise(points) if start[4] == end[4]]
    far = sum(step for step in steps if step < JUMP) / 1000
    return f'约 {far:.{0 if far >= 10 else 1}f} 公里, 不算传送' if far else ''


def reveal(path):
    """在文件夹里选中这个文件。"""
    subprocess.Popen(['explorer', '/select,' + str(path)])


class SetIcon(QWidget):
    def __init__(self, size, parent=None):
        super().__init__(parent)
        self.set_id = ALL
        self.setFixedSize(size, size)
        theme.changed.connect(self.update)

    def show_set(self, set_id):
        self.set_id = set_id
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        draw_set(painter, self.set_id, QRectF(self.rect()), theme.color('text'))
        painter.end()


class Field(QVBoxLayout):
    """一项要填的, 填得不对在右上角说。"""

    def __init__(self, title, text, most):
        super().__init__()
        self.setSpacing(5)
        self.edit, self.wrong = QLineEdit(text), Label('', 'caption')
        self.edit.setMaxLength(most)
        self.edit.setAccessibleName(title)
        self.edit.textChanged.connect(lambda: self.wrong.setText(''))
        self.wrong.setProperty('tone', 'danger')
        head = QHBoxLayout()
        head.addWidget(Label(title, 'strong'))
        head.addStretch(1)
        head.addWidget(self.wrong)
        self.addLayout(head)
        self.addWidget(self.edit)

    def complain(self, text):
        self.wrong.setText(text)
        self.edit.setFocus()


class RouteExport(Dialog):
    def __init__(self, parent, host, number, set_id):
        """number: 哪条路线, set_id: 它是哪一套。

        「全部标记」没分套装, 没改过的预装路线每个人都有, 工坊都不收, 只能存成文件。
        """
        whole = set_id == ALL
        super().__init__(parent, '导出' if whole else '导出 / 上传路线', ok_text='导出成文件' if whole else '上传到工坊',
                         cancel_text='取消', width=WIDE)
        self._host, self._number, self._set = host, number, set_id
        self._whole = whole
        self._done_mode = False
        self._uploaded_path = None
        self._upload_url = '' if whole else workshop.upload_page(set_id)
        self._points = host.points(number)
        self._row = next((row for row in host.trails()[0] if row['id'] == number), {})
        self._last = Config('export', {'author': ''}, folder=str(map_folder().parent))  # 上次填的作者
        self._act = self._save if whole else self._upload
        self.save_button = self.ok_button
        if not whole:
            self.save_button = Button('导出成文件', icon='share')
            self.save_button.clicked.connect(lambda: self._save() and self._finish(True, 'file'))
            self._buttons.insertWidget(self._buttons.indexOf(self.ok_button), self.save_button)

        self.author = Field('作者', one_line(self._row.get('author') or self._last['author'] or load_export_drafts().get('author'), MOST_AUTHOR), MOST_AUTHOR)
        self.version = Field('版本', self._row.get('version') or FIRST_VERSION, 12)
        icon = SetIcon(32)
        icon.show_set(set_id)
        head = QHBoxLayout()
        head.setSpacing(10)
        head.addWidget(icon)
        head.addWidget(Label(name(set_id), 'subtitle'))
        head.addStretch(1)

        # 紧凑 2×1 tnum 事实胶囊
        facts_row = QHBoxLayout()
        facts_row.setContentsMargins(0, 0, 0, 0)
        facts_row.setSpacing(8)
        dist_text = walk_text(self._points)
        dist_short = dist_text.replace('约 ', '').replace(', 不算传送', '') if dist_text else '—'
        for key, value, tip in (
            ('点数', f'{len(self._points)} 个', '路线包含的标记点数量'),
            ('路程', dist_short, dist_text or '单个标记点无步行路程'),
        ):
            cap = QFrame()
            cap.setObjectName('exportFactCapsule')
            cap.setStyleSheet(
                'QFrame#exportFactCapsule { border-radius: 9px; padding: 2px; }'
            )
            cap.setToolTip(tip)
            cbox = QVBoxLayout(cap)
            cbox.setContentsMargins(12, 8, 12, 8)
            cbox.setSpacing(2)
            cbox.addWidget(Label(key, 'caption'))
            cbox.addWidget(Label(value, 'metric', tabular=True))
            facts_row.addWidget(cap, 1)
        self._fact_capsules = [facts_row.itemAt(i).widget() for i in range(facts_row.count())]
        self._apply_capsule_style()
        theme.changed.connect(self._apply_capsule_style)

        map_text = where(spread([{'map': point[4]} for point in self._points])) or '大世界'
        map_label = Label(f'地图：{map_text}', 'caption', word_wrap=True)

        self._form_panel = QWidget()
        right = QVBoxLayout(self._form_panel)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(14)
        right.addLayout(head)
        right.addLayout(facts_row)
        right.addWidget(map_label)
        right.addSpacing(2)
        for field in (self.author, self.version):
            right.addLayout(field)
            field.edit.textChanged.connect(self._show_title)
        right.addStretch(1)
        if not whole:
            same = host.untouched(number)
            self.ok_button.setEnabled(not same)
            self.hint = Label('预装的路线大家都有, 改过才能上传' if same else '上传要登录 GitHub: 会打开投稿页并备好文件，按指引拖入提交',
                              'caption', word_wrap=True)
            right.addWidget(self.hint)

        self._done_panel = self._build_done_panel()
        self.right_stack = QStackedWidget()
        self.right_stack.addWidget(self._form_panel)
        self.right_stack.addWidget(self._done_panel)

        self.picture = RoutePicture()
        self.picture.setFixedSize(*PICTURE)
        body = QHBoxLayout()
        body.setSpacing(20)
        body.addWidget(self.picture)
        body.addWidget(self.right_stack, 1)
        self.body.addLayout(body)
        self.picture.show_route(self._points, self._title())

    def _apply_capsule_style(self):
        bg = theme.color('inset').name()
        edge = theme.color('border').name()
        for cap in getattr(self, '_fact_capsules', ()):
            cap.setStyleSheet(
                f'QFrame#exportFactCapsule {{ background: {bg}; border: 1px solid {edge}; border-radius: 9px; }}'
            )

    def _build_done_panel(self):
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(12)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self._done_dot = StatusDot('success')
        self._done_title = Label('已备好投稿文件', 'subtitle')
        title_row.addWidget(self._done_dot)
        title_row.addWidget(self._done_title)
        title_row.addStretch(1)
        col.addLayout(title_row)
        self._done_file_pill = Pill('', 'neutral')
        col.addWidget(self._done_file_pill)
        self._done_browser_note = Label('', 'caption', word_wrap=True)
        self._done_browser_note.setProperty('tone', 'warning')
        self._done_browser_note.hide()
        col.addWidget(self._done_browser_note)
        col.addSpacing(4)
        for badge, heading, desc in (
            ('①', '文件已导出并选中', '已在文件夹中定位到生成的 JSON 文件'),
            ('②', '拖入 GitHub 投稿页', '在浏览器打开的页面中，把文件拖入输入框'),
            ('③', '提交等待审核', '审核通过后会自动收录到路线工坊'),
        ):
            step_row = QHBoxLayout()
            step_row.setSpacing(8)
            num = Label(badge, 'strong')
            num.setFixedWidth(18)
            text_col = QVBoxLayout()
            text_col.setSpacing(1)
            text_col.addWidget(Label(heading, 'strong'))
            text_col.addWidget(Label(desc, 'caption', word_wrap=True))
            step_row.addWidget(num, 0, Qt.AlignmentFlag.AlignTop)
            step_row.addLayout(text_col, 1)
            col.addLayout(step_row)
        col.addStretch(1)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.reopen_folder_button = Button('重新打开文件夹', icon='folder')
        self.reopen_folder_button.clicked.connect(self._reopen_folder)
        self.copy_link_button = Button('复制投稿页链接', icon='link')
        self.copy_link_button.clicked.connect(self._copy_upload_link)
        btn_row.addWidget(self.reopen_folder_button)
        btn_row.addWidget(self.copy_link_button)
        btn_row.addStretch(1)
        col.addLayout(btn_row)
        return panel

    def _enter_done_state(self, path, opened_browser):
        self._done_mode = True
        self._uploaded_path = path
        self._done_file_pill.setText(path.name)
        self._done_file_pill.setToolTip(str(path))
        if opened_browser:
            self._done_dot.set_tone('success')
            self._done_title.setText('已备好投稿文件')
            self._done_browser_note.hide()
        else:
            self._done_dot.set_tone('warning')
            self._done_title.setText('文件已备好，请手动打开网页')
            self._done_browser_note.setText('没有能用的浏览器，请点击「复制投稿页链接」手动访问。')
            self._done_browser_note.show()
        self.right_stack.setCurrentWidget(self._done_panel)
        self.cancel_button.hide()
        if not self._whole:
            self.save_button.hide()
        self.ok_button.setText('完成')
        self.ok_button.setEnabled(True)
        self.ok_button.setFocus()

    def _reopen_folder(self):
        if self._uploaded_path is not None and self._uploaded_path.exists():
            reveal(self._uploaded_path)
        else:
            show_toast(self, '文件已不在原位置', title='没找到文件', tone='warning')

    def _copy_upload_link(self):
        if self._upload_url:
            QApplication.clipboard().setText(self._upload_url)
            show_toast(self, '已复制投稿页链接', tone='success')

    def _who(self):
        """填的 {author, version}, 不对的那项是空的。"""
        return {'author': one_line(self.author.edit.text(), MOST_AUTHOR), 'version': clean_version(self.version.edit.text())}

    def _title(self):
        return f'{name(self._set)} · {signature(self._who())} · {len(self._points)} 个点'

    def _show_title(self):
        self.picture.set_title(self._title())

    def open(self):
        super().open()
        if not self.author.edit.text():
            self.author.edit.setFocus()
        elif not self.ok_button.isEnabled():  # 点不了的接不住焦点, 会留在底下的页面上
            self.save_button.setFocus()

    def keyPressEvent(self, event):
        """填完按回车只是填完了, 不替他选导出还是上传; 完成态下回车/Esc 关闭。"""
        if self._done_mode and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape):
            self.accept()
            return
        if event.key() not in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            super().keyPressEvent(event)

    def validate(self):
        if self._done_mode:
            return True
        return self._act()

    def _filled(self):
        """都填好了返回 _who, 没有就说哪儿不对, 返回 None。"""
        who = self._who()
        if not who['version']:
            self.version.complain('写成 1.0 或 1.0.1 这样')
        if not who['author']:
            self.author.complain('填个作者名字')
        return who if all(who.values()) else None

    def _write(self, path, who, failed):
        """写好文件, 填的也记住, 下次不用再填。返回成没成。"""
        try:
            self._host.export_trail(self._number, path, **who)
        except (OSError, ValueError) as error:
            show_toast(self, str(error), title=failed, tone='danger')
            return False
        if who['author'] != self._row.get('author'):  # 别人的路线照原样再导出一遍, 不算我的名字
            self._last['author'] = who['author']
        if self._row and who != {key: self._row.get(key) for key in who}:
            self._host.change_trail(SIGN, [self._number, who['author'], who['version']])
        return True

    def _file_name(self, who):
        return f"路线_{name(self._set)}_v{who['version']}.json"

    def _save(self):
        who = self._filled()
        if who is None:
            return False
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        path, _filter = QFileDialog.getSaveFileName(self, '导出路线', str(Path(folder) / self._file_name(who)), FILES)
        if not path or not self._write(path, who, '没导出'):
            return False
        show_toast(self, Path(path).name, title='已导出', tone='success')
        return True

    def _upload(self):
        who = self._filled()
        if who is None:
            return False
        folder = map_folder().parent / 'upload'
        path = folder / self._file_name(who)
        try:
            folder.mkdir(parents=True, exist_ok=True)
            for old in folder.glob('路线_*.json'):  # 只留要交的这个, 免得拖错
                old.unlink()
        except OSError as error:
            show_toast(self, str(error), title='没备好文件', tone='danger')
            return False
        if not self._write(path, who, '没备好文件'):
            return False
        opened = QDesktopServices.openUrl(QUrl(self._upload_url))
        reveal(path)
        self._enter_done_state(path, opened)
        if not opened:
            show_toast(self, '没有能用的浏览器，可点击「复制投稿页链接」手动打开', title='投稿页没打开', tone='warning')
        return False  # 留在完成指引态, 等用户点「完成」
