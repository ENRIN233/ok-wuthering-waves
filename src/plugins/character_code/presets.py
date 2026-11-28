"""同一支队伍的多套代码预设（character-code 插件自带）。

为什么预设放在队伍目录**外面**
--------------------------------
ok-ww 导入 zip 时 `import_custom_team()` 会把整支队伍目录改名成 `.backup`
然后 `shutil.rmtree` 掉，再换上新目录。放在 `configs/custom_teams/<队伍>/`
里的任何东西都会随之消失，所以预设存到：

    configs/team_presets/<队伍键>/<预设 id>/
        A.py  B.py  C.py      三个成员的代码
        meta.json             name / description / author / version / 创建时间 / 来源
    configs/team_presets/<队伍键>/active.json    当前生效的预设 id

切换预设 = 把预设里的三份代码写回队伍目录的 `.py` 与 `.import.py`，并把
`code_mode` 设成 `import` —— 与上游「切换为导入代码」走同一条
`_write_team_code()`，所以队伍状态、漂移判定、导出/上传都不受影响。

导入方式完全不变：zip 安装、工坊拉取仍然覆盖整支队伍；插件只是在导入成功后
额外把这份代码存成一套预设，并把它设为当前预设。
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

from src.char import CustomCharLoader as loader

PRESET_ROOT_NAME = "team_presets"
META_FILE = "meta.json"
ACTIVE_FILE = "active.json"
META_FIELDS = ("name", "description", "author", "version")


# ------------------------------------------------------------------ 路径

def preset_root(root=None) -> Path:
    if root is not None:
        return Path(root)
    return Path(loader.get_custom_team_root()).parent / PRESET_ROOT_NAME


def team_preset_dir(team, root=None) -> Path:
    return preset_root(root) / loader.get_team_key(team)


def _preset_dir(team, preset_id, root=None) -> Path:
    safe = re.sub(r"[^0-9A-Za-z_.-]+", "_", str(preset_id)).strip("_")
    if not safe:
        raise ValueError("invalid preset id")
    return team_preset_dir(team, root) / safe


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ------------------------------------------------------------------ 查询

def list_presets(team, root=None) -> list:
    """返回该队伍的预设列表（新的在前），每项含 label / id / 元信息。"""
    folder = team_preset_dir(team, root)
    items = []
    if not folder.is_dir():
        return items
    for child in sorted(folder.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name.startswith("."):
            continue
        meta = _read_json(child / META_FILE, {})
        if not isinstance(meta, dict):
            meta = {}
        meta.setdefault("id", child.name)
        meta.setdefault("created_at", "")
        meta["label"] = preset_label(meta)
        items.append(meta)
    items.sort(key=lambda m: (str(m.get("created_at") or ""), str(m.get("id"))), reverse=True)
    return items


def preset_label(meta: dict) -> str:
    """菜单里显示的预设名：优先用保存时给的名字，否则用队伍名+版本+作者。"""
    label = str(meta.get("label") or "").strip()
    if not label:
        name = str(meta.get("name") or "").strip()
        version = str(meta.get("version") or "").strip()
        author = str(meta.get("author") or "").strip()
        label = name or "未命名"
        if version:
            label = f"{label} {version}"
        if author:
            label = f"{label} · {author}"
    created = str(meta.get("created_at") or "")
    if created:
        label = f"{label} ({created[5:16].replace('T', ' ')})"
    return label


def active_preset(team, root=None):
    folder = team_preset_dir(team, root)
    data = _read_json(folder / ACTIVE_FILE, {})
    pid = data.get("id") if isinstance(data, dict) else None
    if pid and _preset_dir(team, pid, root).is_dir():
        return pid
    return None


def set_active_preset(team, preset_id, root=None) -> None:
    folder = team_preset_dir(team, root)
    _write_json(folder / ACTIVE_FILE, {"id": preset_id})


# ------------------------------------------------------------------ 保存

def _current_codes(team) -> dict:
    names = loader.normalize_team(team)
    return {name: loader.get_team_char_file(names, name).read_text(encoding="utf-8")
            for name in names}


def _same_codes(folder: Path, names, codes) -> bool:
    for name in names:
        path = folder / f"{name}.py"
        try:
            if path.read_text(encoding="utf-8") != codes[name]:
                return False
        except OSError:
            return False
    return True


def save_preset(team, root=None, label=None, source="manual", manifest=None,
                dedupe=True):
    """把队伍当前代码存成一套预设，返回 meta（含 id）。

    dedupe=True 时若已有内容完全相同的预设，直接复用并设为当前，避免反复导入
    同一个包时堆出一串重复项。
    """
    names = loader.normalize_team(team)
    codes = _current_codes(team)
    manifest = manifest if isinstance(manifest, dict) else loader.read_team_manifest(names)

    if dedupe:
        for item in list_presets(names, root):
            folder = _preset_dir(names, item["id"], root)
            if _same_codes(folder, names, codes):
                # 代码一模一样：不重复建一套；但如果这次给了名字，就当成重命名
                if label and str(label).strip() and item.get("label") != str(label).strip():
                    meta = _read_json(folder / META_FILE, {})
                    if isinstance(meta, dict):
                        meta["label"] = str(label).strip()
                        _write_json(folder / META_FILE, meta)
                        item["label"] = preset_label(meta)
                set_active_preset(names, item["id"], root)
                return item

    preset_id = time.strftime("%Y%m%d-%H%M%S")
    folder = _preset_dir(names, preset_id, root)
    suffix = 1
    while folder.exists():
        suffix += 1
        preset_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{suffix}"
        folder = _preset_dir(names, preset_id, root)

    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / f"{name}.py").write_text(codes[name], encoding="utf-8")

    meta = {field: str(manifest.get(field) or "") for field in META_FIELDS}
    if label:
        # 只当预设名用，不覆盖 meta["name"]——那个是队伍说明，切换时会写回 team.json
        meta["label"] = str(label)
    meta.update({
        "id": preset_id,
        "source": source,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "team": list(names),
    })
    _write_json(folder / META_FILE, meta)
    set_active_preset(names, preset_id, root)
    meta["label"] = preset_label(meta)
    return meta


# ------------------------------------------------------------------ 切换 / 删除

def read_preset(team, preset_id, root=None):
    names = loader.normalize_team(team)
    folder = _preset_dir(names, preset_id, root)
    if not folder.is_dir():
        raise ValueError(f"预设不存在: {preset_id}")
    codes = {}
    for name in names:
        path = folder / f"{name}.py"
        if not path.is_file():
            raise ValueError(f"预设缺少 {name}.py")
        codes[name] = path.read_text(encoding="utf-8")
    meta = _read_json(folder / META_FILE, {})
    if not isinstance(meta, dict):
        meta = {}
    meta.setdefault("id", preset_id)
    meta["label"] = preset_label(meta)
    return codes, meta


def switch_preset(team, preset_id, root=None) -> dict:
    """把指定预设写回队伍目录并设为导入代码。返回预设 meta。"""
    names = loader.normalize_team(team)
    codes, meta = read_preset(names, preset_id, root)
    write = getattr(loader, "_write_team_code", None)
    if write is None:
        raise RuntimeError("上游去掉了 _write_team_code，预设切换需要更新插件")
    write(names, codes, import_codes=codes, mode=loader.TEAM_CODE_MODE_IMPORT)
    # 队伍说明跟着预设走，但只覆盖这四个描述字段，code_mode 等其它键保持上游写的值
    manifest = loader.read_team_manifest(names)
    changed = False
    for field in META_FIELDS:
        value = str(meta.get(field) or "")
        if value and manifest.get(field) != value:
            manifest[field] = value
            changed = True
    if changed:
        loader.write_team_manifest(names, manifest)
    set_active_preset(names, preset_id, root)
    return meta


def delete_preset(team, preset_id, root=None) -> None:
    names = loader.normalize_team(team)
    folder = _preset_dir(names, preset_id, root)
    if folder.is_dir():
        shutil.rmtree(folder, ignore_errors=True)
    if active_preset(names, root) == preset_id:
        (team_preset_dir(names, root) / ACTIVE_FILE).unlink(missing_ok=True)


def ensure_preset(team, root=None) -> str:
    """当前没有预设时，把正在用的代码存一套「当前代码」，返回预设 id。"""
    pid = active_preset(team, root)
    if pid:
        return pid
    presets = list_presets(team, root)
    if presets:
        set_active_preset(team, presets[0]["id"], root)
        return presets[0]["id"]
    meta = save_preset(team, root=root, label="当前代码", source="snapshot")
    return meta["id"]


def purge_team(team, root=None) -> None:
    """删除整支队伍的预设（队伍被删除时调用）。"""
    folder = team_preset_dir(loader.normalize_team(team), root)
    if folder.is_dir():
        shutil.rmtree(folder, ignore_errors=True)
