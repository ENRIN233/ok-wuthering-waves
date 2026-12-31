"""工具箱的公共工具：路径、缓存、哈希、体积格式化。

不依赖任何上游文件，只用到 `ok.util.config.Config` 来定位 configs 目录。
"""

import base64
import hashlib
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote

from ok import og
from ok.util.config import Config

# 界面文案的中文映射。插件自带的词条不会进主程序的 ok.mo，
# 所以这里自带一份；`ChineseText.t()` 会先试官方翻译，未命中再查这张表。
ZH_CN = {
    # 页面标题
    "Team Backup": "队伍备份",
    "Workshop offline mirror": "工坊离线缓存",
    "Toolbox": "工具箱",
    # 备份页
    "Backup settings": "备份设置",
    "Backup folder": "备份目录",
    "Browse": "选择",
    "Open": "打开",
    "Refresh": "刷新",
    "Backup now": "立即备份",
    "Backup": "备份",
    "Backup done": "备份完成",
    "Backup folder is empty.": "备份目录为空。",
    "Select backup folder": "选择备份目录",
    "No custom team found.": "未发现自定义队伍。",
    "Backed up {teams} teams, {files} files verified.": "已备份 {teams} 支队伍，校验 {files} 个文件。",
    "Identical to {stamp}, skipped.": "与 {stamp} 完全一致，已跳过。",
    "{total} teams, {denied} unreadable": "共 {total} 支队伍，{denied} 支不可读",
    "Team folder: {total} teams, {denied} unreadable": "队伍目录：共 {total} 支，{denied} 支不可读",
    "{count} folder(s) unreadable": "队伍/插件目录：{count} 个不可读",
    "Teams: {teams}, Plugins: {plugins} unreadable.": "队伍目录 {teams} 个、插件目录 {plugins} 个不可读。",
    "{count} teams": "{count} 支队伍",
    "{count} files verified": "校验 {count} 个文件",
    "{count} unreadable": "{count} 支不可读",
    "{count} mismatched": "{count} 处不一致",
    # 队伍表
    "Teams": "队伍",
    "Team": "队伍",
    "Author": "作者",
    "Version": "版本",
    "Code mode": "代码模式",
    "Imported code": "导入代码",
    "Built-in code": "内置代码",
    "Not imported": "未导入",
    "Files": "文件数",
    "Size": "大小",
    "Readable": "状态",
    "OK": "可读",
    "Permission denied": "权限不足",
    # 权限卡片
    "Unreadable folders": "不可读目录",
    "Folder": "目录",
    "Location": "位置",
    "Reason": "原因",
    "Permissions": "权限",
    "Repair permissions": "修复权限",
    "Repair": "修复",
    "All folders are readable.": "所有目录均可读。",
    "{count} folder(s) cannot be read by normal tools. Repair restores inherited permissions (takeown + icacls /reset).":
        "{count} 个目录普通权限无法读取。修复会还原继承权限（takeown + icacls /reset）。",
    "Restore inherited permissions for these {count} folder(s)?\n\n{list}":
        "要为这 {count} 个目录还原继承权限吗？\n\n{list}",
    "Repairing {name} ...": "正在修复 {name} ...",
    "Repaired {done}, failed {failed}.": "已修复 {done} 个，失败 {failed} 个。",
    "Repaired {count} folder(s).": "已修复 {count} 个目录。",
    "Repair needs administrator rights.": "需要管理员权限才能修复。",
    "Repair needs administrator rights. Restart ok-ww as administrator.":
        "需要管理员权限，请以管理员身份重启 ok-ww。",
    "custom_teams": "队伍目录",
    "ok_import": "插件目录",
    # 镜像页
    "Workshop cache": "工坊缓存",
    "Cached codes": "已缓存配置",
    "Covered teams": "覆盖队伍",
    "Cache size": "缓存大小",
    "Last update": "最近更新",
    "Data source": "数据源",
    "Index source": "索引来源",
    "{repo} (direct link, GitHub API fallback)": "{repo}（直链优先，GitHub API 兜底）",
    "Cache folder": "缓存目录",
    "Update cache": "更新缓存",
    "Open folder": "打开目录",
    "Prefer offline cache": "优先使用离线缓存",
    "Prefer offline": "优先离线",
    "Prefer online": "在线优先",
    "Verifying and backing up...": "正在校验与备份…",
    "Offline cache preferred.": "已切换为优先离线。",
    "Online first.": "已切换为在线优先。",
    "Fetching workshop index ...": "正在获取工坊索引 ...",
    "Caching {done}/{total} ...": "正在缓存 {done}/{total} ...",
    "Done: {new} new, {kept} kept, {failed} failed.": "完成：新增 {new}，跳过 {kept}，失败 {failed}。",
    "Channel: {channel}": "通道：{channel}",
    "Cache updated.": "缓存已更新。",
    "Ready": "就绪",
    "Workshop": "工坊",
    "How it works": "使用说明",
    "The workshop page reads the local index when the network fails, and imports cached archives instead of downloading.":
        "网络不可用时，工坊页会读取本地索引，并直接用缓存中的压缩包导入，不再联网下载。",
    "Manage workshop offline cache and custom team backups": "管理工坊离线缓存与自定义队伍整包备份",
    "Local index and cached ZIPs are used first without network requests.": "开启后优先读取本地索引与已缓存压缩包，无需联网等待。",
    "Choose a backup destination and verify every file with SHA256.": "将自定义队伍整包备份到指定目录，并对每个文件做 SHA256 校验。",
    "Permissions healthy": "目录权限正常",
    "All custom team and plugin folders are readable.": "全部队伍目录与插件目录均可正常读取，无需修复权限。",
    "never": "从未",
}


def locale_name() -> str:
    """沿用页面里的判定顺序：og.app.locale -> 配置项 -> 空。"""
    app = getattr(og, "app", None)
    if app is None:
        return ""
    locale = getattr(app, "locale", None)
    if locale:
        return locale.name() if hasattr(locale, "name") else str(locale)
    config = getattr(app, "config", None)
    if config:
        return str(config.get("locale", "") or config.get("language", "") or "")
    return ""


class ChineseText:
    """界面文案走中文：官方翻译优先，其次内置表，最后原样返回。"""

    def t(self, message: str) -> str:
        try:
            translated = self.tr(message)
        except Exception:
            translated = message
        if translated and translated != message:
            return translated
        name = locale_name().lower()
        if not name or name.startswith("zh"):
            return ZH_CN.get(message, message)
        return message

CACHE_FOLDER = "workshop_cache"
INDEX_FILE = "teams.json"
META_FILE = "meta.json"
CODES_FOLDER = "codes"

WORKSHOP_USER_AGENT = "ok-wuthering-waves"

# 原工坊数据仓库 ok-oldking/ok-ww-char-code 与 Pages 站点均已下线（2026-11）。
# 社区在 2026-11-08 建立了完整快照 yamadafz/ok-ww-char-code（50 队 / 72 配置），
# 其 README 说明：原 GitHub Actions 会用已失效域名覆盖 JSON 里的下载链接，故已移除，
# 改为手动构建；因此所有 downloadUrl 都指向 raw.githubusercontent.com。
WORKSHOP_REPO = "yamadafz/ok-ww-char-code"
WORKSHOP_BRANCH = "main"
WORKSHOP_RAW_ROOT = f"https://raw.githubusercontent.com/{WORKSHOP_REPO}/{WORKSHOP_BRANCH}"
WORKSHOP_API_ROOT = f"https://api.github.com/repos/{WORKSHOP_REPO}/contents"

# 候选索引：直链优先；本机若连不上 raw 域名，第二个候选走 GitHub API（base64）。
WORKSHOP_INDEX_CANDIDATES = (
    f"{WORKSHOP_RAW_ROOT}/teams.json",
    f"{WORKSHOP_API_ROOT}/teams.json?ref={WORKSHOP_BRANCH}",
)

# 允许通过工具箱下载的主机（导入时校验，避免任意 URL 被当作配置包）。
ALLOWED_ARCHIVE_HOSTS = {
    "raw.githubusercontent.com",
    "api.github.com",
    "github.com",
    "okwwcharcode.ok-script.com",
}

_RAW_URL_RE = re.compile(
    r"^https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([^/]+)/(.+)$")
# 某些网络环境会屏蔽 raw.githubusercontent.com。一旦确认失败，
# 本次进程内后续请求直接先走 API，避免每次都白等一次超时。
_raw_failed = False
_last_channel = ""


def last_channel() -> str:
    """最近一次成功下载使用的通道：direct / github-api / local-cache。"""
    return _last_channel


def raw_to_api(url: str):
    """把 raw.githubusercontent.com 直链转换成 GitHub contents API 端点。"""
    match = _RAW_URL_RE.match(str(url or ""))
    if not match:
        return None
    owner, repo, branch, path = match.groups()
    # 索引里的 downloadUrl 通常已 percent-encoded；先解码再统一编码，
    # 否则 '%' 会变成 '%25'，GitHub contents API 会返回 404。
    path = unquote(path)
    return (f"https://api.github.com/repos/{owner}/{repo}/contents/"
            f"{quote(path, safe='/')}?ref={quote(branch)}")


def fetch_bytes(url: str, limit: int = 20_000_000, timeout: int = 15) -> bytes:
    """下载字节；contents API 的 base64 包装会自动解开。

    直链失败且该 URL 可转换成 GitHub API 时，自动改走 API 通道重试。
    这样在 raw.githubusercontent.com 被网络环境屏蔽的机器上仍能更新缓存。
    """
    global _raw_failed, _last_channel
    attempts = [url]
    api_url = raw_to_api(url)
    if api_url and api_url not in attempts:
        if _raw_failed:
            attempts.insert(0, api_url)   # 已知 raw 不通，API 优先
        else:
            attempts.append(api_url)
    last_error = None
    errors = []
    for candidate in attempts:
        is_raw = candidate.startswith("https://raw.githubusercontent.com/")
        try:
            request = urllib.request.Request(
                candidate, headers={"User-Agent": WORKSHOP_USER_AGENT,
                                    "Accept": "application/vnd.github+json"})
            # base64 会让响应体膨胀约 4/3，先放宽读取上限，解码后再校验真实大小。
            read_limit = int(limit * 1.5) + 4096
            with urllib.request.urlopen(request, timeout=5 if is_raw else timeout) as response:
                data = response.read(read_limit + 1)
            if "/repos/" in candidate and "/contents/" in candidate and "api.github.com" in candidate:
                payload = json.loads(data.decode("utf-8"))
                if payload.get("encoding") != "base64" or not payload.get("content"):
                    raise ValueError("GitHub API did not return base64 content")
                data = base64.b64decode(payload["content"])
            if len(data) > limit:
                raise ValueError("response too large")
            _last_channel = "direct" if is_raw else ("github-api" if "api.github.com" in candidate else "direct")
            return data
        except Exception as error:  # noqa: BLE001 - 逐个候选降级
            last_error = error
            errors.append(f"{candidate.split('/')[2]}: {type(error).__name__}")
            if is_raw:
                _raw_failed = True
    raise RuntimeError("; ".join(errors)) from last_error


def flatten_index(payload: dict) -> list:
    """把 teams.json 摊平成上游 fetch_all_workshop_teams() 返回的那种列表。"""
    codes = []
    for team in (payload or {}).get("teams") or []:
        if not isinstance(team, dict):
            continue
        team_text = team.get("team", "")
        members = team.get("members", [])
        for code in team.get("codes") or []:
            if not isinstance(code, dict):
                continue
            item = dict(code)
            item.setdefault("team", team_text)
            item.setdefault("members", members)
            codes.append(item)
    codes.sort(key=lambda item: int(item.get("timestamp") or 0), reverse=True)
    return codes


def fetch_index():
    """按候选地址依次尝试，返回 (url, payload)。"""
    errors = []
    for url in WORKSHOP_INDEX_CANDIDATES:
        try:
            payload = json.loads(fetch_bytes(url).decode("utf-8"))
        except Exception as error:  # noqa: BLE001 - 逐个候选降级
            errors.append(f"{url.split('/')[2]}: {type(error).__name__}")
            continue
        if isinstance(payload, dict) and isinstance(payload.get("teams"), list):
            return url, payload
        errors.append(f"{url.split('/')[2]}: invalid structure")
    raise RuntimeError("; ".join(errors) or "no candidate")


def fetch_archive(code: dict, limit: int = 20_000_000) -> bytes:
    """下载一条配置的 zip：优先缓存里的本地文件，否则走带 API 兜底的网络通道。"""
    global _last_channel
    local = cached_archive(code)
    if local is not None:
        _last_channel = "local-cache"
        return local.read_bytes()
    from urllib.parse import urlparse

    url = str(code.get("downloadUrl") or code.get("rawUrl") or "")
    parsed = urlparse(url)
    host = parsed.hostname
    if not host or host not in ALLOWED_ARCHIVE_HOSTS:
        raise ValueError(f"不允许的下载地址: {host or '(空)'}")
    # 历史索引里的旧 Pages 链接：把路径映射到新快照仓库。
    if host == "okwwcharcode.ok-script.com":
        tail = parsed.path.lstrip("/")
        if tail.startswith("teams/"):
            tail = tail
        elif not tail.startswith("codes/"):
            tail = "codes/" + tail
        url = f"{WORKSHOP_RAW_ROOT}/{quote(tail, safe='/')}"
    return fetch_bytes(url, limit=limit)


def config_root() -> Path:
    return Path(Config.config_folder)


def cache_dir(create: bool = False) -> Path:
    folder = config_root() / CACHE_FOLDER
    if create:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def cache_codes_dir(create: bool = False) -> Path:
    folder = cache_dir(create=create) / CODES_FOLDER
    if create:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def read_meta() -> dict:
    path = cache_dir() / META_FILE
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_meta(meta: dict) -> None:
    path = cache_dir(create=True) / META_FILE
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def prefer_offline() -> bool:
    return bool(read_meta().get("prefer_offline"))


def set_prefer_offline(value: bool) -> None:
    meta = read_meta()
    meta["prefer_offline"] = bool(value)
    write_meta(meta)


def human_size(size: int) -> str:
    size = max(0, int(size or 0))
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} GB"


def folder_size(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for item in path.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
        except OSError:
            continue
    return total


def now_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H%M")


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def safe_filename(name: str) -> str:
    """只保留文件名部分，并过滤 Windows 非法字符。"""
    base = Path(str(name or "")).name
    cleaned = "".join(ch for ch in base if ch not in '<>:"/\\|?*').strip(" .")
    return cleaned or "archive.zip"


def load_cached_codes() -> list:
    """把离线索引摊平成上游 `fetch_all_workshop_teams()` 返回的那种列表。"""
    path = cache_dir() / INDEX_FILE
    if not path.is_file():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return flatten_index(payload)


def cached_archive(code: dict):
    """返回该配置在离线缓存里的 zip 路径，找不到返回 None。"""
    name = code.get("filename")
    if not name:
        return None
    path = cache_codes_dir() / safe_filename(name)
    return path if path.is_file() else None


# ------------------------------------------------------------------ 交互方式解锁
# 上游 config.py 的 windows.interaction 是**单值字符串**，连接面板就只列出它一个，
# 选不到 Pynput / PyDirect / ForegroundPostMessage / Genshin。但上游运行时其实
# 完整支持 list：DeviceManager.__init__ 与 connection.interaction_options() 都有
# isinstance(list) 分支，会按列表顺序把全部方法列出来。
#
# config.py 每次程序更新都会被覆盖，所以补丁不写在 config.py 里：页面模块加载时
# 改**运行中的配置字典**（不改文件），这样升级后无需再手动改 config.py。
INTERACTION_METHODS = (
    "PostMessage",             # 后台消息；兼容性最好，个别按键会被吞
    "Pynput",                  # SendInput，前台输入，最稳
    "PyDirect",                # SendInput 变体
    "ForegroundPostMessage",   # 切到前台后发消息
    "Genshin",                 # 原神式，特定场景用
)


def _running_app_config():
    """拿到主程序正在用的那份 config 字典（DeviceManager 持有其中 windows 的引用）。"""
    candidates = []
    try:
        app = getattr(og, "app", None)
        if app is not None:
            candidates.append(getattr(app, "config", None))
    except Exception:
        pass
    try:
        import config as app_config_module
        candidates.append(getattr(app_config_module, "config", None))
    except Exception:
        pass
    for cfg in candidates:
        if isinstance(cfg, dict) and isinstance(cfg.get("windows"), dict):
            return cfg
    return None


METHOD_TO_CLASS = {
    "PostMessage": "PostMessageInteraction",
    "Genshin": "GenshinInteraction",
    "ForegroundPostMessage": "ForegroundPostMessageInteraction",
    "Pynput": "PynputInteraction",
    "PyDirect": "PyDirectInteraction",
}


def _sync_device_manager(methods):
    """config.py 是单值时，DeviceManager 启动时只会认到那一个方法。

    升级后的第一次启动就是这种情况：保存的选择（如 Pynput）被忽略、实际用了
    PostMessage，面板却仍显示 Pynput。这里按保存值把类补回去，不必重启设备。
    """
    try:
        dm = getattr(og, "device_manager", None)
        if dm is None or not hasattr(dm, "win_interaction_class"):
            return
        saved = str(dm.config.get("interaction") or "") if getattr(dm, "config", None) else ""
        if not saved or saved not in list(methods):
            return
        class_name = METHOD_TO_CLASS.get(saved)
        if not class_name:
            return
        from ok.device import interaction as interaction_module
        cls = getattr(interaction_module, class_name, None)
        if cls is not None and getattr(dm, "win_interaction_class", None) is not cls:
            dm.win_interaction_class = cls
            import logging
            logging.getLogger("ok").info(f"toolbox: 已按保存的选择恢复交互方式 {saved}")
    except Exception:
        pass


def unlock_interaction_methods(methods=INTERACTION_METHODS):
    """把 windows.interaction 改成多值列表（幂等），并同步已保存的选择。"""
    try:
        cfg = _running_app_config()
        if cfg is None:
            return False, None
        windows = cfg["windows"]
        current = windows.get("interaction")
        changed = False
        if not (isinstance(current, list) and current):
            windows["interaction"] = list(methods)
            changed = True
        methods_now = windows["interaction"]
        _sync_device_manager(methods_now)
        if changed:
            import logging
            logging.getLogger("ok").info(
                f"toolbox: 已解锁交互方式 {list(methods_now)}（config.py 的单值限制已绕过）")
        return changed, list(methods_now)
    except Exception as error:  # 任何失败都不能影响插件加载
        import logging
        logging.getLogger("ok").warning(f"toolbox: 解锁交互方式失败 {error}")
        return False, None


try:
    unlock_interaction_methods()
except Exception:
    pass
