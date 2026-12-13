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
        self.description = ('Redeem your own codes (type them below, separated by spaces) in Terminal > '
                            'Settings > Other Settings > Account, then claim the mail rewards. '
                            'The Daily Task also runs this once per account (by UID).')
        self.default_config.update({
            CODES_CONFIG_KEY: '',
            CLAIM_MAIL_KEY: True,
        })
        self.config_description = {
            CODES_CONFIG_KEY: '输入兑换码，多个用空格隔开；留空则不兑换。例：CODE1 CODE2 CODE3',
            CLAIM_MAIL_KEY: '兑换完成后自动领取邮件里的奖励',
        }
        self.config_type = {
            CODES_CONFIG_KEY: {'type': 'line_edit', 'minimum_width': 480, 'maximum_width': 640},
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
            self.log_info(f'redeem codes already run for UID {uid}')
            return False
        try:
            self.redeem_all(codes=codes, claim_mail=claim_mail)
        except TaskDisabledException:
            raise
        except Exception as e:
            self.log_error(self.tr('Code redemption failed'), e)
            self.screenshot('redeem_code_failed')
            self.ensure_main(time_out=60)
            return False
        if uid:
            save_record(uid, codes)
        else:
            self.log_info('UID not readable, redemption not recorded')
        return True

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
            self.log_info(self.tr('No codes entered'))
            return {}
        self.info_set('current task', 'redeem codes')
        self.open_redeem_row()
        results = {}
        from src.task.redeem_codes import REDEEM_COOLDOWN_SECONDS, wait_before_code
        for index, code in enumerate(codes):
            # Server rate-limits back-to-back redemption: only the first code is
            # accepted without a pause. Cool down before every code after the first.
            if wait_before_code(index):
                self.log_info(f'waiting {REDEEM_COOLDOWN_SECONDS:g}s before redeeming {code}')
                self.sleep(REDEEM_COOLDOWN_SECONDS)
            results[code] = self.redeem(code)
        self.log_info(self.tr('Redeem codes: {results}').format(
            results=', '.join(f'{code} {result}' for code, result in results.items())), notify=True)
        self.ensure_main(time_out=30)
        if claim_mail:
            self.claim_mail()
        return results

    def claim_mail(self):
        self.info_set('current task', 'claim mail')
        self.back(after_sleep=1.5)
        self.click(0.64, 0.95, after_sleep=1)
        self.click(0.14, 0.9, after_sleep=1)
        self.ensure_main(time_out=10)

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
        self.log_info('Redemption Code row not found by text, using its position')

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
        self.send_key('ctrl+a', after_sleep=0.1)
        self.type_message(code)
        self.sleep(0.3)
        self.click(0.6375, 0.6046, after_sleep=1)                      # submit
        cancel, confirm = self.dialog_buttons()
        result = 'unknown'
        for _ in range(10):
            errors = self.ocr(0.28, 0.42, 0.72, 0.72)
            if errors:
                result = errors[0].name
                break
            cancel, confirm = self.dialog_buttons()
            if confirm and not cancel:
                result = 'success'
                break
            self.sleep(0.5)
        self.log_info(f'redeem {code}: {result}')
        if result == 'success':
            self.click(0.6375, 0.6046, after_sleep=1)  # Confirm on the result popup
        else:
            self.click(0.3167, 0.6046, after_sleep=1)  # Cancel the input dialog
        return result
