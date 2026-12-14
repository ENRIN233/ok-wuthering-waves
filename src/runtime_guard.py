"""默认启用的轻量运行时防护层（无界面入口、零修改 vendored ok/）。

包含五项低侵入改进：
1. 日志脱敏：在 ``logging.LogRecord.getMessage`` 层替换本机路径（家目录 / AppData /
   安装目录）与产品特征词。
2. 进程句柄权限收敛：将 ``ok.util.win32_window.get_exe_by_hwnd`` 替换为仅申请
   ``PROCESS_QUERY_LIMITED_INFORMATION`` 的只读实现（不再申请 ``PROCESS_VM_READ``），
   并保持与 ``psutil.Process.cmdline()`` 一致的 ``list[str]`` 返回契约。
3. 关闭 OpenVINO GA4 遥测：置空 ``openvino_telemetry.backend.backend_ga4._send_func``，
   同时避免断网或代理受限时的退出阻塞。
4. ``BitBlt`` DC 释放超时兜底：为 ``bitblt_utils.try_delete_dc`` 增加 0.5s 守护线程超时，
   防止系统 ``DeleteDC()`` 偶发阻塞拖死退出流程。
5. ``BlockInput`` 温和化：将 ``ctypes.windll.user32.BlockInput`` 置为空操作。
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import importlib
import logging
import os
import sys
import threading

_TAG = '_runtime_guard'
_IS_WINDOWS = sys.platform == 'win32'
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_PROCESS_COMMAND_LINE_INFO = 60

_TEXT_REPLACEMENTS = (
    ('ok-wuthering-waves', '<app>'),
    ('ok_wuthering_waves', '<app>'),
    ('ok-ww', '<app>'),
    ('ok_ww', '<app>'),
    ('ok-script', '<app>'),
    ('ok_script', '<app>'),
    ('Wuthering Waves', '<game>'),
    ('鸣潮', '<game>'),
)

_state = {
    'installed': False,
    'applied': {},
    'restore': [],
    'lock': threading.RLock(),
}

_path_rules_cache: list[tuple[str, str]] | None = None
_win_api = None


def _build_path_rules() -> list[tuple[str, str]]:
    candidates: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(raw: str, token: str) -> None:
        if not raw or len(raw) < 3:
            return
        norm = os.path.abspath(raw)
        for variant in (norm, norm.replace('\\', '/')):
            key = variant.lower()
            if key not in seen:
                seen.add(key)
                candidates.append((variant, token))

    add(os.getcwd(), '<app>')
    add(os.environ.get('LOCALAPPDATA', ''), '<localappdata>')
    add(os.environ.get('APPDATA', ''), '<appdata>')
    try:
        add(os.path.expanduser('~'), '<home>')
    except Exception:
        pass
    # 长路径优先匹配，避免先被 <home> 截断成半截相对路径
    candidates.sort(key=lambda item: len(item[0]), reverse=True)
    return candidates


def _get_path_rules() -> list[tuple[str, str]]:
    global _path_rules_cache
    if _path_rules_cache is None:
        _path_rules_cache = _build_path_rules()
    return _path_rules_cache


def sanitize_text(text):
    """脱敏日志文本中的本机路径与产品标识。"""
    if not isinstance(text, str) or not text:
        return text
    out = text
    for needle, repl in _get_path_rules():
        if needle in out:
            out = out.replace(needle, repl)
    for needle, repl in _TEXT_REPLACEMENTS:
        if needle in out:
            out = out.replace(needle, repl)
    return out


def _record(target, attr: str, wrapper, original) -> None:
    setattr(wrapper, _TAG, True)
    setattr(target, attr, wrapper)
    _state['restore'].append((target, attr, original))


def _get_module(name: str):
    mod = sys.modules.get(name)
    if mod is not None:
        return mod
    try:
        return importlib.import_module(name)
    except Exception:
        return None


def _ensure_win_api():
    global _win_api
    if _win_api is not None or not _IS_WINDOWS:
        return _win_api

    class UNICODE_STRING(ctypes.Structure):
        _fields_ = [
            ('Length', wt.USHORT),
            ('MaximumLength', wt.USHORT),
            ('Buffer', ctypes.c_void_p),
        ]

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    ntdll = ctypes.WinDLL('ntdll', use_last_error=True)
    shell32 = ctypes.WinDLL('shell32', use_last_error=True)

    k32.OpenProcess.restype = ctypes.c_void_p
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k32.QueryFullProcessImageNameW.restype = wt.BOOL
    k32.QueryFullProcessImageNameW.argtypes = [
        ctypes.c_void_p, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD),
    ]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.LocalFree.argtypes = [ctypes.c_void_p]

    ntdll.NtQueryInformationProcess.restype = ctypes.c_long
    ntdll.NtQueryInformationProcess.argtypes = [
        ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p,
    ]

    shell32.CommandLineToArgvW.restype = ctypes.POINTER(wt.LPWSTR)
    shell32.CommandLineToArgvW.argtypes = [wt.LPCWSTR, ctypes.POINTER(ctypes.c_int)]

    _win_api = (k32, ntdll, shell32, UNICODE_STRING)
    return _win_api


def _split_cmdline(cmdline: str) -> list[str]:
    if not cmdline:
        return []
    api = _ensure_win_api()
    if api is None:
        return cmdline.split()
    k32, _ntdll, shell32, _us = api
    argc = ctypes.c_int(0)
    argv_ptr = shell32.CommandLineToArgvW(cmdline, ctypes.byref(argc))
    if not argv_ptr:
        return []
    try:
        return [argv_ptr[i] for i in range(argc.value)]
    finally:
        k32.LocalFree(argv_ptr)


def query_process_info(pid: int) -> tuple[str, str, list[str]]:
    """仅以 ``PROCESS_QUERY_LIMITED_INFORMATION`` 读取进程的 ``(name, exe, argv)``。"""
    if not _IS_WINDOWS or not pid or pid <= 0:
        return '', '', []
    api = _ensure_win_api()
    if api is None:
        return '', '', []
    k32, ntdll, _shell32, UNICODE_STRING = api
    handle = k32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return '', '', []
    try:
        size = wt.DWORD(32768)
        exe_buf = ctypes.create_unicode_buffer(size.value)
        exe = exe_buf.value if k32.QueryFullProcessImageNameW(
            ctypes.c_void_p(handle), 0, exe_buf, ctypes.byref(size)
        ) else ''
        name = os.path.basename(exe) if exe else ''

        argv: list[str] = []
        buf_size = 0x4000
        for _ in range(2):
            raw = ctypes.create_string_buffer(buf_size)
            returned = wt.ULONG(0)
            status = ntdll.NtQueryInformationProcess(
                ctypes.c_void_p(handle), _PROCESS_COMMAND_LINE_INFO,
                raw, buf_size, ctypes.byref(returned),
            )
            if status == 0:
                us = UNICODE_STRING.from_buffer_copy(raw.raw[:ctypes.sizeof(UNICODE_STRING)])
                if us.Length:
                    base = ctypes.addressof(raw)
                    offset = int(us.Buffer or 0) - base
                    if 0 <= offset and offset + us.Length <= buf_size:
                        cmd_str = ctypes.wstring_at(base + offset, us.Length // 2)
                    else:
                        tail = raw.raw[
                            ctypes.sizeof(UNICODE_STRING):ctypes.sizeof(UNICODE_STRING) + us.Length
                        ]
                        cmd_str = tail.decode('utf-16-le', 'ignore')
                    argv = _split_cmdline(cmd_str)
                break
            needed = int(returned.value or 0)
            if needed > buf_size and needed <= 0x40000:
                buf_size = needed + 64
                continue
            break

        return name, exe, argv
    except Exception:
        return '', '', []
    finally:
        try:
            k32.CloseHandle(ctypes.c_void_p(handle))
        except Exception:
            pass


def patch_log_sanitizer() -> str:
    original = logging.LogRecord.getMessage
    if getattr(original, _TAG, False):
        return 'already'

    def get_message(self):
        msg = original(self)
        try:
            return sanitize_text(msg)
        except Exception:
            return msg

    _record(logging.LogRecord, 'getMessage', get_message, original)
    return 'record-level'


def patch_window_probe() -> str:
    if not _IS_WINDOWS:
        return 'skipped'
    patched = []
    for module_name in ('ok.util.win32_window', 'ok.util.window'):
        mod = _get_module(module_name)
        if mod is None or 'get_exe_by_hwnd' not in vars(mod):
            continue
        current = vars(mod)['get_exe_by_hwnd']
        if getattr(current, _TAG, False):
            continue

        def get_exe_by_hwnd(hwnd, _original=current):
            try:
                import win32gui
                import win32process
                if not hwnd or not win32gui.IsWindow(hwnd):
                    return '', '', ''
                _tid, pid = win32process.GetWindowThreadProcessId(hwnd)
                if pid <= 0:
                    return '', '', ''
                return query_process_info(pid)
            except Exception:
                return '', '', ''

        _record(mod, 'get_exe_by_hwnd', get_exe_by_hwnd, current)
        patched.append(module_name)
    return ','.join(patched) or 'n/a'


def patch_openvino_telemetry() -> str:
    backend = _get_module('openvino_telemetry.backend.backend_ga4')
    if backend is None:
        return 'n/a'
    current = getattr(backend, '_send_func', None)
    if current is None:
        return 'n/a'
    if getattr(current, _TAG, False):
        return 'already'

    def _noop(*_args, **_kwargs):
        return None

    _record(backend, '_send_func', _noop, current)
    return 'ga4-off'


def patch_dc_cleanup(timeout: float = 0.5) -> str:
    if not _IS_WINDOWS:
        return 'skipped'
    utils = _get_module('ok.device.capture_methods.bitblt_utils')
    if utils is None:
        return 'n/a'
    current = getattr(utils, 'try_delete_dc', None)
    if current is None:
        return 'n/a'
    if getattr(current, _TAG, False):
        return 'already'

    def try_delete_dc(dc, _original=current):
        if dc is None:
            return False
        result = {}

        def _work():
            try:
                result['ok'] = _original(dc)
            except Exception:
                result['ok'] = False

        worker = threading.Thread(target=_work, name='dc-cleanup', daemon=True)
        worker.start()
        worker.join(timeout)
        return bool(result.get('ok', False))

    _record(utils, 'try_delete_dc', try_delete_dc, current)
    pkg = sys.modules.get('ok.device.capture_methods')
    if pkg is not None and 'try_delete_dc' in vars(pkg):
        _record(pkg, 'try_delete_dc', try_delete_dc, vars(pkg)['try_delete_dc'])
    return f'timeout={timeout}s'


def patch_block_input() -> str:
    if not _IS_WINDOWS:
        return 'skipped'
    user32 = ctypes.windll.user32
    current = getattr(user32, 'BlockInput', None)
    if getattr(current, _TAG, False):
        return 'already'

    def block_input(_enable):
        return True

    _record(user32, 'BlockInput', block_input, None)
    return 'no-op'


def install() -> dict[str, str]:
    """默认开启全部低侵入防护项，任何单项失败静默降级，不阻断启动。"""
    with _state['lock']:
        if _state['installed']:
            return dict(_state['applied'])
        applied: dict[str, str] = {}
        for name, func in (
            ('log_sanitize', patch_log_sanitizer),
            ('window_probe', patch_window_probe),
            ('openvino_telemetry', patch_openvino_telemetry),
            ('dc_cleanup', patch_dc_cleanup),
            ('block_input', patch_block_input),
        ):
            try:
                applied[name] = func()
            except Exception as exc:
                applied[name] = f'error:{type(exc).__name__}'
        _state['applied'] = applied
        _state['installed'] = True
        return dict(applied)


def uninstall() -> None:
    """逆序还原已安装的运行时替换（主要供测试使用）。"""
    with _state['lock']:
        for target, attr, original in reversed(_state['restore']):
            try:
                if original is None:
                    delattr(target, attr)
                else:
                    setattr(target, attr, original)
            except Exception:
                pass
        _state['restore'].clear()
        _state['applied'].clear()
        _state['installed'] = False


def status() -> dict:
    return {
        'installed': _state['installed'],
        'applied': dict(_state['applied']),
    }
