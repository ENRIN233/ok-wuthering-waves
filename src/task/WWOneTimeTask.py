import time

from ok import BrowserInteraction, Logger, PostMessageInteraction
from src.task.MouseResetTask import MouseResetTask

logger = Logger.get_logger(__name__)
FRONT_WAIT = 2.0  # 切前台以后最多等几秒看切过去没有


class WWOneTimeTask:
    # 开跑时把鸣潮切到前台: 深塔、矩阵、海墟切; 刷4C 不切(后台输入, 很多人挂在后面刷)
    game_to_front = False

    def run(self):
        # Reset interrupted rotations on the executor before startup can sleep.
        if hasattr(self, 'reset_combat_state'):
            self.reset_combat_state('onetime task start')
        mouse_reset_task = self.executor.get_task_by_class(MouseResetTask)
        mouse_reset_task.run()
        if isinstance(self.executor.interaction, PostMessageInteraction):
            self.executor.interaction.activate()
        if self.game_to_front:
            self.bring_game_to_front()
        self.sleep(0.5)

    def bring_game_to_front(self):
        """从程序点开始时在最前面的是程序窗口: 后台输入照样能编队、点按钮, 但是按住左键跨切人的队(绯洛穗)在后台会断轴
        (12-30 矩阵实机: 估 17240 的队只打了 3645)。已经在前台就不动。点完开始又点了别的窗口时 Windows 不让程序抢前台,
        切不过去就写进日志让人自己点一下, 任务照跑。返回鸣潮在不在前台。"""
        window = self.hwnd
        if window is None or window.is_foreground():
            return True
        window.bring_to_front()
        deadline = time.time() + FRONT_WAIT
        while not window.is_foreground():
            if time.time() >= deadline:
                self.log_info('鸣潮没切到前台(Windows 没让切), 请点一下游戏窗口: 在后台打, 按住左键切人的队会断轴')
                return False
            self.sleep(0.1)
        logger.info('game window brought to front')
        return True
