import os.path

import cv2

from ok import Config, Logger, get_path_relative_to_exe, og

logger = Logger.get_logger(__name__)


class Globals:

    def __init__(self, exit_event):
        self._yolo_model = None
        self.mini_map_arrow = None
        self.logged_in = False
        self.key_bar = None
        self.map_overlay = None
        # DeviceManager shares this browser config and reads it when creating capture.
        if og.config.get('browser'):
            from src.cloud_compat import apply_browser_settings
            apply_browser_settings(og.config['browser'])
            if og.config['browser']:
                from src.cloud_window import monitor_cloud_window
                monitor_cloud_window(exit_event)
                from src.cloud_input import monitor_cloud_cursor
                monitor_cloud_cursor(exit_event)
        try:
            from src import runtime_guard
            runtime_guard.install()
        except Exception as e:
            logger.warning(f'runtime_guard init failed: {e}')
        from src.task.TrayNotifier import TrayNotifier
        self.tray_notifier = TrayNotifier()

    @property
    def yolo_model(self):
        if self._yolo_model is None:
            weights = get_path_relative_to_exe(os.path.join("assets", "echo_model", "echo.onnx"))
            if not og.config.get("ocr").get("params").get("use_openvino"):
                try:
                    from src.OnnxYolo8Detect import OnnxYolo8Detect
                except ImportError as e:
                    # onnxruntime is not in requirements.txt; fall back to OpenVINO.
                    logger.warning(f"yolo_model onnxruntime unavailable ({e}), using OpenVINO")
                else:
                    logger.info("yolo_model Using OnnxYolo8Detect")
                    self._yolo_model = OnnxYolo8Detect(weights=weights)
            if self._yolo_model is None:
                logger.info("yolo_model Using OpenVinoYolo8Detect")
                from src.OpenVinoYolo8Detect import OpenVinoYolo8Detect
                self._yolo_model = OpenVinoYolo8Detect(weights=weights)
        return self._yolo_model

    def yolo_detect(self, image, threshold=0.6, label=-1):
        return self.yolo_model.detect(image, threshold=threshold, label=label)

    def create_key_bar(self):
        # 换语言会重建主窗口, 悬浮按键框是另一个窗口, 只建一次
        if self.key_bar is not None:
            return
        try:
            from PySide6.QtWidgets import QApplication
            from src.keybar.bar import KeyBar
            self.key_bar = KeyBar(og.executor.global_config.get_config('Basic Options'))
            QApplication.instance().aboutToQuit.connect(self.key_bar.dispose)
        except Exception as e:
            logger.error(f'悬浮按键框没建起来: {e}')

    def create_map_overlay(self):
        # 同上只建一次; 开关开着才会起悬浮大地图的进程
        if self.map_overlay is not None:
            return
        try:
            from PySide6.QtWidgets import QApplication
            from src.mapoverlay.host import MapOverlay
            self.map_overlay = MapOverlay()
            QApplication.instance().aboutToQuit.connect(self.map_overlay.dispose)
        except Exception as e:
            logger.error(f'悬浮大地图没建起来: {e}')

    def on_show_main_window(self, window):
        """把「自动打本」从游戏板块移到运行板块（不改 vendored ok/）。"""
        self.create_key_bar()
        self.create_map_overlay()
        try:
            from ok.ui.qt.MainWindow import SECTION_RUN
            endgame = getattr(window, '_endgame_tab', None)
            if endgame is None:
                # custom_tabs 里注册的 EndgameTab 实例
                for key, widget in list(getattr(window, '_pages', {}).items()):
                    if widget.__class__.__name__ == 'EndgameTab':
                        endgame = widget
                        break
            if endgame is not None:
                window.remove_page(endgame)
                window.add_page(endgame, endgame.icon, window.app.tr(endgame.name), SECTION_RUN)
                window._endgame_tab = endgame
        except Exception as e:
            logger.warning(f'move EndgameTab to Run section failed: {e}')


if __name__ == "__main__":
    glbs = Globals(exit_event=None)
