**使用本工具存在封号风险。如果你不清楚自己在做什么，请不要使用。**

### Changelog (English)

- Dual-upstream sync beta (`okww v4.0.1 -> v4.0.2`, `ok-script 3.0.34 -> 3.0.35`, `coco-ww v2.0.10 -> main` preview; no release package built, appears in launcher under prerelease/test versions):
  - **`okww v4.0.2` delta** (kept `BaseCombatTask.py` area-based concerto detection — `#1971` `measure_con_arc` remains excluded; skipped `pyproject.toml`, `requirements.txt`, and `tests/`):
    - `AutoLoginTask.py`: continue checking monthly card for 60s after login (#1936).
    - `CultivationTask.py`: normalize material names via OpenCC `t2s` (#1937), confirm early-access story notices (#1976), handle 2-line wrapped echo rows, and increase echo scroll count `3 -> 6` (#1975).
    - `DomainTask.py`: recover when reward chest cannot be reached via `recover_unreached_treasure()` with revive detection (#1668).
    - `EchoBoxMixin.py`: accept English `"Valuables"` Bag tab (`Special|Valuables`, #1922).
    - `BaseWWTask.py`, `DailyTask.py`, `MultiAccountDailyTask.py` (function-level merge preserving F4 priority, Terminal fallback, off-season skip, and `TAP_TO_CONTINUE_PATTERN`): add `CONTINUE_PROMPT_PATTERN`, full-size `treasure_icon` fallback at 1440p (#1938), close Battle Pass reward summary popup (#1972), and claim 2+ seven-day check-in gifts one by one (#1974).
    - `MultiAccountConfigDialog.py`: bump max width `960 -> 1040` while keeping embedded task dialog behavior (#1979).
  - **`ok-script 3.0.35` selective delta**: `ok/__init__.py` (`runtime.quit()` on headless `run_task` exception), `ok/child_session/agent.py` (`SetProcessDpiAwareness(2)` for physical-pixel capture under display scaling), `ok/child_session/launcher.py` (skip service-account tokens `S-1-5-18/19/20`), and 3-line `ContentLayer.hasHeightForWidth() -> False` in `ok/ui/qt/kit/window.py` (preserving Apple-design shell).
  - **`coco-ww` preview delta** (`main` @ `8a15a9b`, skipped gold `#F2C14E` theme overwrite, `README.md`, `docs/`, and `tests/`):
    - `src/keybar/{bar,watch}.py`: keep floating key bar visible when game is in background (hidden only when minimized/cloaked), keep z-order above the game window via `HWND_TOPMOST`/`HWND_NOTOPMOST` flip, and remove the `_in_team` lookup causing mid-combat disappearance.
    - Added **"其他 → 抽卡记录"** (`src/gacha/*`, `src/gui/{OtherTab,GachaPanel,GachaForecast,GachaManual}.py`, registered in `config.py`): local log URL reading (in-memory only), official gacha API sync, local history (`configs/gacha/records.json`), weapon icons (`static.nanoka.cc`), exact odds calculator, manual backfill, and import/export — adapted to `src.plugins.axis_recorder.gamelog`, local WCAG `text_on()` helper, and `shiboken6.isValid()` theme guards.
    - `src/gui/EndgameTab.py`: add theme-aware right-aligned `16×16` warning `issue_icon` in slot column for rows with issues; `src/plugins/axis_recorder/RecorderTab.py`: add `8px` spacing between stage chips.
  - **i18n fix**: added missing `zh_CN`/`zh_TW` entries for `"Loading workshop index..."` and `"Downloading team archive..."` and recompiled `ok.mo` (`verify_sync.py` i18n coverage 70/70).

### 更新日志 (中文)

- 双上游同步测试版（`okww v4.0.1 -> v4.0.2`、`ok-script 3.0.34 -> 3.0.35`、`coco-ww v2.0.10 -> main` 预览；不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **`okww v4.0.2` 增量**（保留 `BaseCombatTask.py` 面积法协奏检测，继续排除 `#1971` `measure_con_arc` 黑名单；跳过 `pyproject.toml`、`requirements.txt` 与 `tests/`）：
    - `AutoLoginTask.py`：登录后 60 秒内继续检测晚弹出的月卡（#1936）。
    - `CultivationTask.py`：OpenCC 繁简归一材料名（#1937）、确认提前开放提示（#1976）、兼容两行换行声骸名并将翻页数 `3 -> 6`（#1975）。
    - `DomainTask.py`：走不到奖励宝箱时通过 `recover_unreached_treasure()` 退本重试并检查复活弹窗（#1668）。
    - `EchoBoxMixin.py`：英文客户端识别 `Valuables` 背包标签（#1922）。
    - `BaseWWTask.py`、`DailyTask.py`、`MultiAccountDailyTask.py`（函数级移植，保留 F4 优先、Terminal 回退、休播跳过与 `TAP_TO_CONTINUE_PATTERN`）：补 `CONTINUE_PROMPT_PATTERN`、1440p 宝箱图标全尺寸回退匹配（#1938）、关闭先约电台领奖结算弹窗（#1972）与七日签到多份待领逐份领取（#1974）。
    - `MultiAccountConfigDialog.py`：最大宽度 `960 -> 1040`（保留 `embedded=True` 与启停隐藏，#1979）。
  - **`ok-script 3.0.35` 差量**：`ok/__init__.py`（无界面异常时 `runtime.quit()` 防线程驻留）、`ok/child_session/agent.py`（`SetProcessDpiAwareness(2)` 修显示缩放截图裁切）、`ok/child_session/launcher.py`（跳过服务账户 token `S-1-5-18/19/20`）、`ok/ui/qt/kit/window.py`（仅补 3 行 `ContentLayer.hasHeightForWidth() -> False`，保留 Apple-design 壳层）。
  - **`coco-ww` 预览增量**（`main` @ `8a15a9b`，跳过金色主色 `#F2C14E` 覆盖、`README.md`、`docs/` 与 `tests/`）：
    - `src/keybar/{bar,watch}.py`：游戏在后台时保持悬浮按键框可见（仅最小化/其他虚拟桌面隐藏）、通过 `HWND_TOPMOST`/`HWND_NOTOPMOST` 提回游戏上方，并移除导致战斗中消失的 `_in_team` 调用。
    - 新增 **「其他 → 抽卡记录」**（`src/gacha/*`、`src/gui/{OtherTab,GachaPanel,GachaForecast,GachaManual}.py`，已在 `config.py` 注册）：从本地游戏日志读取唤取链接（仅内存）、查询官方接口、本地保存 `configs/gacha/records.json`、武器图标缓存（`static.nanoka.cc`）、抽卡预期精确计算、手动补录与导入导出；已适配 `src.plugins.axis_recorder.gamelog`、本地 WCAG `text_on()` 对比度函数与 `shiboken6.isValid()` 主题守卫。
    - `src/gui/EndgameTab.py`：配队表存在问题的行在「位置」格右侧补 `16×16` 随主题变色的警告图标；`src/plugins/axis_recorder/RecorderTab.py`：叠加开关芯片之间增加 `8px` 间距。
  - **i18n 修复**：补齐 `"Loading workshop index..."` 与 `"Downloading team archive..."` 的 `zh_CN`/`zh_TW` 词条并重编 `ok.mo`（`verify_sync.py` 覆盖率 `70/70`）。

### Install from source / 源码安装

See the [README](https://github.com/ENRIN233/ok-wuthering-waves#readme) of this fork.
