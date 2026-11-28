"""目录权限探测与修复（Windows）。

背景：宿主以管理员身份运行，它创建的目录在部分机器上会留下只允许提权进程
访问的 ACL，普通权限读取会报 `WinError 5`。上游遇到这种目录只打一条 warning
然后跳过，用户看不到。

这里只做两件事：扫出读不了的目录、用 `takeown` + `icacls` 把继承权限还原。
作用范围由调用方限定在 configs/ 与 ok_import/ 下，不会碰系统路径。
"""

import os
import subprocess
import sys
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def is_elevated() -> bool:
    """当前进程是否具备管理员权限 —— 改 ACL 的前提。"""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def can_list(path: Path) -> bool:
    """能否枚举目录内容 —— 比 os.access 更接近实际使用场景。"""
    try:
        next(path.iterdir(), None)
        return True
    except OSError:
        return False


def scan_roots(roots) -> list:
    """roots: [(label, Path)]，返回读不了的目录列表。"""
    denied = []
    for label, root in roots:
        if root is None or not Path(root).is_dir():
            continue
        root = Path(root)
        try:
            children = [p for p in root.iterdir() if p.is_dir()]
        except OSError:
            denied.append({"path": root, "root": label, "reason": "根目录本身不可读"})
            continue
        for child in children:
            if not can_list(child):
                denied.append({"path": child, "root": label, "reason": "目录不可枚举（ACL 拒绝）"})
    return denied


def _run(args, timeout: int = 60):
    # Windows 自带工具输出的是本地代码页（中文系统为 GBK），
    # 用 UTF-8 解码会在 reader 线程里抛 UnicodeDecodeError。
    encoding = "mbcs" if sys.platform == "win32" else "utf-8"
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        timeout=timeout,
        creationflags=CREATE_NO_WINDOW,
    )


def repair(path: Path) -> tuple:
    """把目录的所有权收回并把权限重置为继承。返回 (是否成功, 摘要)。"""
    if sys.platform != "win32":
        return False, "only windows"
    path = Path(path)
    if not path.exists():
        return False, "folder not found"
    if not is_elevated():
        return False, "not elevated: restart ok-ww as administrator"

    notes = []
    outputs = []
    try:
        taken = _run(["takeown", "/f", str(path), "/r", "/d", "y"])
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"takeown failed to start: {error}"
    outputs.append((taken.stdout or "") + (taken.stderr or ""))
    if taken.returncode != 0:
        notes.append("takeown rc=%d" % taken.returncode)

    # /reset 会删除显式 ACE，恢复从父目录继承 —— 比 /grant 更干净。
    try:
        reset = _run(["icacls", str(path), "/reset", "/t", "/c", "/q"])
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"icacls failed to start: {error}"
    outputs.append((reset.stdout or "") + (reset.stderr or ""))

    if reset.returncode != 0:
        user = os.environ.get("USERNAME", "")
        try:
            granted = _run(["icacls", str(path), "/grant", f"{user}:(OI)(CI)F", "/t", "/c", "/q"])
        except (OSError, subprocess.SubprocessError) as error:
            return False, f"icacls grant failed: {error}"
        outputs.append((granted.stdout or "") + (granted.stderr or ""))
        if granted.returncode != 0:
            return False, _tail(outputs) or f"icacls rc={granted.returncode}"
        notes.append("granted instead of reset")

    if can_list(path):
        return True, ", ".join(notes) or "ok"
    return False, _tail(outputs) or "still unreadable after repair"


def _tail(outputs, limit: int = 240) -> str:
    text = " ".join(part.strip() for part in outputs if part and part.strip())
    text = " ".join(text.split())
    return text[-limit:]
