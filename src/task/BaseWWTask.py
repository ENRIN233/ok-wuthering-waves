import math
import re
import time
from datetime import datetime, timedelta
from typing import List

import numpy as np

from ok import BaseTask, Logger, find_boxes_by_name, find_highest_confidence_box, og, find_color_rectangles, mask_white, Box
from ok import CannotFindException, WaitFailedException
from ok.core.events import communicate
from ok.task.exceptions import FinishedException, TaskDisabledException
import cv2

from src import cloud_compat
from src.Labels import Labels
from src.game_launcher import wait_for_update_restart
from src.scene.WWScene import WWScene

logger = Logger.get_logger(__name__)
number_re = re.compile(r'(\d+)')
stamina_re = re.compile(r'(\d+)/(\d+)')
LOGIN_TEXTS = ["登录", re.compile('Log|点击连接|Click to Connect', re.IGNORECASE), '登入']
# OCR auto_simplify can turn 連線 and 連接 into 联线 and 联接.
CONNECT_TEXT = re.compile(r'點擊連線|點擊連接|点击连接|点击联[线接]|Click\s+to\s+Connect', re.IGNORECASE)
LOGIN_CLICK_SETTLE_TIME = 4  # seconds; keep below AutoLoginTask trigger_interval (5) so triggers don't overlap
LOGIN_TIMEOUT = 600
UPDATE_PROGRESS = re.compile(
    r'正在(?:下[载載]|校[验驗]|[验驗][证證]|解[压壓]|更新|编译着色器|編譯著色器)|'
    r'Downloading|Verifying (?:game files|resources)|Updating resources|Compiling shaders', re.IGNORECASE)
UPDATE_ERROR = re.compile(
    r'(?:下[载載]|更新|校[验驗]|[验驗][证證]|网络|網路).{0,12}(?:失[败敗]|错误|錯誤|异常|異常|超[时時])|'
    r'(?:download|update|verification|network|connection).{0,20}(?:failed|error|timed out)|'
    r'failed to (?:download|update|verify)', re.IGNORECASE)
UPDATE_RESTART = re.compile(r'游戏即将重启|遊戲即將重啟|game (?:will|is about to) restart', re.IGNORECASE)
UPDATE_CONFIRM = re.compile(r'^(确认|確認|确定|確定|Confirm|OK)$', re.IGNORECASE)
RECHALLENGE_TEXT = re.compile(r'^\s*(?:重新挑战|重新挑戰|再次挑战|再次挑戰|Rechallenge)\s*$', re.IGNORECASE)
CONTINUE_PROMPT_PATTERN = re.compile(
    r'点击(?:任意)?空白处(?:继续|关闭)|點擊(?:任意)?空白處(?:繼續|關閉)|'
    r'(?:click|tap)\s+(?:anywhere|(?:the\s+)?blank\s+(?:area|space))\s+to\s+(?:continue|close)|'
    r'(?:click|tap)\s+to\s+continue',
    re.IGNORECASE,
)
TAP_TO_CONTINUE_PATTERN = re.compile(
    r'点击(?:任意)?空白处(?:继续|关闭)|點擊(?:任意)?空白處(?:繼續|關閉)|'
    r'点击屏幕继续|點擊螢幕繼續|'
    r'(?:click|tap)\s+(?:anywhere|(?:the\s+)?blank\s+(?:area|space)|screen)\s+to\s+(?:continue|close)|'
    r'(?:click|tap)\s+to\s+continue',
    re.IGNORECASE,
)
# 云游戏网页弹窗, 如 【云服务错误：1020】检测到您已长时间未进行操作，已和服务器断开连接。
# 1020 弹窗按钮是"退出游戏", 4012 只有"确定"; 两者都会回到云游戏首页。
CLOUD_DISCONNECT_TEXTS = re.compile(r'云服务错误|服务器断开|断开连接')
CLOUD_EXIT_GAME_TEXTS = re.compile(r'^(退出游戏|确定)$')
CLOUD_RELOGIN_TIMEOUT = 600
NOTIFICATION_RED = {'r': (150, 255), 'g': (0, 100), 'b': (0, 150)}
f_white_color = {
    'r': (235, 255),  # Red range
    'g': (235, 255),  # Green range
    'b': (235, 255)  # Blue range
}
processed_feature = False
WIDE_MODE_UI_SCALE = 0.75
# 编队界面的判据。team_close 是可交互按钮, 鼠标悬停时会放大变形, 匹配分数掉到 0.62;
# team_start_challenge 在同一帧不随悬停变化, 且下一步本来就要点它。
TEAM_SCREEN_FEATURES = ('team_start_challenge', 'team_close')
# 队伍 HUD「不在」要一直有人看着才连成一段: 两次看到不在隔了这么久 (中间没人看), 从后一次重新算。见 note_team_hud
TEAM_HUD_GAP = 5.0
MAIN_MAX_ESC_COUNT = 12
MAIN_SAME_SCREEN_LIMIT = 4
MAIN_ESC_MENU_THRESHOLD = 0.75
MAIN_ESC_MENU_MAX_BOUNCE = 2
MAIN_ESC_CLOSE_CLICK_LIMIT = 2
ESC_MENU_CLOSE_POS = (0.942, 0.058)
MAIN_DIAG_SEARCH_VARIANCE = 0.02
FIELD_BOSS_COUNT = 25
BOOK_SCROLL_X = 0.9730
BOOK_SCROLL_BOTTOM = 0.8806
BOOK_VISIBLE_ROWS = 4
GUIDEBOOK_TITLE_PATTERN = re.compile(
    r'索拉指南|索拉指引|Guidebook|ソラガイド|솔라\s*가이드|Gu[ií]a',
    re.IGNORECASE,
)


def _main_frame_signature(frame):
    if frame is None or getattr(frame, 'size', 0) == 0:
        return None
    small = cv2.resize(frame, (64, 36), interpolation=cv2.INTER_AREA)
    if small.ndim == 3:
        small = cv2.cvtColor(small[:, :, :3], cv2.COLOR_BGR2GRAY)
    return small.astype(np.float32)


def _has_main_esc_pingpong(frames):
    if len(frames) < 4:
        return False
    a, b, c, d = frames[-4:]
    if any(x is None for x in (a, b, c, d)):
        return False
    d_ac = float(np.mean(np.abs(c - a)))
    d_bd = float(np.mean(np.abs(d - b)))
    d_ab = float(np.mean(np.abs(b - a)))
    return d_ac < 3.5 and d_bd < 3.5 and d_ab >= 4.0


def _login_window(task):
    manager = task.executor.device_manager
    device = manager.get_preferred_device()
    if device and device['device'] == 'windows' and manager.hwnd_window:
        return manager.hwnd_window.capture_target_signature[0]


def _resume_login(task, old_hwnd):
    task._update_hwnd = None
    if not wait_for_update_restart(task, old_hwnd):
        _login_timeout(task, True)
    task._update_seen = True


def _login_timeout(task, login_screen_visible):
    # A nested DailyTask shares the outer scheduled task's executor. Let it
    # report the failure and save its screenshot before quitting.
    active_task = task.executor.current_task
    if active_task is not None and active_task.exit_after_task:
        task.executor.submit(communicate.quit.emit, name='quit after login timeout')
    if login_screen_visible:
        raise CannotFindException(task.tr('Timed out on the game login screen.'))


class BaseWWTask(BaseTask):
    map_zoomed = False
    _cloud_back_brake = None
    # 最近一次看到队伍 HUD 在 / 这一段「不在」从哪一帧起 / 最近一次看到不在, 都是画面截下来的时刻。见 note_team_hud
    team_hud = (0.0, 0.0, 0.0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.monthly_card_config = self.get_global_config('Monthly Card Config')
        self.char_config = self.get_global_config('Character Config')
        self.key_config = self.get_global_config('Game Hotkey')  # 游戏热键配置
        self.next_monthly_card_start = 0
        self.login_screen_visible = False
        self.scene: WWScene | None = None

    @property
    def logged_in(self):
        return og.my_app.logged_in

    @logged_in.setter
    def logged_in(self, value):
        og.my_app.logged_in = value

    def is_open_world_auto_combat(self):
        from src.task.AutoCombatTask import AutoCombatTask
        from src.task.TacetTask import TacetTask
        from src.task.DailyTask import DailyTask
        if isinstance(self, AutoCombatTask):
            if not self.in_realm():
                return True
        elif isinstance(self, (TacetTask, DailyTask)):
            return True
        return False

    def zoom_map(self, esc=True):
        if not self.map_zoomed:
            self.log_info(self.tr('zoom map to max'))
            self.map_zoomed = True
            self.send_key('m', after_sleep=1)
            self.click_relative(0.94, 0.33, after_sleep=0.5)
            if esc:
                self.send_key('esc', after_sleep=1)

    def validate(self, key, value):
        message = self.validate_config(key, value)
        if message:
            return False, message
        else:
            return True, None

    def absorb_echo_text(self, ignore_config=False):
        if self.game_lang == 'zh_CN' or self.game_lang == 'en_US' or self.game_lang == 'zh_TW':
            return re.compile(r'(吸收|Absorb)')
        else:
            return None

    @property
    def absorb_echo_feature(self):
        return self.get_feature_by_lang('absorb')

    def get_feature_by_lang(self, feature):
        lang_feature = feature + '_' + self.game_lang
        if self.feature_exists(lang_feature):
            return lang_feature
        else:
            return None

    def set_check_monthly_card(self, next_day=False):
        if self.monthly_card_config.get('Check Monthly Card'):
            now = datetime.now()
            hour = int(self.monthly_card_config.get('Monthly Card Time')) % 24
            # Calculate the next check time (normalizing 24 -> 0)
            next_four_am = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            if now >= next_four_am or next_day:
                next_four_am += timedelta(days=1)
            next_monthly_card_start_date_time = next_four_am - timedelta(seconds=30)
            # Subtract 1 minute from the next 4 o'clock in the morning
            self.next_monthly_card_start = next_monthly_card_start_date_time.timestamp()
            logger.info('set next monthly card start time to {}'.format(next_monthly_card_start_date_time))
        else:
            self.next_monthly_card_start = 0

    @property
    def f_search_box(self):
        f_search_box = self.get_box_by_name('pick_up_f_hcenter_vcenter')
        f_search_box = f_search_box.copy(x_offset=-f_search_box.width * 0.3,
                                         width_offset=f_search_box.width * 0.65,
                                         height_offset=f_search_box.height * 6.5,
                                         y_offset=-f_search_box.height * 5,
                                         name='search_dialog')
        return f_search_box

    def find_f_with_claim_text(self):
        return self.find_f_with_text(target_text=[re.compile('领取|領取|Claim', re.IGNORECASE)])

    def find_f_with_text(self, target_text=None):
        f = self.find_one(Labels.pick_up_f_hcenter_vcenter, box=self.f_search_box, threshold=0.8)
        if not f:
            return None
        if not target_text:
            return f

        start = time.time()
        percent = 0.0
        while time.time() - start < 1:
            percent = self.calculate_color_percentage(f_white_color, f)
            if percent > 0.5:
                break
            self.next_frame()
            self.log_debug(f'f white color percent: {percent} wait')
        if percent < 0.5:
            return None

        if target_text:
            search_text_box = f.copy(x_offset=f.width * 5.2, width_offset=f.width * 6, height_offset=4.5 * f.height,
                                     y_offset=-0.8 * f.height, name='search_text_box')
            text = self.ocr(box=search_text_box, match=target_text)
            logger.debug(f'found f with text {text}, target_text {target_text}')
            if text:
                if text[0].y > search_text_box.y + f.height * 1:
                    logger.debug(f'found f with text {text} below, target_text {target_text}')
                    self.scroll_relative(0.5, 0.5, 1)
                return f
        else:
            return f

    def has_target(self):
        return False

    def walk_to_yolo_echo(self, time_out=8, update_function=None, echo_threshold=0.5):
        last_direction = None
        start = time.time()
        no_echo_start = 0
        try:
            while time.time() - start < time_out:
                self.next_frame()
                if self.pick_f():
                    self.log_debug('pick echo success')
                    return True
                if self.in_combat():
                    self.log_debug('pick echo has_target return fail')
                    return False
                echos = self.find_echos(threshold=echo_threshold)
                if not echos:
                    if no_echo_start == 0:
                        no_echo_start = time.time()
                    elif time.time() - no_echo_start > 3:
                        self.log_debug(f'walk front to_echo, no echos found, break')
                        break
                    next_direction = 'w'
                else:
                    no_echo_start = 0
                    echo = echos[0]
                    center_distance = echo.center()[0] - self.width_of_screen(0.5)
                    threshold = 0.05 if not last_direction else 0.15
                    if abs(center_distance) < self.height_of_screen(threshold):
                        if echo.y + echo.height > self.height_of_screen(0.65):
                            next_direction = 's'
                        else:
                            next_direction = 'w'
                    elif center_distance > 0:
                        next_direction = 'd'
                    else:
                        next_direction = 'a'
                last_direction = self._walk_direction(last_direction, next_direction)
                if update_function is not None:
                    update_function()
        finally:
            self._stop_last_direction(last_direction)

    def _walk_direction(self, last_direction, next_direction):
        if next_direction != last_direction:
            self._stop_last_direction(last_direction)
            if next_direction:
                self.send_key_down(next_direction)
        return next_direction

    def _stop_last_direction(self, last_direction):
        if last_direction:
            self.send_key_up(last_direction)
            self.sleep(0.01)
        return None

    def walk_to_box(self, find_function, time_out=30, end_condition=None, y_offset=0.05, x_threshold=0.07,
                    use_hook=False):
        start = time.time()
        while time.time() - start < time_out:
            if ended := self.do_walk_to_box(find_function, time_out=time_out - (time.time() - start),
                                            end_condition=end_condition, y_offset=y_offset,
                                            x_threshold=x_threshold, use_hook=use_hook):
                return ended

    def do_walk_to_box(self, find_function, time_out=30, end_condition=None, y_offset=0.05, x_threshold=0.07,
                       use_hook=False):
        if find_function:
            self.wait_until(lambda: (not end_condition or end_condition()) or find_function(), raise_if_not_found=True,
                            time_out=time_out)
        last_direction = None
        start = time.time()
        ended = False
        running = False
        last_target = None
        centered = False
        try:
            while time.time() - start < time_out:
                self.next_frame()
                if end_condition:
                    ended = end_condition()
                    if ended:
                        logger.info(f'do_walk_to_box ended {ended}')
                        break
                treasure_icon = find_function()
                if isinstance(treasure_icon, list):
                    if len(treasure_icon) > 0:
                        treasure_icon = treasure_icon[0]
                    else:
                        treasure_icon = None
                if treasure_icon:
                    last_target = treasure_icon
                if last_target is None:
                    next_direction = self.opposite_direction(last_direction)
                    self.log_info(self.tr('find_function not found, change to opposite direction'))
                else:
                    x, y = last_target.center()
                    y = max(0, y - self.height_of_screen(y_offset))
                    x_abs = abs(x - self.width_of_screen(0.5))
                    threshold = 0.04 if not last_direction else x_threshold
                    centered = centered or x_abs <= self.width_of_screen(threshold)
                    if not centered:
                        if x > self.width_of_screen(0.5):
                            next_direction = 'd'
                        else:
                            next_direction = 'a'
                    else:
                        if last_direction == 's':
                            center = 0.45
                        elif last_direction == 'w':
                            center = 0.6
                        else:
                            center = 0.5
                        if y > self.height_of_screen(center):
                            next_direction = 's'
                        else:
                            next_direction = 'w'
                if next_direction != last_direction:
                    if last_direction:
                        self.send_key_up(last_direction)
                        self.sleep(0.001)
                    last_direction = next_direction
                    if next_direction:
                        self.send_key_down(next_direction)
                if running:
                    if not self.find_one('on_the_wall', threshold=0.7):
                        self.log_info(self.tr('not on the wall, stop running'))
                        self.mouse_up(key='right')
                        running = False
                else:
                    if next_direction == 'w' and self.find_one('on_the_wall', threshold=0.7):
                        self.log_info(self.tr('on the wall, start running'))
                        running = True
                        self.mouse_down(key='right')
                        self.sleep(0.1)
                if use_hook and next_direction == 'w':
                    if self.find_one('tool_teleport', 0.75):
                        self.send_key(self.key_config['Tool Key'])
                        self.sleep(3)
                        continue
        finally:
            if last_direction:
                self.send_key_up(last_direction)
            if running:
                self.mouse_up(key='right')
        if not end_condition:
            return last_direction is not None
        else:
            return ended

    def opposite_direction(self, direction):
        if direction == 'w':
            return 's'
        elif direction == 's':
            return 'w'
        elif direction == 'a':
            return 'd'
        elif direction == 'd':
            return 'a'
        else:
            return 'w'

    def get_direction(self, location_x, location_y, screen_width, screen_height, centered, current_direction):
        """
        Determines the direction ('w', 'a', 's', 'd') closest to the screen center.
        Args:
            location_x: The x-coordinate of the point.
            location_y: The y-coordinate of the point.
            screen_width: The width of the screen.
            screen_height: The height of the screen.
        Returns:
            A string "w", "a", "s", or "d".
        """
        if screen_width <= 0 or screen_height <= 0:
            # Handle invalid dimensions, default based on horizontal position
            return "a" if location_x < screen_width / 2 else "d"
        center_x = screen_width / 2
        center_y = screen_height / 2
        # Calculate vector from point towards the center
        delta_x = center_x - location_x
        delta_y = center_y - location_y
        # Determine dominant direction based on vector magnitude
        direction = None
        if (abs(delta_x) > abs(delta_y) or (not current_direction and abs(delta_x) > 0.05 * screen_height)
                or abs(delta_x) > 0.15 * screen_height):
            # More horizontal movement needed
            return "a" if delta_x > 0 else "d"

            # More vertical movement needed (or equal)
        return "w" if delta_y > 0 else "s"

    def find_treasure_icon(self):
        box = self.box_of_screen(0.03, 0.1, 0.97, 0.81, hcenter=True, vcenter=True)
        # Downscaling blurs the thin icon when it starts on odd pixels (0.79 instead of 0.99 at 1440p),
        # and a still scene never changes that. Check at full size before reporting it missing.
        return (self.find_one('treasure_icon', box=box, threshold=0.8, target_height=720)
                or self.find_one('treasure_icon', box=box, threshold=0.8))

    def click(self, x=-1, y=-1, move_back=False, name=None, interval=-1, move=False, down_time=0.01, after_sleep=0,
              key="left"):
        if x == -1 and y == -1:
            x = self.width_of_screen(0.5)
            y = self.height_of_screen(0.5)
            move = False
            down_time = 0.01
        else:
            down_time = 0.2
        return super().click(x, y, move_back, name, interval, move=move, down_time=down_time, after_sleep=after_sleep,
                             key=key)

    def check_for_monthly_card(self):
        if (not getattr(self, 'in_sleep_check', False)
                and not getattr(self, '_checking_monthly_card', False)
                and self.should_check_monthly_card()):
            self._checking_monthly_card = True
            try:
                start = time.time()
                logger.info(f'check_for_monthly_card start check')
                if hasattr(self, 'in_combat') and self.in_combat():
                    logger.info(f'check_for_monthly_card in combat return')
                    return time.time() - start
                if self.in_team_and_world():
                    logger.info(f'check_for_monthly_card in team send sleep until monthly card popup')
                    monthly_card = self.wait_until(self.handle_monthly_card, time_out=120, raise_if_not_found=False)
                    logger.info(f'wait monthly card end {monthly_card}')
                    return time.time() - start
            finally:
                self._checking_monthly_card = False
        return 0

    def in_realm(self):
        return (not bool(getattr(self, 'treat_as_not_in_realm', False))
                and self.find_one('illusive_realm_exit', threshold=0.7, frame_processor=convert_bw)
                and self.in_team()[0]
                and not self.find_one('world_earth_icon', threshold=0.55, frame_processor=convert_bw))

    def in_world(self):
        return (self.find_one('world_earth_icon', threshold=0.55, frame_processor=convert_bw)
                and self.in_team()[0]
                and not self.find_one('illusive_realm_exit', threshold=0.7, frame_processor=convert_bw))

    def in_illusive_realm(self):
        return self.find_one('new_realm_4') and self.in_realm() and self.find_one('illusive_realm_menu', threshold=0.6)

    def walk_until_f(self, direction='w', time_out=1, raise_if_not_found=True, backward_time=0, target_text=None,
                     check_combat=False, running=False):
        logger.info(f'walk_until_f direction {direction} target_text: {target_text}')
        if not self.find_f_with_text(target_text=target_text):
            # 视角朝前
            self.middle_click(after_sleep=0.2)
            if backward_time > 0:
                if self.send_key_and_wait_f('s', raise_if_not_found, backward_time, target_text=target_text,
                                            running=running, check_combat=check_combat):
                    logger.info('walk backward found f')
                    return True
            if self.send_key_and_wait_f(direction, raise_if_not_found, time_out, target_text=target_text,
                                        running=running, check_combat=check_combat):
                logger.info('walk forward found f')
                return True
            return False
        else:
            return True

    @staticmethod
    def _parse_stamina_boxes(boxes):
        current = 0
        back_up = 0
        has_stamina = False
        for box in boxes:
            if match := stamina_re.search(box.name):
                current = int(match.group(1))
                has_stamina = True
            elif match := number_re.search(box.name):
                back_up = int(match.group(1))
        return current, back_up, has_stamina

    def get_stamina(self, time_out=0, screenshot_on_fail=True):
        boxes = self.wait_ocr(0.49, 0.0, 0.92, 0.10, time_out=time_out, raise_if_not_found=False,
                              match=[number_re, stamina_re])
        if not boxes:
            if screenshot_on_fail:
                self.screenshot('stamina_error')
            return -1, -1, -1
        current, back_up, has_stamina = self._parse_stamina_boxes(boxes)
        # 云游戏偶发 OCR 漏读高位数字（如 120/240 读成 1/240），小值时复读一次确认
        if not has_stamina or current < 60:
            self.sleep(0.3)
            self.next_frame()
            retry_boxes = self.ocr(0.49, 0.0, 0.92, 0.10, match=[number_re, stamina_re])
            if retry_boxes:
                r_current, r_back_up, r_has_stamina = self._parse_stamina_boxes(retry_boxes)
                if r_has_stamina and (not has_stamina or r_current > current):
                    logger.info(f'get_stamina recheck corrected: {current}/{back_up} -> {r_current}/{r_back_up}')
                    current, back_up = r_current, r_back_up
        self.info_set('current_stamina', current)
        self.info_set('back_up_stamina', back_up)
        return current, back_up, current + back_up

    def use_stamina(self, once=60, must_use=0):
        self.sleep(1)
        current, back_up, total = self.get_stamina()
        if current >= once * 2:
            used = once * 2
            use_double = True
            logger.info(f"当前体力大于等于双倍, {current} >= {once * 2}")
        elif must_use > once and total >= once * 2:
            used = once * 2
            use_double = True
            logger.info(f"当前加备用大于日常剩余所需, 使用双倍, {must_use} >= {once} and {total} >= {once * 2}")
        else:
            used = once
            use_double = False
            logger.info(f"使用单倍体力")
        if use_double:
            btn = self.click_dialog_right_button()
        else:
            btn = self.click_dialog_left_button()
        if self.wait_feature('gem_add_stamina', horizontal_variance=0.4, vertical_variance=0.05,
                             time_out=2, settle_time=0.5):  # 看是否需要使用备用体力
            self.click_relative(0.70, 0.71, hcenter=True, after_sleep=1)  # 点击确认
            self.click_relative(0.70, 0.71, hcenter=True, after_sleep=1)
            self.back(after_sleep=1)
            self.click(btn, after_sleep=1)

        current -= used
        must_use -= used
        total -= used
        if total < once:
            logger.info(f"stamina not enough to continue: current={current}, total={total}, once={once}")
            can_continue = False
        elif must_use <= 0 and current < once:
            can_continue = False
            logger.info(f"must_use completed, no need to use back_up: current={current}, total={total}")
        else:
            can_continue = True
        return can_continue, used

    def send_key_and_wait_f(self, direction, raise_if_not_found, time_out, running=False, target_text=None,
                            check_combat=False):
        if time_out <= 0:
            return
        self.send_key_down(direction)
        mouse_held = False
        try:
            if running:
                self.sleep(0.1)
                self.mouse_down(key='right')
                mouse_held = True
            f_found = self.wait_until(
                lambda: self.find_f_with_text(target_text=target_text) or (check_combat and self.in_combat()),
                time_out=time_out,
                raise_if_not_found=False)
        finally:
            self.send_key_up(direction)
            if mouse_held:
                self.mouse_up(key='right')
        if not f_found:
            if raise_if_not_found:
                raise CannotFindException(self.tr('cant find the f to enter'))
            else:
                logger.warning(f"can't find the f to enter")
                return False
        return f_found

    def run_until(self, condiction, direction, time_out, raise_if_not_found=False, running=False, target=False,
                  post_walk=0):
        if time_out <= 0:
            return
        self.send_key_down(direction)
        mouse_held = False
        result = None
        try:
            if running:
                self.sleep(0.1)
                logger.debug(f'run_until condiction {condiction} direction {direction}')
                self.mouse_down(key='right')
                mouse_held = True
            start = time.time()
            while time.time() - start < time_out:
                if result := condiction():
                    break
                if target:
                    self.middle_click(interval=0.5)
                self.sleep(0.02)
            if result and post_walk:
                self.sleep(post_walk)
        finally:
            self.send_key_up(direction)
            if mouse_held:
                self.mouse_up(key='right')

        if raise_if_not_found and not result:
            raise Exception(self.tr('wait condition failed while walking'))
        return result

    def is_moving(self):
        return False

    def handle_claim_button(self):
        while self.wait_until(self.has_claim, raise_if_not_found=False, time_out=1.5):
            self.sleep(0.5)
            self.send_key('esc')
            self.sleep(0.5)
            logger.info(f"handle_claim_button found a claim reward")
            return True

    def has_claim_stamina(self):
        return not self.in_team()[0] and self.find_one('claim_stamina_sign')

    def has_claim(self):
        return not self.in_team()[0] and self.find_one('claim_cancel_button_hcenter_vcenter', horizontal_variance=0.05,
                                                       vertical_variance=0.1, threshold=0.8)

    def test_absorb(self):
        # self.set_image('tests/images/absorb.png')
        image = cv2.imread('tests/images/absorb.png')
        result = self.executor.ocr_lib(image, use_det=True, use_cls=False, use_rec=True)
        self.logger.info(f'ocr_result {result}')

    def find_echos(self, threshold=0.3):
        """
        Main function to load ONNX model, perform inference, draw bounding boxes, and display the output image.

        Args:
            onnx_model (str): Path to the ONNX model.
            input_image (ndarray): Path to the input image.

        Returns:
            list: List of dictionaries containing detection information such as class_id, class_name, confidence, etc.
        """
        # Load the ONNX model
        ret = og.my_app.yolo_detect(self.frame, threshold=threshold, label=0)

        for box in ret:
            box.y += box.height * 1 / 3
            box.height = 1
        self.draw_boxes("echo", ret)
        return ret

    def yolo_find_all(self, threshold=0.3):
        """
        Main function to load ONNX model, perform inference, draw bounding boxes, and display the output image.

        Args:
            onnx_model (str): Path to the ONNX model.
            input_image (ndarray): Path to the input image.

        Returns:
            list: List of dictionaries containing detection information such as class_id, class_name, confidence, etc.
        """
        # Load the ONNX model
        boxes = og.my_app.yolo_detect(self.frame, threshold=threshold, label=-1)
        ret = sorted(boxes, key=lambda detection: detection.confidence, reverse=True)
        return ret

    def pick_echo(self):
        if self.find_f_with_text(target_text=self.absorb_echo_text()):
            self.send_key('f')
            if not self.handle_claim_button():
                self.log_debug('found a echo picked')
                return True

    def pick_f(self, handle_claim=True):
        if self.find_one('pick_up_f_hcenter_vcenter', box=self.f_search_box, threshold=0.8):
            self.send_key('f', after_sleep=1)
            if not handle_claim:
                return True
            if not self.handle_claim_button():
                self.log_debug('found a echo picked')
                return True

    def is_pick_f(self):
        f = self.find_one('pick_up_f_hcenter_vcenter', box=self.f_search_box,
                          threshold=0.8)
        if not f:
            return False
        dialog_search = f.copy(x_offset=f.width * 3, width_offset=f.width * 1.8, height_offset=f.height * 2,
                               y_offset=-f.height,
                               name='search_dialog')
        dialog_3_dots = self.find_feature('dialog_3_dots', box=dialog_search,
                                          threshold=0.6)
        return bool(dialog_3_dots)

    def walk_to_treasure(self, send_f=True, raise_if_not_found=True):
        self.log_info(self.tr('start walk_to_treasure'))
        time_out = 45 if self.is_browser() else 30
        if not self.walk_to_box(self.find_treasure_icon, time_out=time_out, end_condition=self.find_f_with_claim_text):
            if not self.walk_to_box(self.find_treasure_icon, time_out=time_out, end_condition=self.find_f_with_text):
                raise WaitFailedException(self.tr('can not walk to treasure!'))
        if send_f:
            self.walk_until_f(time_out=2, backward_time=0, raise_if_not_found=raise_if_not_found)
        self.sleep(1)

    def yolo_find_echo(self, use_color=False, turn=True, update_function=None, time_out=8, threshold=0.5):
        max_echo_count = 0
        if self.pick_echo():
            self.sleep(0.5)
            return True, True
        front_box = self.box_of_screen(0.35, 0.35, 0.65, 0.53, hcenter=True)
        color_threshold = 0.02
        for i in range(4):
            if turn:
                self.center_camera()
            echos = self.find_echos(threshold=threshold)
            max_echo_count = max(max_echo_count, len(echos))
            self.log_debug(f'max_echo_count {max_echo_count}')
            if echos:
                self.log_info(self.tr('yolo found echo {echos}').format(echos=echos))
                # return self.walk_to_box(self.find_echos, time_out=15, end_condition=self.pick_echo), max_echo_count > 1
                return self.walk_to_yolo_echo(update_function=update_function, time_out=time_out), max_echo_count > 1
            if use_color:
                color_percent = self.calculate_color_percentage(echo_color, front_box)
                self.log_debug(f'pick_echo color_percent:{color_percent}')
                if color_percent > color_threshold:
                    # if self.debug:
                    #     self.screenshot('echo_color_picked')
                    self.log_debug(f'found color_percent {color_percent} > {color_threshold}, walk now')
                    # return self.walk_to_box(self.find_echos, time_out=15, end_condition=self.pick_echo), max_echo_count > 1
                    return self.walk_to_yolo_echo(update_function=update_function), max_echo_count > 1
            if not turn and i == 0:
                return False, max_echo_count > 1
            self.send_key('a', down_time=0.05)
            self.sleep(0.5)

        self.center_camera()
        return False, max_echo_count > 1

    def center_camera(self):
        # Cloud game: clicking middle at (0.5, 0.5) first moves the CDP mouse to
        # the centre; a pointer-locked cloud game reads that move as a camera
        # turn, causing jumpy camera / wrong sensitivity. Use an in-place middle
        # click (no move) when the setting is on.
        if self.is_browser():
            from src import cloud_input
            # On stop the helper releases the button and re-raises, so we never
            # fall back to a second original click.
            if cloud_input.middle_click_in_place(self, down_time=0.2):
                self.sleep(1)
                return
        self.click(0.5, 0.5, down_time=0.2, key='middle')
        self.sleep(1)

    def turn_direction(self, direction):
        if direction != 'w':
            self.send_key(direction, down_time=0.05, after_sleep=0.5)
        self.center_camera()

    def walk_find_echo(self, backward_time=1, time_out=3):
        if self.walk_until_f(time_out=time_out, backward_time=backward_time, target_text=self.absorb_echo_text(),
                             raise_if_not_found=False, check_combat=True):  # find and pick echo
            logger.debug(f'farm echo found echo move forward walk_until_f to find echo')
            return self.pick_f()

    def incr_drop(self, dropped):
        if dropped:
            self.info['Echo Count'] = self.info.get('Echo Count', 0) + 1
            self.info['Echo per Hour'] = round(
                self.info.get('Echo Count', 0) / max(time.time() - self.start_time, 1) * 3600)

    def should_check_monthly_card(self):
        if self.next_monthly_card_start > 0:
            if 0 < time.time() - self.next_monthly_card_start < 120:
                return True
        return False

    def sleep(self, timeout):
        return super().sleep(timeout - self.check_for_monthly_card())

    def wait_in_team_and_world(self, time_out=10, raise_if_not_found=True, esc=False):
        success = self.wait_until(self.in_team_and_world, time_out=time_out, raise_if_not_found=raise_if_not_found,
                                  post_action=lambda: self.back(after_sleep=2) if esc else None)
        if success:
            self.sleep(0.5)
        return success

    def esc_world_confirm(self, send_esc=True):
        if send_esc:
            self.send_key('esc', after_sleep=1)
        self.click_dialog_right_button()
        self.wait_in_team_and_world(time_out=120)

    def _find_best_feature(self, feature_names, **kwargs):
        boxes = self.find_feature(feature_names, **kwargs)
        return find_highest_confidence_box(boxes) if boxes else None

    def click_dialog_right_button(self):
        confirm = self._find_best_feature([
            Labels.confirm_btn_hcenter_vcenter,
            Labels.confirm_btn_highlight_hcenter_vcenter,
        ])
        if not confirm:
            raise CannotFindException(self.tr("can't find dialog right button"))
        self.click(confirm, after_sleep=2)
        return confirm

    def esc_cancel(self, send_esc=True):
        if send_esc:
            self.send_key('esc', after_sleep=1)
        self.click_dialog_left_button()
        self.wait_in_team_and_world(time_out=120)

    def click_dialog_left_button(self) -> Box:
        cancel = self._find_best_feature([
            Labels.cancel_button_hcenter_vcenter,
            Labels.cancel_button_highlight_hcenter_vcenter,
        ])
        if not cancel:
            raise CannotFindException(self.tr("can't find dialog left button"))
        self.click(cancel, after_sleep=2)
        return cancel

    def back(self, *args, after_sleep=0, returning_to_main=False, **kwargs):
        if cloud_compat.compat_enabled() and self.is_browser():
            if self._cloud_back_brake is None:
                self._cloud_back_brake = cloud_compat.BackBrake()
            brake = self._cloud_back_brake
            if not brake.allow(returning_to_main):
                if not brake.warned:
                    self.log_warning(self.tr('Cloud ESC rate limit reached. Waiting before retrying.'))
                    brake.warned = True
                self.sleep(0.5)
                return False
        return super().back(*args, after_sleep=after_sleep, **kwargs)

    def dismiss_tap_to_continue(self, after_sleep=1.0):
        """关闭底部「点击空白处继续」等纯遮罩奖励提示；只在明确读到提示字时点击，绝不误点其它按钮。"""
        prompt_box = self.box_of_screen(0.22, 0.80, 0.78, 0.96, hcenter=True, vcenter=True, name='continue_prompt')
        matches = self.ocr(box=prompt_box, match=TAP_TO_CONTINUE_PATTERN, log=False)
        if not matches:
            return False
        self.log_info(f'dismiss tap-to-continue prompt: {matches[0].name}')
        self.click(matches[0], after_sleep=after_sleep)
        return True

    def _reset_main_esc_guard(self):
        self._main_esc_count = 0
        self._main_same_streak = 0
        self._main_esc_frames = []
        self._main_esc_close_clicks = 0
        self._main_pause_warned = False
        self._main_cap_warned = False

    def _has_esc_menu_close_button(self):
        frame = getattr(self, 'frame', None)
        if frame is None or getattr(frame, 'ndim', 0) < 3 or getattr(frame, 'size', 0) == 0:
            return False
        h, w = frame.shape[:2]
        roi = frame[int(0.036 * h):int(0.082 * h), int(0.928 * w):int(0.956 * w), :3]
        if roi.size == 0:
            return False
        white_pct = float(((roi[:, :, 0] > 200) & (roi[:, :, 1] > 200) & (roi[:, :, 2] > 200)).mean())
        return 0.06 <= white_pct <= 0.35

    def _is_esc_menu_open(self):
        try:
            return bool(self.find_one(Labels.esc_setting, threshold=MAIN_ESC_MENU_THRESHOLD,
                                      horizontal_variance=0.006, vertical_variance=0.006))
        except (TaskDisabledException, FinishedException):
            raise
        except Exception:
            return False

    def _probe_feature_best(self, name, variance=MAIN_DIAG_SEARCH_VARIANCE, frame_processor=None):
        frame = getattr(self, 'frame', None)
        executor = getattr(self, 'executor', None)
        fs = getattr(executor, 'feature_set', None) if executor is not None else None
        if frame is None or fs is None or getattr(frame, 'size', 0) == 0:
            return None
        try:
            fs.check_size(frame)
            fs.ensure_feature(name)
            feat = fs.feature_dict.get(name)
            if feat is None or feat.mat is None:
                return None
            h, w = frame.shape[:2]
            xo = max(2, round(w * variance))
            yo = max(2, round(h * variance))
            x1 = max(0, round(feat.x - xo))
            y1 = max(0, round(feat.y - yo))
            x2 = min(w, round(feat.x + feat.width + xo))
            y2 = min(h, round(feat.y + feat.height + yo))
            roi = frame[y1:y2, x1:x2, :3]
            tpl = feat.mat
            if frame_processor is not None:
                roi = frame_processor(roi)
            if roi.shape[0] < tpl.shape[0] or roi.shape[1] < tpl.shape[1]:
                return None
            if roi.ndim == 2 and tpl.ndim == 3:
                tpl = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY)
            elif roi.ndim == 3 and tpl.ndim == 2:
                roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            res = cv2.matchTemplate(roi, tpl, cv2.TM_CCOEFF_NORMED)
            np.nan_to_num(res, copy=False, nan=0.0, posinf=0.0, neginf=0.0)
            _, max_val, _, max_loc = cv2.minMaxLoc(res)
            dx = x1 + max_loc[0] - round(feat.x)
            dy = y1 + max_loc[1] - round(feat.y)
            return float(max_val), dx, dy, round(feat.x), round(feat.y), round(feat.scaling, 3)
        except Exception:
            return None

    def _diagnose_main_hud(self, reason, extra_ocr=False):
        frame = getattr(self, 'frame', None)
        shape = f'{frame.shape[1]}x{frame.shape[0]}' if frame is not None and getattr(frame, 'ndim', 0) >= 2 else 'None'
        if self.is_browser():
            dm = getattr(getattr(self, 'executor', None), 'device_manager', None)
            cap = getattr(dm, 'capture_method', None)
            geom = f' mode=browser browser_hwnd={getattr(cap, "hwnd", None)}'
            vis_flag = 'n/a'
        else:
            hw = getattr(getattr(getattr(self, 'executor', None), 'device_manager', None), 'hwnd_window', None)
            vis_flag = getattr(hw, 'visible', None) if hw is not None else None
            geom = ''
            if hw is not None:
                geom = (f' pos=({getattr(hw, "x", None)},{getattr(hw, "y", None)})'
                        f' client={getattr(hw, "client_width", None)}x{getattr(hw, "client_height", None)}'
                        f' win={getattr(hw, "window_width", None)}x{getattr(hw, "window_height", None)}')
        probes = []
        for name, proc in (
            ('char_1_text', None),
            ('char_2_text', None),
            ('char_3_text', None),
            (Labels.esc_setting.value, None),
            ('world_earth_icon', convert_bw),
        ):
            info = self._probe_feature_best(name, frame_processor=proc)
            if info is None:
                probes.append(f'{name}=n/a')
            else:
                score, dx, dy, _fx, _fy, scale = info
                probes.append(f'{name}={score:.3f}({dx:+d},{dy:+d},s={scale:g})')
        ocr_note = ''
        if extra_ocr:
            try:
                texts = self.ocr(box=self.box_of_screen(0.15, 0.03, 0.85, 0.78, hcenter=True, vcenter=True),
                                 log=False) or []
                snippet = ' | '.join(t.name for t in texts[:6] if getattr(t, 'name', ''))
                if snippet:
                    ocr_note = f' ocr=[{snippet}]'
            except (TaskDisabledException, FinishedException):
                raise
            except Exception:
                pass
        count = getattr(self, '_main_esc_count', 0)
        logger.warning(
            f'ensure_main[{reason}]: count={count} res={shape} hwnd_visible={vis_flag}{geom} '
            f'{" ".join(probes)}{ocr_note}'
        )
        if not getattr(self, '_main_diag_saved', False) and frame is not None:
            self._main_diag_saved = True
            try:
                self.screenshot('ensure_main_hud_miss')
            except Exception:
                pass

    def ensure_main(self, esc=True, time_out=30):
        if getattr(self, '_cloud_back_brake', None):
            self._cloud_back_brake.start_return()
        self.info_set('current task', f'wait main esc={esc}')
        self.login_screen_visible = False
        self._update_hwnd = None
        self._main_esc_count = 0
        self._main_esc_warn_at = 0.0
        self._main_grace_done = False
        self._main_esc_frames = []
        self._main_same_streak = 0
        self._main_esc_menu_bounce = 0
        self._main_esc_close_clicks = 0
        self._main_diag_saved = False
        self._main_pause_warned = False
        self._main_cap_warned = False
        if not self.logged_in:
            time_out = LOGIN_TIMEOUT
        # Finish each wait on an update frame so the framework never reports a
        # timeout during an update. Once progress disappears, login has its full budget.
        update_rounds = 0
        while True:
            self._update_seen = False
            if not self.wait_until(lambda: self.is_main(esc=esc) or self._update_seen,
                                   time_out=time_out, raise_if_not_found=False):
                if not self.logged_in:
                    _login_timeout(self, self.login_screen_visible)
                raise Exception(self.tr('Please start in game world and in team!'))
            if not self._update_seen:
                break
            update_rounds += 1
            if update_rounds >= 3:
                if not self.logged_in:
                    _login_timeout(self, self.login_screen_visible)
                raise Exception(self.tr('Please start in game world and in team!'))
        self.sleep(0.5)
        self.info_set('current task', f'in main esc={esc}')

    def is_main(self, esc=True):
        # An update can also close the client without a confirmation dialog.
        old_hwnd = getattr(self, '_update_hwnd', None)
        if old_hwnd and not self.logged_in and _login_window(self) != old_hwnd:
            _resume_login(self, old_hwnd)
            return False
        if self.in_team_and_world():
            self.logged_in = True
            if esc and self.in_realm():
                self.esc_world_confirm()
            return True
        if self.wait_login() or self.login_screen_visible:
            self._reset_main_esc_guard()
            return False
        if self.handle_monthly_card():
            self._reset_main_esc_guard()
            return False
        if self.handle_cloud_disconnect():
            self._reset_main_esc_guard()
            return self.in_team_and_world()
        if esc:
            if self.dismiss_tap_to_continue():
                self._reset_main_esc_guard()
                return False
            if not getattr(self, '_main_grace_done', True):
                # 刚启动/切窗时首帧可能尚未刷新: 先等 0.5s 复核, 避免在大世界误按 ESC 把菜单打开
                self._main_grace_done = True
                self.sleep(0.5)
                return False
            prev_count = getattr(self, '_main_esc_count', 0)
            if prev_count >= MAIN_MAX_ESC_COUNT:
                if not getattr(self, '_main_cap_warned', False):
                    self._main_cap_warned = True
                    self._diagnose_main_hud('esc_cap_paused', extra_ocr=True)
                self.sleep(1.5)
                return False
            frames = list(getattr(self, '_main_esc_frames', ()))
            prev_same = getattr(self, '_main_same_streak', 0)
            sig_before = _main_frame_signature(getattr(self, 'frame', None))
            same_streak = prev_same
            if sig_before is not None:
                if frames and frames[-1] is not None:
                    diff_prev = float(np.mean(np.abs(sig_before - frames[-1])))
                    same_streak = prev_same + 1 if diff_prev < 1.5 else 0
                else:
                    same_streak = 0
                frames.append(sig_before)
                if len(frames) > 6:
                    frames = frames[-6:]
            self._main_esc_frames = frames
            self._main_same_streak = same_streak
            if _has_main_esc_pingpong(frames):
                self._diagnose_main_hud('esc_pingpong', extra_ocr=True)
                raise CannotFindException(
                    'ensure_main: ESC toggled between two screens without reaching the game world; '
                    'stopped pressing ESC (see ensure_main_hud_miss screenshot and log).'
                )
            if same_streak >= MAIN_SAME_SCREEN_LIMIT:
                if not getattr(self, '_main_pause_warned', False):
                    self._main_pause_warned = True
                    self._diagnose_main_hud('esc_no_effect_paused', extra_ocr=True)
                self.sleep(1.5)
                return False
            count = prev_count + 1
            self._main_esc_count = count
            now = time.monotonic()
            if count >= 3 and now - getattr(self, '_main_esc_warn_at', 0.0) >= 10.0:
                self._main_esc_warn_at = now
                self._diagnose_main_hud('esc_retry')
            was_esc_menu = self._is_esc_menu_open()
            self.log_debug('main esc')
            sent = self.back(after_sleep=2, returning_to_main=True)
            if sent is False:
                # 云游戏退格刹车未实际发出 ESC 时不累计次数或帧历史
                self._main_esc_count = prev_count
                self._main_same_streak = prev_same
                if sig_before is not None and self._main_esc_frames:
                    self._main_esc_frames.pop()
                return False
            self.next_frame()
            if not was_esc_menu and self._is_esc_menu_open():
                # 刚才那一下 ESC 直接从大世界打开了终端菜单, 绕过云游戏退格刹车立即关回大世界
                super(BaseWWTask, self).back(after_sleep=1.0)
                self.next_frame()
                if self.in_team_and_world():
                    self.logged_in = True
                    if esc and self.in_realm():
                        self.esc_world_confirm()
                    return True
                bounce = getattr(self, '_main_esc_menu_bounce', 0) + 1
                self._main_esc_menu_bounce = bounce
                if bounce >= MAIN_ESC_MENU_MAX_BOUNCE:
                    self._diagnose_main_hud('esc_menu_toggle_abort')
                    raise CannotFindException(
                        'ensure_main: ESC opened the pause menu from the game world, '
                        'but the team HUD could not be recognized. Stopped pressing ESC '
                        '(check resolution/filters and ensure_main_hud_miss screenshot).'
                    )
                self._diagnose_main_hud('esc_menu_opened_retry')
                self.sleep(0.5)
                return False
            if (was_esc_menu
                    and getattr(self, '_main_esc_close_clicks', 0) < MAIN_ESC_CLOSE_CLICK_LIMIT
                    and self._is_esc_menu_open()
                    and self._has_esc_menu_close_button()):
                close_clicks = getattr(self, '_main_esc_close_clicks', 0) + 1
                self._main_esc_close_clicks = close_clicks
                self.log_warning(
                    f'ensure_main: ESC did not close terminal menu; clicking close button '
                    f'{ESC_MENU_CLOSE_POS} ({close_clicks}/{MAIN_ESC_CLOSE_CLICK_LIMIT})'
                )
                self.click_relative(*ESC_MENU_CLOSE_POS, after_sleep=1.0, name='esc_menu_close')
                self.next_frame()
                if self.in_team_and_world():
                    self.logged_in = True
                    if esc and self.in_realm():
                        self.esc_world_confirm()
                    return True
                return False
            return False

    def find_cloud_disconnect(self):
        """云游戏断线弹窗: 返回 '退出游戏' 按钮, 否则 None。"""
        if not self.is_browser():
            return None
        texts = self.ocr(box=self.box_of_screen(0.2, 0.25, 0.8, 0.75, hcenter=True, vcenter=True),
                         name='cloud_disconnect', log=self.debug)
        if not self.find_boxes(texts, match=CLOUD_DISCONNECT_TEXTS):
            return None
        return self.find_boxes(texts, match=CLOUD_EXIT_GAME_TEXTS) or None

    def handle_cloud_disconnect(self):
        """云游戏断线(如长时间无操作的 1020/4012 错误)后退出到云游戏首页, 再点进入游戏重新登录。"""
        exit_game = self.find_cloud_disconnect()
        if not exit_game:
            return False
        self.log_info(self.tr('Cloud game disconnected, re-entering the game'), notify=True)
        self.click(exit_game[0], after_sleep=3)
        self.logged_in = False
        # wait_login 在云游戏首页点击"进入游戏", 进游戏后处理登录/月卡, 回到大世界后返回 True
        self.wait_until(self.wait_login, time_out=CLOUD_RELOGIN_TIMEOUT, raise_if_not_found=True,
                        settle_time=1)
        return True

    def wait_login(self):
        self.login_screen_visible = False
        if not self.logged_in:
            if self.in_team_and_world():
                self.logged_in = True
                return True
            self.handle_monthly_card()
            if login_close := self.find_one('login_close', horizontal_variance=0.15, vertical_variance=0.1):
                self.click(login_close, after_sleep=1)
                self.log_info(self.tr('Close the notice!'))
                return False
            texts = self.ocr(log=self.debug)

            if self.find_boxes(texts, match=UPDATE_RESTART):
                self.login_screen_visible = True
                confirm = self.find_boxes(texts, match=UPDATE_CONFIRM)
                if not confirm:
                    return False
                self.log_info(self.tr('Game update completed; the game will restart'))
                old_hwnd = _login_window(self)
                if self.click(confirm) and old_hwnd:
                    _resume_login(self, old_hwnd)
                return False
            # An error dialog can leave the download bar visible underneath.
            if self.find_boxes(texts, match=UPDATE_ERROR):
                self.login_screen_visible = True
                self.sleep(3)
                return False
            if progress := self.find_boxes(texts, match=UPDATE_PROGRESS):
                self.login_screen_visible = True
                now = time.monotonic()
                if now >= getattr(self, '_next_update_log', 0):
                    logger.info(f'Waiting for game update: {progress[0].name}')
                    self._next_update_log = now + 60
                self._update_seen = True
                self._update_hwnd = _login_window(self)
                self.sleep(3)
                return False

            login_box = self.box_of_screen(0.3, 0.3, 0.7, 0.7, hcenter=True, vcenter=True)
            if login := self.find_boxes(texts,
                                        boundary=login_box,
                                        match=LOGIN_TEXTS):
                self.login_screen_visible = True
                if not self.find_boxes(texts, boundary=login_box, match="+86"):
                    # the game may be auto logging in with saved credentials, wait and
                    # confirm the login button is still there before clicking (#1356)
                    self.sleep(LOGIN_CLICK_SETTLE_TIME)
                    texts = self.ocr(log=self.debug)
                    login = self.find_boxes(texts, boundary=login_box,
                                            match=LOGIN_TEXTS)
                    self.login_screen_visible = bool(login)
                    if login and not self.find_boxes(texts, boundary=login_box,
                                                     match="+86"):
                        self.click(login, after_sleep=1)
                        self.log_info(self.tr('Click the Login button!'))
                return False
            if agree := self.find_boxes(texts, boundary=login_box, match="同意"):
                self.log_debug(f'found agree {agree}')
                if self.find_boxes(texts, boundary=login_box, match=re.compile("隐私")):
                    self.click(agree, after_sleep=1)
                    self.log_info(self.tr('Click the Agree button!'))
                return False

            if start := self.find_boxes(texts, boundary='bottom_right', match=["开始游戏", re.compile("进入游戏")]):
                if not self.find_boxes(texts, boundary='bottom_right', match=LOGIN_TEXTS):
                    self.click(start)
                    self.log_info(self.tr('Click Start Game! {start}').format(start=start))
                    return False
            if switch_login := self.find_one(Labels.switch_account, vertical_variance=0.1, threshold=0.7):
                if boxes := self.find_boxes(texts, boundary=self.box_of_screen(0.37, 0.63, 0.63, 0.99, hcenter=True,
                                                                               vcenter=True)):
                    self.login_screen_visible = bool(self.find_boxes(boxes, match=CONNECT_TEXT))
                    # The side template may also match a HUD icon. Never click unrelated lower text.
                    if not self.login_screen_visible:
                        return False
                    self.log_info(self.tr('wait_login {switch_login} {boxes}').format(switch_login=switch_login, boxes=boxes))
                    self.click_relative(0.503, 0.926, hcenter=True, vcenter=True, after_sleep=3)
                    return False

    def in_team_and_world(self):
        return self.in_team()[
            0]  # and self.find_one(f'gray_book_button', threshold=0.7, canny_lower=50, canny_higher=150)

    def get_angle_between(self, my_angle, angle):
        if my_angle > angle:
            to_turn = angle - my_angle
        else:
            to_turn = -(my_angle - angle)
        if to_turn > 180:
            to_turn -= 360
        elif to_turn < -180:
            to_turn += 360
        return to_turn

    def get_my_angle(self):
        return self.rotate_arrow_and_find()[0]

    def rotate_arrow_and_find(self):
        arrow_template = self.get_feature_by_name('arrow')
        original_mat = arrow_template.mat
        max_conf = 0
        max_angle = 0
        max_target = None
        max_mat = None
        (h, w) = arrow_template.mat.shape[:2]
        # self.log_debug(f'turn_east h:{h} w:{w}')
        center = (w // 2, h // 2)
        target_box = self.get_box_by_name('arrow')
        # if self.debug:
        #     self.screenshot('arrow_original', original_ mat)
        for angle in range(0, 360):
            # Rotate the template image
            rotation_matrix = cv2.getRotationMatrix2D(center, -angle, 1.0)
            template = cv2.warpAffine(original_mat, rotation_matrix, (w, h))
            # mask = np.where(np.all(template == [0, 0, 0], axis=2), 0, 255).astype(np.uint8)

            target = self.find_one(box=target_box,
                                   template=template, threshold=0.01)
            # if self.debug and angle % 90 == 0:
            #     self.screenshot(f'arrow_rotated_{angle}', arrow_template.mat)
            if target and target.confidence > max_conf:
                max_conf = target.confidence
                max_angle = angle
                max_target = target
                # max_mat = template
        # arrow_template.mat = original_mat
        # arrow_template.mask = None
        # if self.debug and max_mat is not None:
        #     self.screenshot('max_mat',frame=max_mat)
        # self.log_debug(f'turn_east max_conf: {max_conf} {max_angle}')
        return max_angle, max_target

    def get_mini_map_turn_angle(self, feature, threshold=0.72, x_offset=0, y_offset=0):
        box = self.get_box_by_name('box_minimap')
        target = self.find_one(feature, box=box, threshold=threshold)
        if not target:
            self.log_info(self.tr('Can not find {feature} on minimap').format(feature=feature))
            return None
        else:
            self.log_debug(f'found {box} on minimap')
        target.x += target.width * x_offset
        target.y += target.height * y_offset
        direction_angle = calculate_angle_clockwise(box, target)
        my_angle = self.get_my_angle()
        to_turn = self.get_angle_between(my_angle, direction_angle)
        self.log_info(self.tr('angle: {my_angle}, to_turn: {to_turn}').format(my_angle=my_angle, to_turn=to_turn))
        return to_turn

    def _stop_movement(self, current_direction):
        """Releases keys and mouse to stop character movement."""
        if current_direction is not None:
            self.mouse_up(key='right')
            self.send_key_up(current_direction)

    def _navigate_based_on_angle(self, angle, current_direction, current_adjust):
        """
        Core navigation logic to adjust movement based on a target angle.
        This contains the shared logic from the original functions.

        Returns a tuple: (new_direction, new_adjust, should_continue)
        - new_direction: The updated movement direction ('w', 'a', 's', 'd').
        - new_adjust: The updated adjustment state.
        - should_continue: A boolean indicating if the calling loop should `continue`.
        """
        # 1. Handle minor adjustments if already moving forward
        if current_direction == 'w':
            if 10 <= angle <= 80:
                minor_adjust = 'd'
            elif -80 <= angle <= -10:
                minor_adjust = 'a'
            else:
                minor_adjust = None

            if minor_adjust:
                self.send_key_down(minor_adjust)
                try:
                    self.sleep(0.1)
                    self.middle_click(down_time=0.1)
                finally:
                    self.send_key_up(minor_adjust)
                self.sleep(0.01)
                # Tell the caller to continue to the next loop iteration
                return current_direction, current_adjust, True

        # 2. Clean up any previous adjustments
        if current_adjust:
            self.send_key_up(current_adjust)
            current_adjust = None

        # 3. Determine the major new direction based on the angle
        if -45 <= angle <= 45:
            new_direction = 'w'
        elif 45 < angle <= 135:
            new_direction = 'd'
        elif -135 < angle <= -45:
            new_direction = 'a'
        else:
            new_direction = 's'

        # 4. Change direction if needed
        if current_direction != new_direction:
            self.log_info(self.tr('changed direction {angle} {current_direction} -> {new_direction}').format(angle=angle, current_direction=current_direction, new_direction=new_direction))
            if current_direction:
                self.mouse_up(key='right')
                self.send_key_up(current_direction)
                self.wait_until(self.in_combat, time_out=0.2)
            self.turn_direction(new_direction)
            self.send_key_down('w')
            self.wait_until(self.in_combat, time_out=0.2)
            self.mouse_down(key='right')
            current_direction = 'w'  # After turning, we always move forward
            self.wait_until(self.in_combat, time_out=1)

        return current_direction, current_adjust, False

    def in_team(self):
        c1 = self.find_one('char_1_text',
                           threshold=0.8)
        c2 = self.find_one('char_2_text',
                           threshold=0.8)
        c3 = self.find_one('char_3_text',
                           threshold=0.8)
        arr = [c1, c2, c3]
        # logger.debug(f'in_team check {arr}')
        current = -1
        exist_count = 0
        for i in range(len(arr)):
            if arr[i] is None:
                if current == -1:
                    current = i
            else:
                exist_count += 1
        if exist_count == 2 or exist_count == 1:
            self.logged_in = True
            self.note_team_hud(True)
            return True, current, exist_count + 1
        else:
            self.note_team_hud(False)
            return False, -1, exist_count + 1

    def note_team_hud(self, visible):
        """记下这一帧队伍 HUD 在不在 (team_hud), 按画面是哪一刻截的算, 同一帧读几遍只算一次。"""
        at = getattr(getattr(self, 'executor', None), '_last_frame_time', None)
        if at is None:
            at = time.time()
        seen, missing, gone = self.team_hud
        if visible:
            if at > seen:
                self.team_hud = (at, missing, gone)
        elif at > gone:
            if missing <= seen or at - gone > TEAM_HUD_GAP:
                missing = at
            self.team_hud = (seen, missing, at)

        # Function to check if a component forms a ring

    def find_monthly_card(self):
        # Mail screens can match this template at scores up to 0.72 (issue #1890).
        return self.find_one('monthly_card', threshold=0.75, horizontal_variance=0.05, vertical_variance=0.05)

    def handle_monthly_card(self):
        monthly_card = self.find_monthly_card()
        # self.screenshot('monthly_card1')
        if monthly_card is not None:
            self.set_check_monthly_card(next_day=True)
            self.log_info(self.tr('monthly_card found click'))
            self.click_relative(0.50, 0.89)
            super().sleep(2)
            self.click_relative(0.50, 0.89)
            super().sleep(2)
            self.wait_until(self.in_team_and_world, time_out=10,
                            post_action=lambda: self.click_relative(0.50, 0.89, after_sleep=1))
        return monthly_card is not None

    @property
    def game_lang(self):
        if '鸣潮' in self.hwnd_title or self.is_browser():
            return 'zh_CN'
        elif 'Wuthering' in self.hwnd_title:
            return 'en_US'
        elif '鳴潮' in self.hwnd_title:
            return 'zh_TW'
        return 'unknown_lang'

    def redeem_codes_once(self, claim_mail=False):
        """Redeem the player-entered codes once per account (UID). No-op when no codes are configured."""
        from src.task.RedeemCodeTask import RedeemCodeTask
        redeem_task = self.get_task_by_class(RedeemCodeTask)
        return redeem_task.redeem_if_needed(claim_mail) if redeem_task else False

    def open_esc_menu(self):
        self.send_key_down('alt')
        try:
            self.sleep(0.05)
            self.click_relative(0.95, 0.04)
        finally:
            self.send_key_up('alt')
        self.sleep(0.5)

    def open_boss_book(self, name, after_sleep=2):
        self.log_info(self.tr('open_boss_book {name}').format(name=name))
        x = 0.24
        self.sleep(0.4)
        if name == 'ningsu':
            y = 0.4
        elif name == 'moni':
            y = 0.3
        elif name == 'qiangdi':
            y = 0.49
        elif name == 'wuyin':
            y = 0.73
        elif name == 'zhange':
            y = 0.61
        elif name == 'canxiang':
            y = 0.83
        elif name == 'mengyan':
            self.click_relative(0.356, 0.882, after_sleep=after_sleep)
            y = 0.86
        else:
            raise Exception(self.tr('unknown_lang {name}').format(name=name))
        self.click_relative(x, y, after_sleep=after_sleep, name=name)

    def _terminal_guidebook_entry(self):
        if not self._is_esc_menu_open():
            return None
        entries = self.ocr(0.38, 0.20, 0.96, 0.88, match=GUIDEBOOK_TITLE_PATTERN, log=False)
        return entries[0] if len(entries) == 1 else None

    def _open_book_from_terminal(self):
        self.log_info(self.tr('send f2 key mouse key to open the book'))
        self.send_key('esc', down_time=0.08, after_sleep=1.0)
        entry = self.wait_until(self._terminal_guidebook_entry, time_out=5, settle_time=0.3,
                                raise_if_not_found=False)
        if not entry:
            return False
        cx, cy = entry.center()
        self.click(cx, max(round(self.height * 0.12), cy - round(self.height * 0.085)), after_sleep=0.5)
        return bool(self.wait_until(lambda: not self._is_esc_menu_open(), time_out=3.5, raise_if_not_found=False))

    def openF2Book(self, feature="gray_book_all_monsters", *, select_tab=True):
        if hasattr(self, 'reset_to_false'):
            self.reset_to_false('opening book')
        self.ensure_main()
        book_key = self.key_config.get('Guidebook Key', self.key_config.get('索拉指南', 'f2'))
        key_down = 0.08 if self.is_browser() else 0.02
        self.log_info(self.tr('click {book_key} to open the book').format(book_key=book_key))
        if self.in_team_and_world():
            self.send_key(book_key, down_time=key_down, after_sleep=1.0)
            self.log_info(self.tr('send {book_key} key to open').format(book_key=book_key))
            self.wait_until(lambda: not self.in_team_and_world(), time_out=3.5, raise_if_not_found=False)
        if self.in_team_and_world():
            if self.is_browser():
                self._open_book_from_terminal()
            else:
                self.log_info(self.tr('send f2 key mouse key to open the book'))
                self.send_key_down('alt')
                try:
                    self.sleep(0.15)
                    self.click_relative(0.7745, 0.0471)
                    self.sleep(0.1)
                finally:
                    self.send_key_up('alt')
                self.wait_until(lambda: not self.in_team_and_world(), time_out=3.5, raise_if_not_found=False)
        gray_book_boss = self.wait_book(feature)
        if not gray_book_boss:
            self.log_error(self.tr("can't find gray_book_boss, make sure f2 is the hotkey for book"), notify=True)
            raise Exception(self.tr("can't find gray_book_boss, make sure f2 is the hotkey for book"))
        self.sleep(2)
        if select_tab:
            self.click_box(gray_book_boss, after_sleep=1.5)
        return gray_book_boss

    def click_traval_button(self):
        for feature_name in ['fast_travel_custom', 'gray_teleport', 'remove_custom']:
            if self.find_one(feature_name, threshold=0.7):
                self.sleep(0.5)
                feature = self.find_one(feature_name, threshold=0.7)
                if not feature:
                    continue
                self.click(feature, after_sleep=1)
                if feature.name == 'fast_travel_custom':
                    if confirm := self.wait_feature(
                            ['confirm_btn_hcenter_vcenter', 'confirm_btn_highlight_hcenter_vcenter'],
                            raise_if_not_found=False,
                            threshold=0.6,
                            time_out=2):
                        self.click(0.49, 0.55, after_sleep=0.5)  # 点击不再提醒
                        self.click(confirm, after_sleep=0.5)
                        self.click_confirm()
                if feature.name != 'remove_custom':
                    self.wait_click_skip_dialog_confirm()
                return True

    def click_confirm(self, timeout=1):
        return self.wait_click_feature(
            ['confirm_btn_hcenter_vcenter', 'confirm_btn_highlight_hcenter_vcenter'],
            relative_x=-1, raise_if_not_found=False,
            threshold=0.6,
            time_out=timeout)

    def click_skip_dialog_confirm(self):
        skip_dialog_confirm = self._find_best_feature(
            ['confirm_btn_hcenter_vcenter', 'confirm_btn_highlight_hcenter_vcenter'],
            horizontal_variance=0.1,
            vertical_variance=0.1,
        )
        if not skip_dialog_confirm:
            return False

        skip_dialog_check = self.find_one(
            'skip_dialog_check',
            horizontal_variance=0.1,
            vertical_variance=0.1,
        )
        if not skip_dialog_check:
            check_feature = self.get_feature_by_name('skip_dialog_check')
            wide_check_template = cv2.resize(
                check_feature.mat,
                (0, 0),
                fx=WIDE_MODE_UI_SCALE,
                fy=WIDE_MODE_UI_SCALE,
                interpolation=cv2.INTER_AREA,
            )
            skip_dialog_check = self.find_one(
                'skip_dialog_check',
                box=self.box_of_screen(0.35, 0.45, 0.55, 0.65),
                template=wide_check_template,
            )
        if not skip_dialog_check:
            return False

        logger.info('confirm dialog exists, click confirm')
        self.sleep(0.5)
        self.click(skip_dialog_check)
        self.sleep(0.5)
        self.click(skip_dialog_confirm)
        self.sleep(0.2)
        return True

    def wait_click_skip_dialog_confirm(self, time_out=3):
        return self.wait_until(
            self.click_skip_dialog_confirm,
            time_out=time_out,
            raise_if_not_found=False,
        )

    def click_team_challenge(self):
        self.wait_click_feature('team_start_challenge', raise_if_not_found=True, click_after_delay=0.5, after_sleep=1)
        self.wait_click_skip_dialog_confirm()

    def wait_click_travel(self):
        self.wait_until(self.click_traval_button, raise_if_not_found=True, time_out=10)

    def wait_book(self, feature="gray_book_all_monsters", time_out=3):
        gray_book_boss = self.wait_until(
            lambda: self.find_one(feature, box='box_gray_book',
                                  threshold=0.5),
            time_out=time_out, settle_time=1)
        logger.info(f'found gray_book_boss {gray_book_boss}')
        # if self.debug:
        #     self.screenshot(feature)
        return gray_book_boss

    def check_main(self):
        if not self.in_team()[0]:
            self.click_relative(0, 0)
            self.send_key('esc')
            self.sleep(1)
            if not self.in_team()[0]:
                raise Exception(self.tr('must be in game world and in teams'))
        return True

    def _find_book_scroll_top(self):
        box = self.box_of_screen(0.969, 0.191, 0.978, 0.271, name="bar")
        self.draw_boxes(boxes=box, color="blue")
        min_width = self.width_of_screen(5 / 2560)
        min_height = self.height_of_screen(10 / 1440)
        boxes = find_color_rectangles(self.frame, book_bar_color, min_width, min_height, threshold=0.8, box=box)
        if not boxes:
            return 424 / 2160
        bar = boxes[0]
        self.draw_boxes(boxes=bar, color="red")
        return bar.y / self.height

    def _field_boss_target(self, serial_number):
        # F2 4.0.1, normalized to 1080p. Section breaks add ~68px to the
        # usual 153px pitch. A track click aligns the near edge of the thumb.
        headers = sum(serial_number >= row for row in (2, 3, 5, 9, 16, 17))
        row_y = 357 + (serial_number - 1) * 153 + headers * 68

        def locate(frame):
            if frame is None:
                return None
            height, width = frame.shape[:2]
            if abs(width / height - 16 / 9) > .02:
                return None
            track = cv2.resize(frame[:, :, :3], (1920, 1080))[214:951, 1867:1871]
            bright = np.flatnonzero(track.min(axis=2).mean(axis=1) > 165)
            if not 120 <= len(bright) <= 129 or bright[-1] - bright[0] > len(bright) + 3:
                return None
            expected = row_y - bright[0] * 5.81
            if 240 <= expected <= 950:
                buttons = self.find_feature('boss_proceed', box=self.box_of_screen(.9113, .217, .9613, .881),
                                            threshold=.8, frame=frame)
                matches = [b for b in buttons if abs((b.y + b.height / 2) * 1080 / height - expected) < 53]
                if len(matches) == 1:
                    return matches[0], None
                if len(matches) > 1:
                    return None, None
            edge = bright[-1] if expected > 590 else bright[0]
            return None, float(np.clip(214 + edge + (expected - 590) / 5.81, 216, 950))

        frame = self.frame
        initial = locate(frame)
        if initial is None:
            return None
        button, destination = initial
        if destination is not None:
            self.click(BOOK_SCROLL_X, destination / 1080, move=True, after_sleep=.5)
            frame = self.frame
            button, _ = locate(frame) or (None, None)
        if button is not None:
            fresh = self.next_frame()
            confirmed, _ = locate(fresh) or (None, None)
            if confirmed is not None and frame.shape == fresh.shape and abs(button.y - confirmed.y) <= max(3, round(3 * frame.shape[0] / 1080)):
                return confirmed
        raise Exception(self.tr("can't find boss_proceed after scroll"))

    def _wait_book_destination(self, serial_number, structure):
        feature = self.wait_until(
            lambda: self._find_best_feature(['fast_travel_custom', 'gray_teleport', 'remove_custom', *TEAM_SCREEN_FEATURES]),
            time_out=10, settle_time=0.5, raise_if_not_found=True)
        return feature.name in TEAM_SCREEN_FEATURES

    def click_on_book_target(self, serial_number: int, total_number: int, structure: list[int] = None):
        def get_cross_count(structure, sn):
            current_sum = 0
            cross_count = 0
            for s in structure:
                current_sum += s
                if sn > current_sum:
                    cross_count += 1
                else:
                    break
            return cross_count

        self.sleep(0.5)
        bar_bottom = 0.8806
        bar_x = 0.9730
        header_h = 0.028  # calibrated header height (~40px @1440), replaces separator=0.01
        cross_count = 0
        container_max_rows = 4
        target_index = -1

        bar_top = self._find_book_scroll_top()
        target = None
        if structure is None and total_number == FIELD_BOSS_COUNT:
            target = self._field_boss_target(serial_number)

        if target is None:
            if serial_number <= container_max_rows:
                target_index = serial_number - 1
            else:
                calib_cross = get_cross_count(structure, serial_number) if structure else 0
                calib_container_h = (bar_bottom - bar_top - (len(structure) - 1) * header_h) if structure else (
                            bar_bottom - bar_top)
                calib_item_h = calib_container_h / total_number if total_number else 0
                calib_y = min(bar_top + calib_item_h * serial_number + calib_cross * header_h, bar_bottom)
                to_click_y = calib_y
                item_h = calib_item_h
                self.click(bar_x, to_click_y, after_sleep=1)
            btns = self.find_feature('boss_proceed', box=self.box_of_screen(0.9113, 0.229, 0.9613, 0.861), threshold=0.8)
            # adaptive retry: closed-loop correction for residual underscroll (found 3/4 with low max_y)
            if not target_index > -1 and btns and len(btns) in (3, 4) and structure and serial_number > container_max_rows:
                max_y = max(b.y / self.height for b in btns)
                if max_y < 0.73:
                    retry_y = min(to_click_y + item_h * 0.55, bar_bottom) if 'item_h' in locals() and item_h else min(
                        to_click_y + 0.018, bar_bottom)
                    self.click(bar_x, retry_y, after_sleep=1)
                    btns = self.find_feature('boss_proceed', box=self.box_of_screen(0.9113, 0.229, 0.9613, 0.861),
                                             threshold=0.8)
            if not btns:
                raise Exception(self.tr("can't find boss_proceed"))
            if target_index > -1:
                if target_index < len(btns):
                    target = btns[target_index]
                else:
                    # Fallback: not enough visible rows, scroll with calibrated header
                    calib_cross2 = get_cross_count(structure, serial_number) if structure else 0
                    calib_h2 = (bar_bottom - bar_top - (len(structure) - 1) * header_h) if structure else (
                                bar_bottom - bar_top)
                    calib_y2 = min(bar_top + (calib_h2 / total_number) * serial_number + calib_cross2 * header_h,
                                   bar_bottom) if total_number else bar_bottom
                    self.click(bar_x, calib_y2, after_sleep=1)
                    btns = self.find_feature('boss_proceed', box=self.box_of_screen(0.9113, 0.229, 0.9613, 0.861),
                                             threshold=0.8)
                    if not btns:
                        raise Exception(self.tr("can't find boss_proceed after scroll"))
                    target = max(btns, key=lambda box: box.y)
            else:
                target = max(btns, key=lambda box: box.y)
        self.draw_boxes(boxes=target, color="red")
        self.click(target, after_sleep=1)
        return self._wait_book_destination(serial_number, structure)

    def change_time_to_night(self):
        logger.info('change time to night')
        self.send_key("esc")
        self.sleep(1)
        self.click_relative(0.71, 0.96)
        self.sleep(2)
        self.click_relative(0.19, 0.14)
        self.sleep(1)

        # 调整时间到晚上
        for _ in range(3):
            self.click_relative(0.82, 0.53)
            self.sleep(1)

        self.click_relative(0.52, 0.90)
        self.sleep(6)
        self.send_key("esc")
        self.sleep(1)
        self.send_key("esc")
        self.sleep(1)

    def jump(self, after_sleep=0.01):
        self.send_key(self.key_config.get('Jump Key'), after_sleep=after_sleep)


book_bar_color = {
    "r": (190, 255),
    "g": (190, 255),
    "b": (190, 255),
}

echo_color = {
    'r': (200, 255),  # Red range
    'g': (150, 220),  # Green range
    'b': (130, 170)  # Blue range
}


def calculate_angle_clockwise(box1, box2):
    """
    Calculates angle (radians) from horizontal right to line (x1,y1)->(x2,y2).
    Positive clockwise, negative counter-clockwise.
    """
    x1, y1 = box1.center()
    x2, y2 = box2.center()
    dx = x2 - x1
    dy = y2 - y1
    # math.atan2(dy, dx) gives angle from positive x-axis, positive CCW.
    # Negate for positive CW convention.

    degree = math.degrees(math.atan2(dy, dx))
    if degree < 0:
        degree += 360
    return degree


lower_white = np.array([244, 244, 244], dtype=np.uint8)
lower_white_none_inclusive = np.array([240, 240, 240], dtype=np.uint8)
# 技能图标冷却时整体压暗, CD 数字从纯白降到约 137 灰度(半透明白)。
# 近白阈值(240)会把它们和背景一起抹掉, 于是 CD 读成 0、技能被误判为可用而空按。
# 120 既能取到这种灰白数字, 实测又不会把普通暗背景误判成文字。
lower_dim_text = np.array([120, 120, 120], dtype=np.uint8)
upper_white = np.array([255, 255, 255], dtype=np.uint8)
black = np.array([0, 0, 0], dtype=np.uint8)


def isolate_white_text_to_black(cv_image):
    """
    Converts pixels in the near-white range (244-255) to black,
    and all others to white.
    Args:
        cv_image: Input image (NumPy array, BGR).
    Returns:
        Black and white image (NumPy array), where matches are black.
    """
    match_mask = cv2.inRange(cv_image, black, lower_white_none_inclusive)
    output_image = cv2.cvtColor(match_mask, cv2.COLOR_GRAY2BGR)

    return output_image


def isolate_dim_text_to_black(cv_image):
    """CD 数字处于"冷却暗态"时的前处理。

    技能图标冷却时会被整体压暗, 数字化成约 137 灰度的半透明白;
    近白阈值(240)会把它们和背景一起抹掉, 于是 CD 读成 0、技能被误判为可用。
    这里把 >120 的像素当文字, 只用于近白阈值一个数字都读不到的情况。
    """
    match_mask = cv2.inRange(cv_image, black, lower_dim_text)
    output_image = cv2.cvtColor(match_mask, cv2.COLOR_GRAY2BGR)

    return output_image


def convert_bw(cv_image):
    match_mask = cv2.inRange(cv_image, lower_white, upper_white)
    output_image = cv2.cvtColor(match_mask, cv2.COLOR_GRAY2BGR)
    return output_image


lower_icon_white = np.array([210, 210, 210], dtype=np.uint8)
upper_icon_white = np.array([255, 255, 255], dtype=np.uint8)


def convert_dialog_icon(cv_image):
    match_mask = cv2.inRange(cv_image, lower_icon_white, upper_icon_white)
    output_image = cv2.cvtColor(match_mask, cv2.COLOR_GRAY2BGR)
    return output_image


def isolate_gua_strokes(image):
    """
    Keeps the white strokes of Buling's hexagram glyphs (卦象 艮/震) and drops the colored halo behind them.

    A pixel's minimum channel is only high when the pixel is close to white, and the top-hat keeps thin
    bright strokes while removing the smooth glow, so plain and highlighted glyphs look the same.

    Args:
        image (np.array): The input BGR image from OpenCV.

    Returns:
        np.array: Single channel 8-bit stroke map.
    """
    gray = image.min(axis=2) if image.ndim == 3 else image
    ksize = max(3, int(round(9 * gray.shape[0] / 68)) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    return cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, kernel)


def binarize_for_matching(image, threshold=244):
    """
    Converts a colored image to a binary image based on a brightness threshold.

    The rule is: pixels with a value of 240-255 become pure white (255),
    and all other pixels become pure black (0).

    Args:
        image (np.array): The input BGR image from OpenCV.

    Returns:
        np.array: The resulting binary image (single channel, 8-bit).
    """
    # Convert the image to grayscale for a single brightness value per pixel.
    # This is more robust than checking individual R, G, B channels.

    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Apply the binary threshold.
    # Pixels > 239 will be set to 255 (white).
    # Pixels <= 239 will be set to 0 (black).
    # cv2.THRESH_BINARY is the type of thresholding we want.
    _, binary_image = cv2.threshold(gray_image, threshold, 255, cv2.THRESH_BINARY)
    return binary_image
