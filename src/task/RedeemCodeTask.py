import re

from ok import Logger, TaskDisabledException
from src.Labels import Labels
from src.task.BaseWWTask import BaseWWTask
from src.task.WWOneTimeTask import WWOneTimeTask
from src.task.redeem_codes import is_recorded, parse_codes, save_record
from src.task.task_icons import task_icon

logger = Logger.get_logger(__name__)

UID_PATTERN = re.compile(r'(\d{6,})')
CODE_ROW = re.compile(r'^(兑换码|兌換碼|Redemption Code|Redeem Code)$', re.IGNORECASE)

CODES_CONFIG_KEY = '兑换码'
CLAIM_MAIL_KEY = '兑换后领取邮件奖励'


class RedeemCodeTask(WWOneTimeTask, BaseWWTask):
    """Redeem player-entered codes in Terminal > Settings > Other Settings > Account."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "🎁 兑换码"
        self.icon = task_icon('settings')
        self.group_name = 'Daily Activities'
        self.group_icon = task_icon('category-daily')
        self.description = ('在「终端 > 设置 > 其他设置 > 账号」中兑换上方填写的兑换码（多个用空格分隔），'
                            '完成后可自动领取邮件奖励。日常任务也会按 UID 为每个账号自动执行一次。')
        self.default_config.update({
            CODES_CONFIG_KEY: '',
            CLAIM_MAIL_KEY: True,
        })
        self.config_description = {
            CODES_CONFIG_KEY: '输入兑换码，多个用空格隔开；留空则不兑换。例：CODE1 CODE2 CODE3',
            CLAIM_MAIL_KEY: '兑换完成后自动领取邮件里的奖励',
        }
        self.config_type = {
            CODES_CONFIG_KEY: {'type': 'line_edit'},
        }

    def player_codes(self):
        return parse_codes(self.config.get(CODES_CONFIG_KEY, ''))

    def run(self):
        WWOneTimeTask.run(self)
        self.ensure_main(time_out=180)
        self.redeem_all(claim_mail=bool(self.config.get(CLAIM_MAIL_KEY, True)))

    def redeem_if_needed(self, claim_mail=False):
        """Daily and per-account runs: redeem once per account (UID), then record it."""
        codes = self.player_codes()
        if not codes:
            return False
        uid = self.read_uid()
        if uid and is_recorded(uid, codes):
            self.log_info(f'UID {uid} 已兑换过当前兑换码，跳过')
            return False
        try:
            results = self.redeem_all(codes=codes, claim_mail=claim_mail) or {}
        except TaskDisabledException:
            raise
        except Exception as e:
            self.log_error('兑换码兑换失败', e)
            self.screenshot('redeem_code_failed')
            self.ensure_main(time_out=60)
            return False
        succeeded = [code for code, result in results.items() if result == 'success']
        if uid and succeeded:
            save_record(uid, succeeded)
        elif not uid:
            self.log_info('未识别到 UID，本次不记录已兑换状态')
        return bool(succeeded)

    def read_uid(self):
        self.ensure_main(time_out=60)
        boxes = self.ocr(0.82, 0.95, 1, 1, match=UID_PATTERN)
        for box in boxes:
            if match := UID_PATTERN.search(box.name):
                self.info_set('UID', match.group(1))
                return match.group(1)
        return None

    def redeem_all(self, codes=None, claim_mail=True):
        codes = codes if codes is not None else self.player_codes()
        if not codes:
            self.log_info('未填写兑换码')
            return {}
        self.info_set('当前任务', '兑换礼包码')
        self.open_redeem_row()
        results = {}
        from src.task.redeem_codes import REDEEM_COOLDOWN_SECONDS, wait_before_code
        for index, code in enumerate(codes):
            # Server rate-limits back-to-back redemption: only the first code is
            # accepted without a pause. Cool down before every code after the first.
            if wait_before_code(index):
                self.log_info(f'等待 {REDEEM_COOLDOWN_SECONDS:g} 秒后兑换 {code}')
                self.sleep(REDEEM_COOLDOWN_SECONDS)
            results[code] = self.redeem(code)
        summary = '，'.join(f'{code}: {"成功" if result == "success" else result}' for code, result in results.items())
        self.log_info(f'兑换码结果：{summary}', notify=True)
        self.ensure_main(time_out=30)
        if claim_mail:
            self.claim_mail()
        return results

    def claim_mail(self):
        from src.task.DailyTask import DailyTask
        daily_task = self.get_task_by_class(DailyTask)
        if daily_task is not None:
            daily_task.claim_mail()
            return
        self.log_warning('DailyTask 未注册，跳过自动领取邮件以免误点')

    def open_redeem_row(self):
        self.ensure_main()
        self.send_key('esc', after_sleep=1)
        # Settings gear in the Terminal bottom bar.
        self.wait_click_feature(Labels.esc_setting, time_out=10, raise_if_not_found=True,
                                settle_time=0.5, after_sleep=2)
        # The Other Settings tab (wrench) moves with the tab list scroll: try its top and bottom positions.
        for tab_y in (0.8019, 0.7000):
            self.click(0.0396, tab_y, after_sleep=1.5)
            # The game scrolls the panel under its last mouse position, which is still the tab list.
            self.move(int(self.width * 0.5), int(self.height * 0.6))
            self.sleep(0.2)
            for _ in range(3):  # Account > Redemption Code is the second last row
                self.scroll_relative(0.5, 0.6, -10)
                self.sleep(0.8)
            if self.find_redeem_row():
                return
        self.log_info('未通过文字定位到「兑换码」行，改用预设坐标位置')

    def find_redeem_row(self):
        rows = self.ocr(0.08, 0.1, 0.5, 1, match=CODE_ROW)
        return rows[0] if rows else None

    def find_redeem_button_y(self):
        row = self.find_redeem_row()
        return row.center()[1] / self.height if row else 0.7407

    def dialog_buttons(self):
        """Return (cancel, confirm) presence for the centered dialog, by button text position."""
        texts = self.ocr(0.25, 0.57, 0.75, 0.67)
        return bool(re.search(r'取消|Cancel', ' '.join(t.name for t in texts))), bool(
            re.search(r'确定|确认|Confirm', ' '.join(t.name for t in texts)))

    def redeem(self, code):
        """Type one code into the redemption dialog and read back the result."""
        self.click(0.641, self.find_redeem_button_y(), after_sleep=1)  # open code dialog
        self.click(0.5, 0.48, after_sleep=0.5)                          # focus input
        self.send_key_down('ctrl')
        try:
            self.send_key('a', after_sleep=0.1)
        finally:
            self.send_key_up('ctrl')
        self.input_text(code)
        self.sleep(0.3)
        self.click(0.6375, 0.6046, after_sleep=1)                      # submit
        cancel, confirm = self.dialog_buttons()
        result = 'unknown'
        for _ in range(10):
            cancel, confirm = self.dialog_buttons()
            if confirm and not cancel:
                result = 'success'
                break
            # Only read the body region above the button row (0.57-0.67).
            errors = self.ocr(0.28, 0.36, 0.72, 0.56)
            if errors:
                result = errors[0].name
                break
            self.sleep(0.5)
        self.log_info(f'兑换 {code} 结果：{"成功" if result == "success" else result}')
        if result == 'success':
            self.click(0.6375, 0.6046, after_sleep=1)  # Confirm on the result popup
        else:
            self.click(0.3167, 0.6046, after_sleep=1)  # Cancel the input dialog
        return result
