# Changelog

Release history starts at v3.0.0.

> v3.9.x is this project's own version line; it continues after upstream v3.8.21.

## 4.0.7-beta.2 (2027-01-02)
- Full-repo `2K` (`2560x1440`) scaling/recognition audit fixes and recent live-log bug fixes (no release package built, appears in launcher under prerelease/test versions):
  - **Fix `GardenTask` weekly progress OCR misread at both `2K` and `1080p`** (`src/task/GardenTask.py`): tightened `is_weekly_garden_completed()` crop `to_y` from `0.956` to `0.925`, cleanly excluding the decorative glyph line (`y=0.9278..0.9313`) below `游历值` (`y=0.8852..0.9215`) that caused OCR garbage (`2`, `22 7??`, `470652271484027`) and aborted `DailyTask`. Verified `3/3` real screenshots (`2K` ×2, `1080p` ×1).
  - **Fix `BaseWWTask` `ESC` bounce `TypeError` & `find_one(list)` warning spam** (`src/task/BaseWWTask.py`, `src/task/guide_targets.py`, `src/task/NightmareNestTask.py`, `src/task/DailyTask.py`, `src/task/MergeEchoTask.py`): removed invalid `returning_to_main=True` passed to `super(BaseWWTask, self).back()` (`BaseInteraction.back()` crash logged as `Skipping version mail`); replaced `find_one([...])` / `wait_feature([...])` calls with `_find_best_feature([...])` to eliminate 33–38× `too many 2` warning spam per run.
  - **Scale FFT forte amplitude & `min_width` guards across 6 characters** (`src/char/{Changli,Lupa,Carlotta,Zhezhi,Phoebe,Ciaccona}.py`, `src/char/Zani.py`): scaled `min_amp` by `(screen_height / 2160)²` and `min_width = max(16, round(64 * screen_height / 2160))` so `Changli`/`Lupa`/`Carlotta`/`Zhezhi`/`Phoebe`/`Ciaccona` forte detection works accurately across `4K`/`2K`/`1080p`/`720p` (previously mathematically unreachable on `Changli` at `2K`/`1080p` and blocked by `width < 64` at `900p`/`720p`); fixed `Phoebe.confession_ready` `hcenter=True` for ultrawide; clamped `Zani.zani_blazes_color` red max `257 → 255`.
  - **Fix `2K` image processing, fallbacks & rounding** (`src/combat/CombatCheck.py`, `src/task/BaseCombatTask.py`, `src/task/BaseWWTask.py`, `src/task/FarmEchoTask.py`, `src/task/boss_picker.py`, `src/endgame/wastes_run.py`, `src/task/MatrixTask.py`, `ok/feature/FeatureSet.py`): added full-res fallback to `CombatCheck.check_f_break` (`target_height=720` odd-pixel blur at `1440p`); scaled `boss_health_box`, waypoint dedup tolerance, `isolate_gua_strokes` ellipse kernel (`k=7` at `2K`, `5` at `1080p`), `FarmEchoTask.click_boss_octagon` close kernel & search offsets, and F2 book row-stability tolerance; added post-resize bounds guard in `FeatureSet.find_one_feature`; switched `wastes_run._region` to `round()` and `MatrixTask.read_level` to `fatigue_readers(k)[0]`.
  - **Multi-monitor & Auto borderless `2K` window resize** (`ok/util/{window,win32_window}.py`, `ok/device/capture_methods/hwnd_window.py`, `ok/core/start_controller.py`, `ok/device/DeviceManager.py`): added `get_monitor_rect_for_hwnd()` so resize checks and centering use the monitor containing the game window; allowed borderless `2560x1440`/`1920x1080` in `Auto` mode and `DeviceManager` explicit resizes; verified `client_width`/`client_height` after windowed resize.

## 4.0.7-beta.1 (2026-12-31)
- Fix cloud game cursor auto-hide being overridden by the official `.custom-cursor * !important` rule (no release package built, appears in launcher under prerelease/test versions):
  - **Higher-specificity cursor hiding (`src/cloud_input.py`)**: upgraded `HIDE_CURSOR_JS` (`version: 2`) from `* { cursor: none !important; }` (`0,0,0`) to `:root:not(#__okww_no_cursor)` (`1,1,0`) covering elements and `::before`/`::after`, defeating `mc.kurogames.com/cloud/#/`'s `.custom-cursor * { cursor: url(...), auto !important }` (`0,1,0`). Auto-upgrades any legacy `v1` style and cleanly restores `.custom-cursor` when `Hide System Cursor` is turned off or devices change.
  - **Safe iframe coverage (`src/cloud_input.py`)**: `_evaluate()` now applies/restores the style across all live child `page.frames` while skipping frames without an execution context (avoiding `browser_cdp._execution_context()`'s 30s wait).

## v4.0.6 (2026-12-31)
- Formal hotfix release fixing immediate cloud-game browser shutdown after launch (triggers GitHub Actions CI portable package build):
  - **Fix `AttributeError: 'Page' object has no attribute 'on'` on cloud game launch** (`ok/device/browser_cdp.py`): implemented `Page.on(event, handler)` with duplicate registration guard and dispatched `'load'` listeners (with per-handler exception isolation) inside `Page._on_lifecycle()` for main-frame load events, fixing the immediate launch-and-close crash loop introduced when `ok-script 3.0.37` (`#159`) added `self.page.on('load', self._on_page_load)` in `ok/device/capture_methods/browser.py:354` (which also caused 5s exit timeouts and `ExitWatchdog` forced termination when closing OK-WW mid-retry). Audited all `ok/device/` and `src/` calls — no other `browser_cdp` API gaps exist.
  - **Includes `docs/images/` README gallery assets**: captures commit `481fd24` (8 verified Chinese showcase screenshots) inside the `v4.0.6` release tag.

## v4.0.5 (2026-12-31)
- Formal release consolidating `4.0.4-beta.1`–`4.0.4-beta.2`, `4.0.5-beta.1`–`4.0.5-beta.7`, and the redesigned `README.md` showcase gallery (triggers GitHub Actions CI portable package build):
  - **Dual-upstream delta sync (`coco-ww v4.0.15 → v4.0.16` + `okww` previews `#2002` / `#2006`)**: Auto Matrix `算力支援` (`+45%` final damage, `MatrixAidDialog`, `AidPickDialog`, 3-avatar inline indicator), outlier-filtered scoring (6-chain floor `25,000`, separate retry counts, ready-team preservation, follow-table singularity execution, 3× retry logging, bottom retry guard, `game_to_front`), 46 real-capture card PNGs with `CARD_BACK` compositing & `1080p → 2K` fatigue enlargement, `TableRowDrag` row reordering (disabled in auto-analysis), `TeamVariants._remove_work_folder` read-only folder fix (`WinError 5`, #18), `BaseWWTask.walk_to_treasure` `WaitFailedException`, `DailyTask` distinct Simplified Chinese warnings, and 5-locale incremental i18n merge. Preserved all fork patches and skipped blacklisted `CustomCharLoader.py`.
  - **Liquid Glass UI, Dual Light Palettes & `468px` Equal-Width `RunBar` / `ConnectionPopover`**: added `LIGHT_PALETTES` widening the 4-tier luminance hierarchy (`Ice Porcelain` default / `Wuthering Mist` selectable live in `SettingsPage`, persisted in `configs/ui_config.json`, dark mode unchanged); shared zero-`QGraphics*Effect` `glass.py` with `0.5×` render + `4×` OpenCV Gaussian blur (`30.41ms → 2.50ms`, `12.2×` faster) and single `snap_hairline` rounded corners; `468px` Scheme 1 `RunBar` + `ConnectionPopover` (`edge_dx=(0,0)`) fixing `-200px` click-shrink and forced-scrollbar right-edge clipping with sunken option wells, raised active cards (`3px` accent bar + `✓`), and frosted `ComboBox` fixing the 1-item height bug across the entire app.
  - **`165 Hz` Continuous Spring Motion**: tissue-pull elastic scale for `Popover` / `ConnectionPopover` (`ENTER 314.2ms / 160.9 FPS, peak=1.031`; over-targeted `EXIT 148.2ms / 159.6 FPS` fading via `C¹` `smoothstep` to `0.000`, zero stall/pop, `delta=0.0000` mid-flight continuity, synced `RunBar` chevron, `-79.5%` overlay repaint area, `LIVE_CALL=10.39ms`).
  - **4-Batch Apple Design Audit, `EndgameTab` Plan A & Pro Workspaces**: fixed `v4.0.3` zombie cell widgets & bottom-up layout settle; redesigned `EndgameTab` into Plan A glass cockpit with zero-`setCellWidget` `PlanRowDelegate`, collapsible roster drawer, vertically centered toolbar, and self-hosted lazy shell (cold **`593.30ms → 8.69ms`**, `68×` faster; warm **`163.22ms → 0.60ms`**, `272×` faster); upgraded `ok/ui/qt/kit/` (dual-end AA contrast, accessibility signals, `60↔165Hz` `FrameClock`, `info` tone, reusable components); built 3-column `AxisRecorderTab` Pro workbench with narrow-width readability (`SIDEBAR_AUTO_COLLAPSE_W=1280`, `220px` min, `LapStrip 28px`); added `>=880px` split-preview Workshop and `ToolboxTab` Permissions tab with safe `pre-restore-` backup restore; restored pre-refactor `Gacha*` UI styling while keeping invisible leak/cache/debounce fixes.
  - **Redesigned `README.md` & Showcase Gallery**: rewrote `README.md` highlighting dual-upstream differences, core features, and installation/acknowledgments with 8 verified Chinese screenshots & design renders in `docs/images/`.

## 4.0.5-beta.7 (2026-12-31)
- Continuous, stall-free `Popover` / `ConnectionPopover` enter & exit motion curves with `C¹` opacity continuity and synced `RunBar` chevron (no release package built, appears in launcher under prerelease/test versions):
  - **Eliminated exit stall & `0.74 → 0` hard cut** (`ok/ui/qt/kit/popover.py`): replaced the critically damped `SPRING_MICRO` exit to `0.0` (which crawled `140ms` asymptotically while stuck at `74%` opacity) with an over-targeted decisive spring (`_POPOVER_SPRING_EXIT: damping=1.0, response=0.30s → target=-0.22`, cutting cleanly at `p <= 0.015`, deeper `dy=-32px` tuck) paired with a `C¹` `smoothstep` fade reaching **`0.000`** before `hide()` (`220ms → 148.2ms`, `25` frames, **`159.6 FPS`**; last 6 `(p, op)`: `(0.121, 0.040) → (0.096, 0.026) → (0.063, 0.011) → (0.058, 0.010) → (0.032, 0.003) → (0.008, 0.000)`).
  - **Symmetric enter tail cleanup & smooth materialize** (`ok/ui/qt/kit/popover.py`): tuned `_POPOVER_SPRING_ENTER` to `damping=0.74, response=0.24s, epsilon=0.004, velocity_epsilon=0.08` (`419.1ms → 314.2ms`, `45` frames, **`160.9 FPS`**, `peak_p=1.031` velvet cushion, zero dead tail) with `C¹` `smoothstep` opacity from `0.52 → 1.00` reaching solid within `~40ms` (no ghosting, no sudden snap).
  - **Zero-jump mid-flight interrupts & synced chevron** (`ok/ui/qt/kit/popover.py`, `ok/ui/qt/shell/run_bar.py`): tracked `_phase_start_p`/`_phase_start_op` so `MID_OPEN → DISMISS` and `MID_CLOSE → REOPEN` preserve exact opacity (`delta=0.0000`) and spring velocity; added `Popover.closing` signal wired to `ConnectionPill.set_open(False)` so the chevron rotates back on frame 0 of closing instead of lagging behind.

## 4.0.5-beta.6 (2026-12-31)
- True translucent Gaussian blur, single-stroke rounded glass corners, and `165 Hz` tissue-pull elastic scale animation for `Popover` / `ConnectionPopover` (no release package built, appears in launcher under prerelease/test versions):
  - **Restored unmistakable frosted Gaussian blur & `12.2×` faster grab** (`ok/ui/qt/kit/glass.py`, `ok/ui/qt/shell/connection.py`, `ok/ui/qt/kit/inputs.py`): rebalanced over-washed parameters (`blur_sigma=14, wash_alpha=0.89` + `185/255` white header veil → **`blur_sigma=8.0, wash_alpha=0.60` light / `0.58` dark, `sat_boost=1.24`**, top sheen `48/255`); aligned `ComboBox` (`7.5, 0.60/0.56, 1.24`); added `exclude_widgets` so `_FloatingShadow` & `_PopoverRevealOverlay` never bleed into the blur; switched `grab_frosted_backdrop` to half-res rendering + `4×`-downsampled OpenCV blur/vibrancy/wash (exact same spatial blur radius, cutting cold frost `35.91ms → 11.48ms` and warm frost **`30.41ms → 2.50ms`**).
  - **Single physical-pixel rounded corner border** (`ok/ui/qt/kit/glass.py`): removed the concentric closed inner ring from `paint_glass_rim()` and replaced the closed bottom crease stroke in `paint_static_glass_capsule()` with a clipped linear shade wash, leaving one crisp `snap_hairline` outline with zero double-edge gap across `ConnectionPopover`, `RunBar`, and `ComboBox` (verified via `4×` pixel zoom).
  - **Tissue-pull elastic scale animation at full `165 Hz`** (`ok/ui/qt/kit/popover.py`, `ok/ui/qt/shell/connection.py`): added `_PopoverRevealOverlay` (zero `QGraphics*Effect`, keeps real widget focused for `Esc` & mid-flight reversal) emerging seamlessly from the anchor seam (`dy: -26px → 0`, `scaleY: 0.82 → 1.00`, `scaleX: 0.94 → 1.00`, steep opacity `0.74 → 1.00` reaching solid by `~48ms`), `_POPOVER_SPRING_ENTER` (`damping=0.76, response=0.28s`, `2.5%` cushion settle `@ 215ms`), critically damped `SPRING_MICRO` exit, and `_prepare_before_reveal()` so frame 0 carries live frosted blur; tightened overlay geometry to the animated envelope (`1,260,000 → 258,352 px²`, **`-79.5%`**), hitting **`168.6 FPS` median (`5.93ms`, P95 `7.34ms`, `LIVE_CALL=10.39ms`)** vs prior `110.7 FPS` (`37.6–63.2ms`).

## 4.0.5-beta.5 (2026-12-31)
- Scheme 1 equal-width `468px` Liquid Glass `RunBar` + `ConnectionPopover`, click-shrink & right-clip bugfix, clean milky-porcelain frost, and two selectable light-mode color palettes (`Ice Porcelain` / `Wuthering Mist`) (no release package built, appears in launcher under prerelease/test versions):
  - **Two selectable light-mode palettes (`0 ms` live switch, dark mode unchanged)** (`ok/ui/qt/kit/theme.py`, `ok/ui/qt/common/config.py`, `ok/ui/qt/MainWindow.py`, `ok/ui/qt/settings/settings_page.py`): added `LIGHT_PALETTES` widening the 4-tier luminance hierarchy (`sidebar → window → inset → surface`) from `~3–4%` to `12–16%` — **Ice Porcelain** (`porcelain`, default: `#DFE5EF / #EDF1F7 / #E4E9F2 / #FFFFFF` + `#0F6CE8`) and **Wuthering Mist** (`wuthering`: `#D9E2E6 / #E9EFF2 / #DFE7EC / #FFFFFF` + `#0E7490`); persisted `light_palette` in `configs/ui_config.json` (safe fallback on invalid values); added a **Light Palette** `TabStrip` selector in `SettingsPage` (EN/zh-Hans/zh-Hant + search keywords) reusing `crossfade_theme_transition`.
  - **Refined light-mode Liquid Glass & spotless milky-porcelain frost** (`ok/ui/qt/kit/glass.py`): updated `frost_pixmap` defaults to `blur_sigma=14.0`, `sat_boost=1.06`, `wash_alpha=0.89` light / `0.78` dark gently tinted toward the active light `surface_alt` token (dissolving vivid icons behind popovers into clean porcelain glass instead of muddy stains); upgraded `paint_glass_rim` to a restrained optical pearl inner bevel + crisp `19%` outer edge; upgraded `paint_static_glass_capsule` with 3-step shadow, upper meniscus sheen, and sculpted bottom bevel crease.
  - **Scheme 1 `468px` `RunBar` & zero-shrink / zero-clip `ConnectionPopover`** (`ok/ui/qt/shell/run_bar.py`, `ok/ui/qt/shell/connection.py`, `ok/ui/qt/kit/qss.py`): raised `RunBar` to `HEIGHT=42` (`0px` vertical centering), added crisp disconnected state chip + persistent idle ready chamber (`待机 · WGC/PM`, `待机 · HDR/PN`, `待机 · BitBlt/PM`, `待机 · 子会话/PM`) expanding seamlessly to `POPOVER_WIDTH=468` (`edge_dx=(0,0)`) in wide windows (auto-collapsing on narrow breakpoints), replaced flat gray open fill with a subtle machined inner recess; fixed the `-200px` click-shrink and forced-scrollbar clip bug via in-place option selection caching (`_option_sig` in `_InsetOptionList` / `_PairOptionGroup`), immediate detach + `.show()` on device rebuilds, and a `shiboken6`-guarded `viewport` `Resize` lock guaranteeing `scroll_content.width == viewport.width`; styled sunken option wells with raised active cards (`3px` accent bar + `✓`), symmetrical `_HeaderStatusBadge`, `18px` radius (synced `_shadow._radius`), and `18px` bottom padding.

## 4.0.5-beta.4 (2026-12-31)
- Static Liquid Glass `RunBar`, compact frosted-glass `ConnectionPopover` (fixing right-edge clipping), and Gaussian-blurred `ComboBox` with fixed height & upgraded motion (no release package built, appears in launcher under prerelease/test versions):
  - **Shared frosted Liquid Glass helper** (`ok/ui/qt/kit/glass.py`): zero-`QGraphics*Effect`, zero-desktop-capture in-app backdrop grab (`grab_frosted_backdrop`, layering host window underneath floating popovers) with `2×`-downsampled OpenCV Gaussian blur + `140–142%` vibrancy + satin wash (`~4–5 ms` one-time on open, `0 ms` cached while idle/hover/scroll), plus `paint_glass_rim` and `0 ms` `paint_static_glass_capsule` (with automatic `reduced_transparency` solid fallback).
  - **Static Liquid Glass `RunBar` (Scheme A)** (`ok/ui/qt/shell/run_bar.py`, `ok/ui/qt/kit/qss.py`): machined porcelain/obsidian capsule with dual specular wet lip, faint cyan/pink prism sheen, bottom thickness crease, and subtle status radial glow; removed nested gray `WGC`/`PostMessage` chip boxes in favor of quiet dot-separated metadata (`2560×1440 · WGC · PM`); disconnected state hides `.exe`/capture/input noise (`● 鸣潮 · 未连接 ⌄`); symmetrical `1px × 14px` telemetry divider shown only while active; frosted `F9` keycap radius refined to `7px`.
  - **Compact `ConnectionPopover` & right-edge clipping fix** (`ok/ui/qt/shell/connection.py`): strictly clamped `scroll_content.setFixedWidth(inner_w)` (`vp_w=408, sc_w=408, ref_r=cap_r=sw_r=426` inside `446px`, zero clipping of Refresh/Capture/Switch/right borders); replaced 6 bulky bordered radio cards with a single grouped inset `截图方式` list (hairline dividers + crisp accent checkmark) and compact 2-column `交互方式` cards; removed duplicate `.exe` subtitle line; added frosted Liquid Glass shell, subtle separator, visible `Switch`, and equal-width 4-slot diagnostic toolbar with kit vector icons.
  - **Frosted Gaussian-blur `ComboBox` + 1-item height fix + motion upgrades** (`ok/ui/qt/kit/inputs.py`, `ok/ui/qt/kit/qss.py`): recomputed popup height including `_SHADOW_PAD_T`/`_SHADOW_PAD_B` and `viewportMargins` (`cb2` `vp_h 46 → 72`, `cb3` `108`, `cb5` `180`, `cb12` `360` with scrollbar only past `10` items — fixes both `按配队表` and `ConnectionPopover` target window dropdowns); added one-time frosted backdrop & Liquid Glass rim, origin-anchored unfold + materialize reveal (`scaleY 0.90 → 1.00`, `scaleX 0.96 → 1.00`, `opacity 0.18 → 1.00`, `SPRING_SNAPPY`), and a `SPRING_MICRO` gliding luminous hover pill.

## 4.0.5-beta.3 (2026-12-31)
- Dual-upstream delta sync (`coco-ww v4.0.15 -> v4.0.16` and `okww` post-`v4.0.3` preview commits `#2002` / `#2006`) integrated into the fork's Plan A `EndgameTab` architecture (no release package built, appears in launcher under prerelease/test versions):
  - **Auto Matrix `算力支援` (Special Circuit), scoring, & table-mode ordering** (`src/endgame/matrix_aid.py`, `matrix_cards.py`, `matrix_model.py`, `matrix_run.py`, `planner.py`, `settings.py`, `axis_overrides.json`, `src/task/MatrixTask.py`, `src/gui/MatrixAidDialog.py`): added `算力支援` (`+45%` final damage, `AidAdvisor` recommendation & confirmation dialog before auto-analysis runs, table-mode `AidPickDialog` + 3-avatar inline indicator in `EndgameTab` `增幅` column), outlier-filtered scoring (6-chain Hiyuki/Lucilla/Suisui floor `25,000`, separate retry counts for advanced/wheelchair axes, ready-team preservation), follow-table singularity execution, 3× retry with stuck-step logging on retry flows, `FILL_RESTART_LIMIT = 1`, bottom `重新挑战` guard, and `game_to_front = True` on Tower/Matrix/Wastes (`src/task/WWOneTimeTask.py`, `TowerTask.py`, `WastesTask.py`). Preserved all fork patches (`build_overrides_with_fallback`, `read_boosts_once`, `LOCAL_BONUS=10`/`LIVE_BONUS=20`, self-hosted lazy shell).
  - **Card recognition & 1080p fatigue accuracy** (`assets/char_heads/cards/*__card.png`, `src/endgame/formation.py`): added 46 real-capture card PNGs, `CARD_BACK` template compositing (automatically reused by fork `_fast_templates`), 1080p→2K fatigue enlargement (`fatigue_readers(k)`), `unknown_cards(..., target=...)`, and coarse/refine early stops.
  - **Drag-to-reorder matrix rows & read-only folder fix** (`src/gui/TableRowDrag.py`, `src/gui/EndgameTab.py`, `src/char/TeamVariants.py`): adapted `TableRowDrag` to Plan A frameless `PlanRowDelegate` (6-dot grip handle on column 0, click passthrough for pickers, disabled under `全自动分析`); fixed read-only archive folder removal (`WinError 5`) via `_remove_work_folder`.
  - **`okww` preview fixes (`#2002`, `#2006`)** (`src/task/BaseWWTask.py`, `src/task/DailyTask.py`, `i18n/*/LC_MESSAGES/ok.{po,mo}`): raise `WaitFailedException` in `walk_to_treasure` so domain recovery catches repeated walk timeouts; distinguish Simplified Chinese window-title detection vs unloaded `CultivationTask` warnings (incremental msgid merge across 5 locales).
  - **Skipped by review boundary**: `src/char/CustomCharLoader.py` (blacklisted; keeps `make_work_folder` ACL fix), `config.py` (upstream version), `src/gui/HomeTab.py` (not present in fork), and upstream `tests/*`.

## 4.0.5-beta.2 (2026-12-31)
- Improved `AxisRecorderTab` narrow-width readability and restored pre-refactor Gacha UI styling (no release package built, appears in launcher under prerelease/test versions):
  - **`AxisRecorderTab` small-scale layout & readability** (`src/plugins/axis_recorder/RecorderTab.py`): raised `SIDEBAR_AUTO_COLLAPSE_W` from `1040` to `1280` and locked `run_sidebar.setMinimumWidth(SIDEBAR_MIN_W)` while visible (`0` when collapsed) with `showEvent` / narrow-open guards so the sidebar never crushes into a `50px` sliver (`1020×740` auto-collapses cleanly; manual open stays `221px`); moved `0.00s` `time_label` into the `读屏` card header so `此刻 | 诊断 18 | 原图` gets full inspector width with zero truncation (`NowPanel` min width `260px`); compacted `FramePanel` playback labels (`事件`) below `820px` and wrapped `frame_label` to a second right-aligned row below `720px`; raised `LapStrip` height `24px → 28px` (clearing the `2px` slow-lap top bar) and increased playhead/hover pill left clearance `2px → 4px`.
  - **Restore pre-refactor Gacha UI styling** (`src/gui/GachaPanel.py`, `src/gui/GachaForecast.py`, `src/gui/GachaManual.py`): reverted visual layout and styling verbatim to `4.0.4-beta.2` (`4df621d`) while keeping invisible non-UI engineering fixes (bound `theme.changed` slots with zero lambda leaks, `_weapon_pixmap_cache` bounded LRU, `250ms` `GachaForecast` save/compute debounce with `hideEvent` flush, and `OtherTab` `parent=self`).

## 4.0.5-beta.1 (2026-12-31)
- Comprehensive 4-batch Apple Design UI audit, P0 bugfix, design-system upgrade, and flagship workspace polish across 79 files (no release package built, appears in launcher under prerelease/test versions):
  - **Batch 1 — P0 fixes, leaks & hot paths**: fixed `OtherTab` `AnimatedStackedWidget(parent=self)`, `GachaPanel`/`GachaForecast`/`character_code`/`PluginTab` `theme.changed` closure leaks, `GachaPanel` weapon icon LRU cache, `GachaForecast` `250ms` save/compute debounce, `Base.small()` bounded tile LRU reuse, `MapRoutePicture` route-layer cache & `FOOT`-only `set_title()`, `MapExport.reveal()` arg list, `EndgameTab` legacy `int` buff matching / AA pill contrast / warning rows / `hero_summary` gaps / `fade rect` timing / ~260 lines dead code cleanup, `character_code/tab.py` preset menu unlock + delete confirm + cached reset check + Workshop `150ms` debounce & delegate action column, `BackupTab` `#deniedWarnCard` style & delegate pills respecting `_overlay_inset`, `RecorderTab` `←/→` search guard / AA contrast / theme sync / dynamic `_cursor_rect` / snapshot drawer / diagnostic summary pills, `MirrorChyan` CDK check race, `PluginTab` silent-check lock decoupling & `Restart now`, `TemplateTab` `_relayout_timer` typo, `ModifyListDialog` cancel zero-emit, `StartLoadingDialog` cancel/`Esc` exit, `LogPage` `record_id` traceback consistency & floating tail pill, `ScheduleTaskTab` `dispose()` & non-blocking refresh & create-before-delete, `MarkUpWindow` cached base pixmap, and `ConnectionPopover` scroll protection & `Pause` action.
  - **Batch 2 — Design system `ok/ui/qt/kit/` upgrade**: dual-end WCAG AA `accent_text` / `primary_bg` / `text_tertiary`, Windows accessibility signals (`effective_reduced_motion`, `reduced_transparency`, `high_contrast`), `theme.install()` skipping child QSS & deferring hidden roots (`before=5 after=5`), `RADIUS`/`SPACE` scales & 6-tier concentric radii (zero `font-weight: 500`), `more`/`save`/`archive` SVG icons, `snap_hairline` & dual-layer 9-slice shadow sprite & `ContentLayer` static corner patches eliminating double borders, `FrameClock` `60↔165Hz` hot-update + `StatusDot` `33ms` / `ProgressRing` `16ms` throttling, read-only `SlidingIndicator.rect()`, `Toast` max-3 queue / `500ms` dedupe / fade overlay, `ComboBox` cached shadow + decoupled animation + `±10px` slide, unified `info` tone across `theme`/`qss`/`feedback`, and reusable `SearchInput` / `EmptyState` / `NoticeBanner` / `SectionHeader` (`components.py`).
  - **Batch 3 — Page & overlay redesign**: single-header unified chrome `(20, 14, 20, 16)` across `TasksPage`/`LogPage`/`ScheduleTaskTab` (`LazyPage`), `MainWindow` `<1040px` auto-compact sidebar, 3-tier responsive `RunBar`, flattened 2-layer `TasksPage` with `CollapsiblePane` & `config_editors` hotkey isolation/secret masking, `SettingsPage` live search/enum-mapped languages/Undo reset/Traditional Chinese motion labels, unified `AboutTab` update card with visible download progress & selectable changelog, incremental `PluginTab`, `DiagnosisPage` cursor zoom & in-panel full OCR, `ChildSessionTab` visibility-gated polling, `EditTaskTab` dirty save button, `MultiAccountConfigTab` header reorder & sticky footer, Kit-native `GuideTargetPicker` with full-row toggle & cached icons, `GachaPanel`/`Forecast`/`Manual` polish, `MapPanel`/`Trails`/`Workshop`/`Export` polish, `KeyBar` physical-pixel `165Hz → 12ms` dirty-rect rendering, `MapOverlay` glass borders / `16ms` lerp / avoidance zones / `15–82Hz` adaptive `Beacon`, `win32_gdi.py` background zero-poll / dirty-rect clear / cached `HPEN`/`HFONT`, and `character_code` single-primary / async diff jump / `Ctrl+F` find bar.
  - **Batch 4 — Flagship workspaces & lazy shell**: `EndgameTab` self-hosted lazy shell (`__init__` cold **`593.30ms → 8.69ms`**, `68×` faster; warm **`163.22ms → 0.60ms`**, `272×` faster; startup widgets `1,217 → 9`, `12/12` `Δy=0, Δh=0, Δview_h=0, cw=0, spread=0.0px`), keyboard/context-menu navigation, `EmptyState`, running-row highlight, drawer search/missing-chain filter & avatar jump; `AxisRecorderTab` 3-column Pro workbench (virtualized run sidebar, `此刻/诊断/原图` inspector, event chips, `LapCompareChart`, `build_feedback` progress, hover ghost hairline, `Shift+wheel`, `[/]`/`Shift+E`, persisted prefs); `PolishedWorkshopDialog` `>=880px` right split preview, current-team filter, sort & `已存在` badges; `ToolboxTab` 3rd `目录权限` tab & `BackupTab` async refresh, snapshot history, safe `pre-restore-` one-click restore, and single cancellable `QProgressBar`.

## 4.0.4-beta.2 (2026-12-30)
- `EndgameTab` Plan A redesign: unified cockpit header, collapsible roster drawer, frameless 4-column two-line delegate list (zero cell widgets), two-tier progressive settings, and vertically centered toolbar (no release package built, appears in launcher under prerelease/test versions):
  - **Unified glass cockpit + collapsible roster drawer** (`src/gui/EndgameTab.py`): embedded `TabStrip('pill')` mode switcher inside `_HeroCockpitCard`, consolidated to a single primary Start/Stop button and on-demand download button, embedded mini avatar strip and `用人 N` button toggling a `CollapsiblePane` character drawer (`gap=0` collapsed; first-expand measures at full width `pane_w=1254 / pane_h=715`).
  - **Frameless 4-column two-line plan list & `OptionPopover`** (`src/gui/EndgameTab.py`): replaced the 6-column `setCellWidget()` table with `PlanRowDelegate` (`位置 | 队伍 · 用轴 | 增幅/信物 | 状态`) and spring-driven `OptionPopover` (`cellWidget=0`, `FLASHES=0`, zero horizontal scrollbars even at `860px`, instant press feedback, semantic status pills, rich hover tooltips, compact issue labels).
  - **Toolbar grouping & vertical centering** (`src/gui/EndgameTab.py`): split strategy controls (left) and `刷新索引` (right) with a custom `_CenteredFlowLayout` so `进阶/椰果轴`, `按定位凑`, `稳态协议`, and `刷新索引` align vertically with `按配队表` (`AlignVCenter`, spread `≤ 1px`).
  - **Two-tier settings & fast zero-drift crossfades** (`src/gui/EndgameTab.py`): removed duplicate bottom Start buttons; moved debug/rare options into default-collapsed `高级与调试选项` drawers (`matrix` height `-564px`, `wastes` `-306px`). Preserved `260ms smoothstep` SIMD mode crossfades below `hero_section` (`FADE_ALIGN mean=0.0000`, `24/24` switches `Δy=0, Δh=0, Δview_h=0`), trimmed `_settle_scroll_layout()` to **`2.98ms`** median (`4.3×` faster).

## 4.0.4-beta.1 (2026-12-30)
- Post-`v4.0.3` cross-audit bugfix beta covering `EndgameTab`, `AxisRecorderTab`, `mapoverlay/look.py`, and `CharacterCodeTab` (no release package built, appears in launcher under prerelease/test versions):
  - **Fix `EndgameTab` resurrected hidden cell widgets** (`src/gui/EndgameTab.py`): Qt's `updateEditorGeometries()` automatically re-shows hidden widgets inside visible table cells (reproduced with `8` resurrected `PickCombo`s on `wastes@1200`). Replaced `cw.hide()` with `table.removeCellWidget()` on `CopiedRow` and plain `BUFF_COLUMN` cells (`flashes=0`, zero zombies).
  - **Fix `EndgameTab` bottom-row clipping on narrow widths & bottom-up layout settle** (`src/gui/EndgameTab.py`): connected `horizontalScrollBar().rangeChanged` to `_refit_plan_table_height()`, used `max(header.height(), header.sizeHint().height())`, called `plan_table.updateGeometries()` before settling, and invalidated/flushed child `FlowLayout`/`Card` layouts bottom-up in `_settle_scroll_layout()`. Eliminates `row_host` (`36px → 92–134px`), `wastes_box` (`51px → 121px`), and `matrix` `dy=56/66px` jumps (`18/18` switches across `1200`/`1000`/`860` verify `Δy=0, Δh=0, Δview_h=0, CLIPPED=False`).
  - **Complete `EndgameTab` snapshot dirty marks** (`src/gui/EndgameTab.py`): mark `snapshot_dirty` when `_set_status()` or `_set_busy()` changes state.
  - **Fix `AxisRecorderTab` cold-load race & same-run reload** (`src/plugins/axis_recorder/RecorderTab.py`): added `_cold_gen` generation token to invalidate stale `QTimer.singleShot(340, ...)` callbacks on quick hide/re-show (`forced=1`), and skipped redundant reload/crossfade in `_on_run_selected()` when `self.run.path == path`.
  - **Skip wasted optical-flow work without OpenCV optflow** (`src/mapoverlay/look.py`): short-circuited `picture()` (resize/CLAHE) and `goodFeaturesToTrack` when `HAS_OPTFLOW` is `False`.
  - **Sync viewport diff highlights on resize & theme change** (`src/plugins/character_code/tab.py`): watched `editor.viewport()` `Resize` (`QTimer.singleShot(0, ...)`) and `theme.changed` so newly exposed lines highlight (`34 → 45`) and stay themed.

## v4.0.3 (2026-12-30)
- Formal release consolidating `4.0.3-beta.1`–`4.0.3-beta.9` plus the `EndgameTab` `plan_table` layout-drift fix (triggers GitHub Actions CI portable package build):
  - **Dual-upstream delta sync (`okww v4.0.2 → v4.0.3`, `ok-script 3.0.35 → 3.0.37`, `coco-ww v4.0.11 → v4.0.15`) & local log fixes** (from `4.0.3-beta.1`):
    - **`ok-script 3.0.37`**: WGC silent-session reopen & SDR HDR skip, decoupled ADB refresh & `request_close_captured_window()`, explicit task error exit code, child-session retry & `AGENT_TIMEOUT_SECONDS=300`, browser pointer-lock mode & stepped moves (keeping `ESC 80ms`), `editor_factory`/`on_form_ready()` (keeping Apple-design UI).
    - **`okww v4.0.3`**: fixes for `GardenTask`, `CultivationTask`, `DailyTask`, `BaseWWTask` (keeping `_find_best_feature`), `TacetTask` `[1, 4, 5, 5, 7]` (keeping tab retry), `ChangeEchoTask`, and `EnhanceEchoTask`; adds `MainQuestTask` + 22 `quest_*.py`, `boss_picker.py`/`TargetEditor.py`, `guide_targets.py`/`GuideTargetPicker.py`, `standard_fusion.py`, `cloud_restart.py`, `Mouse Lock Mode` (keeping `2560x1440`), `coco_annotations.json` additive merge, and 5-locale `i18n` updates.
    - **`coco-ww v4.0.15`**: S3 Matrix/Whimpering adaptation (`formation.py`, `matrix_affixes.py`, `matrix_model.py`, `MatrixTask.py`, `TowerTask.py`/`WastesTask.py` arena & anti-rechallenge guards), 4C realm restart (`FarmEchoTask.py`), floating map overlay + 8 preloaded routes + route workshop + experimental cursor (`src/mapoverlay/*`, `assets/map_overlay/*`, `src/gui/Map*.py`, `OtherTab.py`, `globals.py`), `_drop_wheel_filter()`, and resolution `hint`.
    - **Local P1/P2/P3 fixes**: `TowerTask` `in_realm()` exit guard, `BaseCombatTask` `5.0s` `is_con_full` warning throttle (keeping area-based `count_rings`), `matrix_cards.py` `海维夏` affix, and `zh_CN` typo fix.
  - **Map overlay OpenCV guard & prerelease update-check fix** (from `4.0.3-beta.2`–`4.0.3-beta.3`): guarded missing `cv2.OPTFLOW_USE_INITIAL_FLOW` / `calcOpticalFlowPyrLK` under `ok-opencv-minimal 5.1.0` (`HAS_OPTFLOW` in `src/mapoverlay/look.py`); fixed prerelease version comparison via `version_tag_key()` / `compare_versions()` (`pyappify/versions.py`, `UpdateCard.py`, `pyappify_startup.py`) with auto-refresh when toggling "Check Test Version".
  - **Global SIMD crossfade, `Dialog`/Workshop speedup, HiDPI `1.5×` fix & `165 Hz` `FrameClock`** (from `4.0.3-beta.4`–`4.0.3-beta.8`):
    - Fixed ambient-shadow LRU cache thrash (`surface.py`, `popover.py`; `smooth=False` default, `4.3×` faster shadow blit).
    - Upgraded all `Dialog`s (incl. Team & Route Workshops) to opaque pre-composited SIMD `smoothstep` crossfades (`220ms`/`170ms`, `dialogs.py`; `1200×800@1.0×` `5.60ms → 0.43ms/frame`, `1.5×` `15.80ms → 3.52ms/frame`); batched `PolishedWorkshopDialog._update_table()`.
    - Unified all `AnimatedStackedWidget` page switches on zero-bounce `smoothstep` crossfade (`260ms`, adaptive **`320ms`** for heavy pages) powered by `_CrossfadeBlender` (`cv2.addWeighted`, `1200×800@1.5×` `13.67ms → 3.52ms`, `1920×1080@1.5×` `30.60ms → 7.63ms`, preserving `eff_dpr` with zero `resetTransform()` so Windows `1.5×` HiDPI renders strictly 1:1 `max=0`).
    - Raised `_FrameClock` cap to `165 Hz` (`6ms`, `spring.py`, `0%` idle CPU).
  - **Character Code split animations & viewport-only diff** (from `4.0.3-beta.7`): restored left `team_list` sliding pill (`_TeamListRowIndicator`, `150ms RectSpring`), added right `editor_frame` `220ms` crossfade (`_CodeCrossfadeOverlay`), 12-slot diff cache + `280ms` deferral, and viewport-only `ExtraSelections` (`3,000`-line diff apply **`4.64ms`**, cached switch `96.1ms`).
  - **EndgameTab & RecorderTab smoothness, clipping & layout fixes** (from `4.0.3-beta.7`–`4.0.3-beta.9` + final fix):
    - Opt-in LRU snapshot cache (`motion.py`) + idle `warm_page_snapshot()` (`MainWindow.py`): first switch **`154.0ms → 45.1ms`**, repeat **`14.9ms`** (`10.3×` faster).
    - `plan_table` `setRowHidden()` reuse (`matrix → tower` `162.94ms → 28.18ms`, `wastes` repeat `23.18ms`), fixed `setCellWidget()`-before-`.show()` flashing combo windows (`TOP_LEVEL_FLASH_COUNT=0`), lazy `excluded_table` (`41` rows deferred), `320ms` `_deferred_replan`, and batched `_on_mode_changed()`.
    - Fixed `hero_summary` bottom clipping at `1.5×` DPI (`bot: 2px → 7px`), added reusable `_RegionCrossfadeOverlay` (`motion.py`) for `EndgameTab` 3-mode crossfades (`260ms`, even `top_y` pixel alignment, `mean=0.1244`) and `AxisRecorderTab` deferred cold-start (`340ms` + `260ms` fade) & run-switch (`220ms`) crossfades.
    - **Fixed `plan_table` expand-then-shrink during mode crossfade** (`src/gui/EndgameTab.py`): added `_fit_plan_table_height()` (`setFixedHeight` clamped to `[300, 560]` matching visible rows + header + optional horizontal scrollbar) and `_settle_scroll_layout()` before capturing `in_pix`, eliminating the `458px → 300px` jump (`Δy=0, Δh=0, Δview_h=0` on `tower`/`wastes`) and keeping row 7–8 cleanly visible above the scrollbar.

## 4.0.3-beta.9 (2026-12-30)
- Fix clipped EndgameTab hero summary text, add reusable `_RegionCrossfadeOverlay`, and add crossfades to EndgameTab modes & RecorderTab cold-start/run switching (no release package built, appears in launcher under prerelease/test versions):
  - **Fix `hero_summary` bottom CJK clipping at `1.5×` DPI** (`src/gui/EndgameTab.py`): increased `hero_card` vertical padding (`16px`) and row spacing (`4px`), added vertical margins and `setMinimumHeight(fontMetrics().height() + 6)` on `hero_summary` (`logical_h=22 / phys=33px`, symmetric `top=6px / bot=7px` vs previous `2px`).
  - **Reusable `_RegionCrossfadeOverlay` & pixel-aligned fades** (`ok/ui/qt/kit/motion.py`): added opaque SIMD `smoothstep` region crossfade helper preserving `eff_dpr`, hiding itself during capture to avoid self-occlusion, and using half-up rounding to match Qt `qRound()`.
  - **EndgameTab 3-mode crossfade & RecorderTab cold-start/run-switch crossfade** (`src/gui/EndgameTab.py`, `src/plugins/axis_recorder/RecorderTab.py`): `深塔 ↔ 矩阵 ↔ 海墟` switches now crossfade (`260ms`) below `mode_tabs` (snapping odd logical `top_y` up to even pixels for exact `1.5×` DPR alignment: `ov_top=62`, `mean=0.1244`, `flashes=0`; passes `animate=False` to `hero_card.set_mode()` and clears on `hideEvent`); `AxisRecorderTab` defers its first `refresh(force=True)` to `340ms` (past the `320ms` page fade, resetting `_loaded` if hidden early) and fades loaded content in (`260ms`), plus `220ms` crossfade on recorded run selection (`_on_run_selected`).

## 4.0.3-beta.8 (2026-12-30)
- Fix flashing top-level combo windows on EndgameTab, add adaptive `320ms` heavy-page fade, and raise `FrameClock` cap to `165 Hz` (no release package built, appears in launcher under prerelease/test versions):
  - **Fix flashing combo pop-up windows in `EndgameTab`** (`src/gui/EndgameTab.py`): `4.0.3-beta.7` called `.show()` on newly created parentless `PickCombo`/`ComboBox` widgets before `table.setCellWidget()` reparented them, briefly opening and closing OS top-level windows when switching modes or building rows. Now calls `setCellWidget()` first and only invokes `.show()` when reusing an existing hidden cell widget (verified `TOP_LEVEL_FLASH_COUNT=0`).
  - **Adaptive heavy-page fade duration** (`ok/ui/qt/kit/motion.py`): added `PAGE_HEAVY_FADE_DURATION = 320` ms for transitions involving heavy pages (`cache_snapshot=True` or snapshot `>= 8ms`), while lightweight pages remain crisp at `260ms`.
  - **`165 Hz` `FrameClock` cap** (`ok/ui/qt/kit/spring.py`): raised `_FrameClock._sync_interval()` ceiling from `120 Hz` (`8ms`) to `165 Hz` (`6ms`) on high-refresh displays (idle remains `0%` CPU and yields while tasks run in background).

## 4.0.3-beta.7 (2026-12-30)
- Character Code split animations, viewport-only diff, EndgameTab snapshot cache + row-hiding + idle warmup (no release package built, appears in launcher under prerelease/test versions):
  - **Character Code left sliding pill + right SIMD crossfade + viewport-only diff** (`src/plugins/character_code/tab.py`): restored smooth vertical `RectSpring` pill glide (`_TeamListRowIndicator`, `150ms`) behind `team_list` dots/labels (with transparent selected QSS and filter/scroll guards); added `_CodeCrossfadeOverlay` (`220ms smoothstep` via `_CrossfadeBlender`) on `editor_frame` for team and member switches (preserving `eff_dpr`, skipping cancelled switches, coordinating with `member_tabs`); cached builtin/diff line sets (12-slot LRU), deferred uncached diff past crossfade (`280ms`, fixing `_editor_text_changed` clobbering `_defer_diff`), and switched highlighting to viewport-only `ExtraSelections` (`3,000`-line diff apply reduced to **`4.64ms`** / `37` visible blocks, cached `3,000`-line switch `96.1ms` with instant visible diff).
  - **EndgameTab opt-in snapshot cache, idle warmup, lazy excluded table, and row-hiding** (`ok/ui/qt/kit/motion.py`, `ok/ui/qt/MainWindow.py`, `src/gui/EndgameTab.py`): added dirty-aware LRU cache (`cache_snapshot=True`, max `2` heavy pages, invalidated on `theme.changed`/`resizeEvent`/`snapshot_dirty`) and idle `warm_page_snapshot()` hooked into `MainWindow._warmup_next_page()` (`FIRST_SWITCH_HIT=45.1ms` vs `154.0ms`, repeat `14.9ms`, **`10.3×` faster**); replaced `plan_table.setRowCount(0)` churn with `setRowHidden()` so `PickCombo`/`ComboBox` stay alive (`matrix -> tower` `162.94ms -> 28.18ms`, `wastes -> matrix` `15.54ms`, `wastes` repeat `78.75ms -> 23.18ms`); deferred `excluded_table` build until expanded (skips `41` rows / `164` items); moved `_deferred_replan` to `320ms` (post-crossfade); batched `_on_mode_changed()` with `setUpdatesEnabled(False)`; guarded `showEvent()` and button/status syncs using `Button._icon_source` and `not isHidden()`.

## 4.0.3-beta.6 (2026-12-30)
- Fix Windows High-DPI (`1.5×`) crossfade oversizing bug (no release package built, appears in launcher under prerelease/test versions):
  - **Fix `1.5×` oversized frame then snap-back during page/dialog crossfades** (`ok/ui/qt/kit/motion.py`, `ok/ui/qt/kit/dialogs.py`): `_CrossfadeBlender.prepare()` previously forced `setDevicePixelRatio(1.0)` on physical-resolution `QImage`s while `paintEvent()` called `painter.resetTransform()`. On real Windows HiDPI `QBackingStore`, Qt still applies the widget DPR outside the world matrix, causing crossfade frames to draw `1.5×` too large and shrink back on settle. Preserved widget `eff_dpr` on `_src_img`/`_dst_img`/`_out_img` and removed `painter.resetTransform()`. Verified pixel-exact (`max=0`) on real `windows` QPA (`DPR=1.5`) for offset `AnimatedStackedWidget`, `12px` rounded clipping, and `Dialog` open/close (~`4.44ms/frame`).

## 4.0.3-beta.5 (2026-12-30)
- Global smoothstep crossfade & SIMD-accelerated opaque `Dialog` transitions (no release package built, appears in launcher under prerelease/test versions):
  - **All stacked page switches use zero-bounce `260ms smoothstep` crossfade** (`ok/ui/qt/kit/motion.py`): updated `AnimatedStackedWidget._uses_fade()` to apply crossfades across all transitionable pages (`MainWindow.stack`, `TasksPage`, `OtherTab`, `RecorderTab`, `ToolboxTab`), preserving `skip_transition`/`WA_NativeWindow`/`graphicsEffect()`/`should_skip_motion` guards and all internal micro-interactions (`SlidingIndicator`, `TabStrip("pill")`).
  - **SIMD `cv2.addWeighted` crossfade blender (`_CrossfadeBlender`)** (`ok/ui/qt/kit/motion.py`): bypasses Qt 6's `1.5×`-DPI `setOpacity()` slowdown (`13.67ms -> 3.52ms/frame` at `1200×800@1.5×`, `30.60ms -> 7.63ms/frame` at `1920×1080@1.5×`, **4.0× faster**; graceful pure-Qt fallback when unavailable); sets `WA_OpaquePaintEvent` when unclipped while preserving `12px` antialiased rounded clipping on `ContentLayer`; adds `start_from()` for jump-free mid-flight reversals and frees all buffers on settle (`0 MB` idle).
  - **Opaque dual-frame crossfade for all `Dialog`s (incl. Team & Route Workshops)** (`ok/ui/qt/kit/dialogs.py`, `ok/ui/qt/kit/surface.py`): captures `_bg_pix` once before `show()` (filled with `sidebar` color for Mica/Acrylic safety), pre-bakes `_end_pix` (`scrim + shadow + panel`), enables `WA_OpaquePaintEvent` while masking live `self.panel` (`220ms` open / `170ms` close `smoothstep`, eliminating underlying window repaints and `1px` vertical stepping; `1200×800@1.0×` `5.60ms -> 0.43ms/frame`, `1200×800@1.5×` `15.80ms -> 3.52ms/frame`); re-captures panel on close to reflect scrolled/filtered state and cleans up buffers on close/resize/theme change. Defaults `paint_ambient_shadow(smooth=False)` (`4.3×` faster shadow blit at `1.5×` DPI, mean delta `0.087/255`).

## 4.0.3-beta.4 (2026-12-30)
- Workshop/Dialog/Popover animation speedup (4.7×) & refined enter-only Character Code crossfade (no release package built, appears in launcher under prerelease/test versions):
  - **Fix 100% ambient-shadow LRU cache thrash** (`ok/ui/qt/kit/surface.py`, `ok/ui/qt/kit/popover.py`): added `opacity: float = 1.0` to `paint_ambient_shadow()` so the baked sprite cache key stays fixed at full theme `alpha` while fading via `painter.setOpacity()` (16-frame shadow hits improved from `0/16` to `15/1`, `122.78ms -> 49.59ms`; `Popover` 10-frame hits `9/1`).
  - **Snapshot-based `Dialog` open/close & Workshop table batching** (`ok/ui/qt/kit/dialogs.py`, `src/plugins/character_code/tab.py`): replaced per-frame `self.panel.move()` on heavy dialog subtrees with one cached `QPixmap` snapshot while masking the live panel (`SPRING_MICRO` snappy close; 50-row workshop `Dialog` 16-frame cost reduced from `307.85ms / 19.24ms` per frame to `65.23ms / 4.08ms` per frame, **4.7× faster**); synced spring state on `_settle_enter()` / `_finish()`; wrapped `PolishedWorkshopDialog._update_table()` with `setUpdatesEnabled(False)`.
  - **Refined enter-only smoothstep crossfade for Character Code page** (`ok/ui/qt/kit/motion.py`): scoped `_uses_fade()` strictly to **entering** `transition_style == "fade"` pages so leaving back to other pages preserves the original slide transition; tuned duration and curve from `200ms ease-out cubic` (too abrupt at `78.4%` by `80ms`) to symmetric `260ms smoothstep` (`3t² − 2t³`, `50%` at `130ms`). All internal `CharacterCodeTab` animations remain intact.

## 4.0.3-beta.3 (2026-12-30)
- Prerelease/beta update-detection fix (no release package built, appears in launcher under prerelease/test versions):
  - **Fix prerelease version comparison** (`pyappify/versions.py`): `is_greater_version()` now uses `version_tag_key()` first (`alpha < beta < rc < release` and numeric suffixes), fixing `ValueError` on `4.0.3-beta.2` vs `4.0.3-beta.1` that caused test versions to appear equal ("no updates available", update button disabled); falls back to plain numeric comparison for non-tag formats.
  - **Resilient `UpdateCard` & startup comparison + auto-recheck** (`ok/ui/qt/about/UpdateCard.py`, `ok/ui/qt/util/pyappify_startup.py`): `_compare_versions()` and `_is_greater_version()` now prefer built-in `ok.util.version.compare_versions()` (falling back to `pyappify.is_greater_version`), so prerelease upgrades and post-restart "updated" notices work even under legacy launcher modules; toggling "Check Test Version" while the page is visible immediately refreshes the version list.

## 4.0.3-beta.2 (2026-12-30)
- Floating map overlay OpenCV crash fix & zero-bounce crossfade for Character Code page (no release package built, appears in launcher under prerelease/test versions):
  - **Floating map overlay startup crash fix** (`src/mapoverlay/look.py`): guarded missing `cv2.calcOpticalFlowPyrLK` and `cv2.OPTFLOW_USE_INITIAL_FLOW` under bundled `ok-opencv-minimal 5.1.0` (`HAS_OPTFLOW` flag). Fixes immediate `AttributeError` crash on startup (4× restart loop); map overlay, 8 preloaded routes, route workshop, and `Alt+J` all work normally, while the experimental default-off in-game cursor degrades cleanly to yaw-only (`sure=False`) without pitch optical flow.
  - **Character Code page zero-bounce crossfade** (`ok/ui/qt/kit/motion.py`, `src/plugins/character_code/tab.py`): replaced the `14px` vertical spring slide on `CharacterCodeTab` (`transition_style = "fade"`) with a monotonic `200ms` `ease-out cubic` opaque dual-`QPixmap` crossfade driven by the shared `frame_clock` (zero bounce, zero overshoot, zero black flash, zero `QGraphicsOpacityEffect`, zero mid-flight reflow/repaint, interruptible via `capture_current()`). Other pages keep the existing slide transition.

## 4.0.3-beta.1 (2026-12-30)
- Dual-upstream sync beta (`okww v4.0.2 → v4.0.3`, `ok-script 3.0.35 → 3.0.37`, `coco-ww v4.0.11 → v4.0.15`) + local P1/P2/P3 log fixes (no release package built, appears in launcher under prerelease/test versions):
  - **`ok-script 3.0.35 → 3.0.37` (3-way delta across 12 `ok/` files)**: WGC silent-session reopen & SDR HDR-fallback skip (`#170`); decoupled ADB refresh & `request_close_captured_window()` (`#174`); explicit exit code on one-time task errors (`#177`); child-session agent retry on connected desktop & `AGENT_TIMEOUT_SECONDS=300` (`#178`, keeping Apple-design `child_session_tab`); browser pointer-lock mode & stepped moves (`#159`, keeping WebRTC backoff & `back()` `down_time=0.08`); `editor_factory` / `on_form_ready()` hooks (`#168`, keeping `optionChip`/`keycapEdit`).
  - **`okww v4.0.2 → v4.0.3` (75 new files + 14 updated + additive `coco_annotations.json` + 5-locale `i18n`)**: fixes for `GardenTask` weekly points vs 6000 cap, `CultivationTask` clipped 5th reward & `game_lang`, `DailyTask` `game_lang`, `BaseWWTask` F2 field/weekly boss targeting (keeping `_find_best_feature`), `TacetTask` `[1, 4, 5, 5, 7]` index offset (keeping tab retry), `ChangeEchoTask` dark-pixel radio check, and `EnhanceEchoTask` preserving shared `screenshots/`; adds `MainQuestTask` + 22 `quest_*.py`, `boss_picker.py` / `TargetEditor.py` (portrait selection, restart persistence `#1998`, Fenrico pickup), `guide_targets.py` / `GuideTargetPicker.py` (multi-nest & single Tacet selection), `standard_fusion.py`, `cloud_restart.py` (default `0`), and `Mouse Lock Mode` (`cloud_compat.py` keeps `2560x1440`).
  - **`coco-ww v4.0.11 → v4.0.15` (110 new files + 9 updated)**: S3 Whimpering/Matrix adaptation (`formation.py` preserves two-stage fast filter + adds `rank_circle`/`Baizhi.png`/`card_boosted`/`buff_tab`, `matrix_affixes.py`, `matrix_model.py`, `MatrixTask.py` preserves `build_overrides_with_fallback`/`walk_to_marker`/`load_chars`, `TowerTask.py` / `WastesTask.py` add `check_screen`/`in_arena`/anti-rechallenge guard), 4C realm restart (`FarmEchoTask.py` uses `self._boss_profile()`), floating map overlay + route workshop + experimental cursor (`src/mapoverlay/*`, `assets/map_overlay/*`, `src/gui/Map*.py`, `OtherTab.py`, `globals.py`, `.gitignore`; adapted `src/mapoverlay/mouse.py` import to `src.plugins.axis_recorder`), `_drop_wheel_filter()` teardown (`ok/ui/qt/kit/inputs.py`), and resolution `hint` (`ok/core/start_controller.py`).
  - **Local P1/P2/P3 log fixes**: `TowerTask.open_book_periodic()` exits realm (`in_realm()`) before pressing `F2` and aligns cloud no-`Alt` / `0.08s` flow; `BaseCombatTask` throttles `is_con_full` overflow warnings (`5.0s`, keeping area-based `count_rings`); `matrix_cards.py` parses `海维夏` affix (`unknown=()`); fixed `zh_CN` typo `按键设置是否正确!` in `ok.po`/`ok.mo`.

## v4.0.2 (2026-12-30)
- Formal release consolidating `4.0.2-beta.1` with workshop crash protection, dead-teammate switch recovery, and built-in Mornye robustness fixes (triggers GitHub Actions CI portable package build):
  - **Character Code Workshop crash fix** (`src/gui/CharacterCodeTab.py`): restored missing `import threading`, fixing the `NameError` crash in `_open_workshop()` (which also left `workshop_button` stuck disabled until restart) and `_import_workshop_code()`.
  - **Dead-teammate switch recovery** (`src/task/BaseCombatTask.py`): added `_is_char_portrait_dead()` using the inner face crop (`25%–75% × 28%–72%`) of `box_char_{i+1}` (`mean_chroma < 4.0 and p90 < 6.0`; calibrated across 24 real 2K/1080p slots with zero false positives). In `switch_next_char()`, if the target stays unswitched for `>= 2.0s` and reads monochrome gray for 2 consecutive frames, automatically excludes it for that switch and falls back to the next living teammate (or stays on the current character if solo alive) instead of timing out with `failed switch chars`; also added the missing `10s` timeout guard inside `if switch_to.wait_switch():`.
  - **Built-in Mornye fill-loop liberation priority** (`src/char/Mornye.py`): added `self.check_combat()` and `self.click_liberation()` priority inside the 2s aerial concerto fill loop after heavy attack, skipping `click_echo()` if airborne knockback (`detect_elbow_strike()`) occurred or concerto already filled.
  - **Consolidated from `4.0.2-beta.1`**: `BrowserInteraction.back()` `80ms` `ESC` hold for WebRTC cloud games, Terminal menu close-`X` fallback (`(0.942, 0.058)`, max `2` clicks), browser `mode=browser` HUD diagnostics, cloud-safe `openF2Book()` via `_open_book_from_terminal()` (no `Alt+Click`), `wait_book()` `0.3 -> 0.5` threshold, `_find_best_feature()` eliminating multi-alias `too many 2` warning spam, `TacetTask` `gray_book_boss` tab-click retry (fallback `(0.04, 0.297)`), and clearer `use_stamina()` remaining-stamina logging.

## 4.0.2-beta.1 (2026-12-30)
- Cloud-game `ESC` / `F2` / Tacet-tab reliability & warning-spam fix beta (no release package built, appears in launcher under prerelease/test versions):
  - **Longer browser `ESC` press** (`ok/device/interaction_methods/browser.py`): overrode `BrowserInteraction.back()` to hold `esc` for `80ms` (`down_time=0.08`) instead of `20ms` so WebRTC cloud-game frame boundaries do not swallow `ESC` presses (combat keys remain `20ms`).
  - **Terminal menu close-button fallback & browser diagnostics** (`src/task/BaseWWTask.py`): added `_has_esc_menu_close_button()` and `ESC_MENU_CLOSE_POS = (0.942, 0.058)` (capped at `2` clicks) in `is_main()` so when `ESC` fails to close an open Terminal menu (`esc_setting >= 0.75`), it clicks the top-right `X` cleanly instead of stalling or timing out `claim_mail()`; updated `_diagnose_main_hud()` to log `mode=browser browser_hwnd=<hwnd>` on cloud runs; clarified `use_stamina()` remaining-stamina log (`current={current}, total={total}`).
  - **Cloud-safe `openF2Book()` & `wait_book()` floor** (`src/task/BaseWWTask.py`): holds `book_key` for `80ms` on browser with reactive `wait_until(not in_team_and_world)`, replaces browser `Alt+Click` (which could leave the `Alt` overlay stuck and fail to open the guidebook) with `_open_book_from_terminal()` (`ESC` → OCR `索拉指南`/localized title → click icon above label), aligns PC `Alt+Click` timing (`0.15s`/`0.1s`) and coordinate `(0.7745, 0.0471)`, and raises `wait_book()` `threshold` from `0.3` to `0.5` (blocking `0.31` false hits while keeping real `0.70+` matches).
  - **Eliminate multi-alias `too many 2` warning spam** (`src/task/BaseWWTask.py`): added `_find_best_feature()` and switched `click_dialog_right_button()`, `click_dialog_left_button()`, `click_skip_dialog_confirm()`, and `click_on_book_target()` away from `find_one()` on multi-alias candidate lists (keeping single-feature duplicate warnings intact).
  - **Tacet Suppression tab-click retry** (`src/task/TacetTask.py`): added a fast `get_stamina(time_out=2.5, screenshot_on_fail=False)` probe after `openF2Book("gray_book_boss")`; if stamina is missing (dropped click during fade-in), re-clicks `gray_book_boss` (fallback `(0.04, 0.297)` instead of stale `(0.04, 0.4)`) before running the full `10s` stamina read.

## v4.0.1 (2026-12-29)
- Formal release consolidating `4.0.1-beta.1`–`4.0.1-beta.3` and a 3-batch full behavior-code audit fix across **31 source files** (triggers GitHub Actions CI portable package build):
  - **Core task execution & cancellation safety** (`ok/task/task.py`, `ok/task/TaskExecutor.py`, `src/task/BaseWWTask.py`, `src/task/BaseCombatTask.py`, `src/combat/CombatCheck.py`, `src/combat/AxisWatch.py`):
    - Released held keys/mouse buttons **before** `reset_scene(check_enabled=False)` so `finally:` cleanup runs reliably when stopping tasks; replaced `sys.exit(0)` in `.frame`/`.sleep()` with `FinishedException()`, fixed inverted pause-resume timing (`time.time() - self.pause_start`), guarded `sleep(<=0)` / `wait_condition()` timeouts, and propagated `TaskDisabledException`/`FinishedException` consistently across helpers.
    - Wrapped movement/menu holds (`do_walk_to_box`, `walk_to_yolo_echo`, `send_key_and_wait_f`, `run_until`, `_navigate_based_on_angle`, `open_esc_menu`, `openF2Book`) in `try...finally` (fixing `do_walk_to_box` releasing `right` instead of `Dodge Key` and resetting `running = False`); hardened monthly-card check (reentrancy guard, `next_day=True` upfront, `super().sleep()`, `hasattr(self, 'in_combat')`, `hour % 24`), `in_realm()`/`in_world()` checks, `ensure_main()` (`_update_seen` cap of 3, bypassing cloud `BackBrake` when closing Pause menu, honoring `esc=False`), `BaseCombatTask` (`in_liberation` `finally` reset, `combat_end()`/`do_reset_to_false()` state cleanup, `char is None` guard), `CombatCheck` bear-echo double-ESC gating, and `AxisWatch` daemon loop resilience.
  - **Daily, farming & echo loop fixes** (`src/task/SkipBaseTask.py`, `ChangeEchoTask.py`, `RedeemCodeTask.py`, `GardenTask.py`, `TacetTask.py`, `DomainTask.py`, `DailyTask.py`, `EnhanceEchoTask.py`, `MergeEchoTask.py`, `FiveToOneTask.py`, `FarmEchoTask.py`, `FarmMapTask.py`):
    - Added bounded retries/timeouts to `try_click_skip()` (5 clicks / 2.5s), `GardenTask` (1800s / 120 idle ticks / 10 restarts + fixed `is_garden_done()` & `not_interested[-1]` guard), `TacetTask` missing-claim `esc_cancel()` (3 retries), `EnhanceEchoTask` tune dialog (10 retries + safe keep when fewer values parsed), `MergeEchoTask`/`FiveToOneTask` loops (200 / 100 + dialog OCR check + `after_sleep`), and `FarmMapTask`/`FarmEchoTask` pickup/stuck recovery (`sort_stars()` assignment, `CharDeadException` propagation, `TaskDisabledException` re-raise, `try...finally` walk cleanup, removed Lady of the Sea blind `ESC`).
    - Fixed `ChangeEchoTask` missing `'失败声骸数量'` `TypeError`, unified `TacetTask`/`DomainTask` stamina guards, removed stale `DailyTask` `nightmare_task.ensure_main` monkey-patch, and repaired `RedeemCodeTask` (`ctrl+a` `try...finally`, `input_text`, narrowed OCR box, save only `success`, delegate `claim_mail()`).
  - **Endgame, multi-account, triggers & character fixes** (`src/task/TowerTask.py`, `MatrixTask.py`, `WastesTask.py`, `MultiAccountDailyTask.py`, `AutoCombatTask.py`, `MouseResetTask.py`, `src/char/{BaseChar,Zani,Carlotta,Changli,Augusta,Phoebe,ShoreKeeper}.py`):
    - Imported/propagated `TaskDisabledException` in `TowerTask`/`MatrixTask`/`AutoCombatTask`, added `load_chars()` after `TeamChangedException`, fixed `MatrixTask` wrong-sub result exit / `on_result_page()` / `read_boosts_once()` stop behavior, `WastesTask` `DESTRUCTIVE_TEXT` & safe `keep_new_record()` default, `MultiAccountDailyTask` logout state & ComboBox failure abort, and `MouseResetTask` `enabled` re-check + `4Hz` idle polling.
    - Fixed stuck inputs, dead branches, and unbounded loops in `BaseChar`, `Zani` (`click_liber2` 10s cap & `finally`), `Carlotta` (3s caps, `w` release, `== -> =`), `Changli`/`Augusta` (`finally` resets), `Phoebe` (5s caps, `finally`, FFT `frequncy`, `<=`), and `ShoreKeeper` (`click_resonance()[0]`).
  - **Consolidated from `4.0.1-beta.1`–`4.0.1-beta.3`**: `ensure_main()` Pause-menu toggle guard, `64×36` `A ↔ B` ping-pong/frozen/`12`-ESC guards, and `_diagnose_main_hud()` diagnostics/screenshot; optional persisted "Don't show again" on the 15-second plugin risk warning (`skip_import_warning`); per-host GitHub proxy/direct routing cache (`_prefer_direct_by_host`) with `github.com` web Releases (`expanded_assets`) fallback and `PluginTab` error logging.

## 4.0.1-beta.3 (2026-12-29)
- GitHub plugin release-page fallback & per-host routing beta (no release package built, appears in launcher under prerelease/test versions):
  - **Per-host proxy/direct route cache** (`ok/core/plugins.py`): replaced global `_prefer_direct` with `_prefer_direct_by_host` so `api.github.com` and `github.com` independently remember their working route on split-proxy networks.
  - **`github.com` web releases fallback** (`ok/core/plugins.py`): added `_github_release_assets_via_web()` using `releases/latest` (`allow_redirects=False`) → `releases/expanded_assets/<tag>` (with prerelease `/releases` HTML fallback and case-insensitive link matching) whenever `api.github.com` hits shared-proxy `403` rate limits or direct timeouts.
  - **Tighter timeouts & cleaner retries** (`ok/core/plugins.py`): set API timeout to `(6, 12)` and web timeout to `(6, 15)` (download stays `(10, 30)`), added one transient retry for single TCP resets (`10054`), and skipped redundant extra retries on `HTTPError` (`403`). Verified live end-to-end download & manifest inspection of `Ryshcyn/ok-cube-duel` `1.2.5`.

## 4.0.1-beta.2 (2026-12-29)
- Plugin install UX & GitHub download reliability beta (no release package built, appears in launcher under prerelease/test versions):
  - **Optional "Don't show again" on the 15-second plugin warning** (`ok/ui/qt/common/config.py`, `ok/ui/qt/widget/ImportWarningDialog.py`, `ok/ui/qt/plugins/PluginTab.py`, `ok/ui/qt/tasks/EditTaskTab.py`): added persisted `skip_import_warning` (default `false`) in `configs/ui_config.json`, an opt-in localized checkbox (`不再提示` / `今後表示しない` / `다시 표시하지 않음` / `No volver a mostrar` / `Don't show again`, persisted only when checked and confirmed after the 15s countdown), and unified `ImportWarningDialog.confirm_import()` across ZIP, GitHub, plugin update, and `.okscript` import flows.
  - **GitHub plugin proxy/direct fallback & error logging** (`ok/core/plugins.py`, `ok/ui/qt/plugins/PluginTab.py`): added `User-Agent: ok-ww` and `_request_with_fallback()` across `github_release_assets()` and `download_plugin()` to retry automatically between system proxy and direct routes on `ConnectionError` (including `10054` resets), `Timeout`, `SSLError`, `ChunkedEncodingError`, and HTTP `403`/`429`/`5xx`, caching the working route (`_prefer_direct`) for the session while failing fast on `404`/`401` and keeping explicit `session` callers unchanged; logged plugin operation failures in `PluginTab._job_finished()`.

## 4.0.1-beta.1 (2026-12-29)
- `ensure_main()` infinite `ESC`-loop protection & HUD diagnostics beta (no release package built, appears in launcher under prerelease/test versions):
  - **Pause-menu toggle guard** (`src/task/BaseWWTask.py`): checks `Labels.esc_setting` (`threshold=0.75`, `variance=0.006`) before and after pressing `ESC`. When `ESC` opens the Pause menu from the 3D world (`was_esc_menu=False -> True`), immediately closes it cleanly and re-checks `in_team_and_world()`. Transient lag recovers on the first bounce; two consecutive bounces close the menu cleanly back to the world, emit full HUD diagnostics, save a diagnostic screenshot, and raise `CannotFindException` instead of spamming up to `LOGIN_TIMEOUT` (600s / 300 `ESC` presses). Starting inside an already-open Pause menu closes normally without false abort.
  - **Dual-screen `A ↔ B` ping-pong & frozen/cap guards** (`src/task/BaseWWTask.py`): tracks `64×36` grayscale frame signatures before each `ESC` to abort `A → B → A → B` loops (e.g., Endgame Matrix `PAGE_HUB` ↔ exit confirm dialog) before the 4th `ESC`, pauses `ESC` on frozen screens after `4` unchanged presses (`MAIN_SAME_SCREEN_LIMIT = 4`), caps blind `ESC` presses at `12` (`MAIN_MAX_ESC_COUNT = 12`) without duplicate warnings, ignores throttled cloud `BackBrake` returns (`False`), and resets counters on login/monthly-card/disconnect/continue progress.
  - **Diagnostic logging & single screenshot** (`src/task/BaseWWTask.py`): `_diagnose_main_hud()` logs frame size, `hwnd_visible`, window/client geometry, best match score / `(dx, dy)` offset / scale for `char_1_text`, `char_2_text`, `char_3_text`, `esc_setting`, and `world_earth_icon` within `±2%` ROI (plus OCR snippet on loop/pause), and saves `ensure_main_hud_miss` at most once per `ensure_main()` call.

## v3.9.49 (2026-12-28)
- Formal release consolidating `3.9.49-beta.1`, `3.9.49-beta.2`, table header restoration, and light-mode top-border fixes (triggers CI portable package build):
  - **Table header preservation & narrow-window fit** (`ok/ui/qt/kit/table.py`, `src/gui/EndgameTab.py`):
    - Fixed `style_item_view()` losing per-column `sectionResizeMode`, `sectionSize`, hidden flags, and header options when swapping in `_TableHeader` — restoring full-width stretched layout on `EndgameTab.plan_table`, `EndgameTab.excluded_table`, and `AxisRecorderTab.{table, lap_table, compare_table}`.
    - Adjusted `PICK_COMBO_CHARS` (`28 -> 16`) so `EndgameTab.plan_table` fits with zero horizontal scrollbar even at the default `1200×800` window (`vp=870`, `[156, 145, 278, 0, 185, 106]`, `hbar_max=0`; `vp=1070`, `HINT_COLUMN=306`, `hbar_max=0`).
  - **Light-mode top-border fix** (`ok/ui/qt/kit/qss.py`, `src/plugins/character_code/tab.py`):
    - Mapped light-mode `card_specular` / `spec_line` to `tokens["border"]` and `button_specular` / `float_specular` to `tokens["border_strong"]` so opaque white specular highlights no longer erase the top stroke of `Button`, `Card`, `Popover`, `Toast`, `DialogPanel`, `RunBar`, and portrait frames (dark mode keeps its subtle specular top rim).
  - **PC borderless 2K (`2560×1440`) & exit teardown fix (from `3.9.49-beta.1`)**: `get_window_frame_size()` / `hide_title_bar()` / lossless `show_title_bar()` with automatic borderless fallback when an explicit target resolution (e.g. `2560x1440` or `--resize`) only overflows due to windowed borders; removed global `QApplication` event filters on `destroyed`/`aboutToQuit` to eliminate shutdown `eventFilter` `RuntimeError` spam.
  - **Zero-black-flash UI smoothness & deep performance overhaul (from `3.9.49-beta.2`)**: transparent-safe `QPixmap` snapshot slides in `AnimatedStackedWidget` (`0.80–0.86 ms/frame` at `1.5×` DPI, `5.3×–8.4×` faster, `diff=0.00%`, `flash=(0/0)` across 21 combinations), single lazy `_TouchScrollEventHub` (`0` global calls for desktop mouse), `LazyPage` single-slide & idle warmup, clipped Mica `paintEvent`, `NavItem` icon caching, and deferred `EndgameTab` replan / diff cell updates.

## 3.9.49-beta.2 (2026-12-28)
- Zero-black-flash page-transition smoothness & deep UI performance beta (no release package built, appears in launcher under prerelease/test versions):
  - **Snapshot-backed page transitions** (`ok/ui/qt/kit/motion.py`): upgraded `AnimatedStackedWidget` to slide a single transparent-safe `QPixmap` snapshot (reusing `CollapsiblePane`'s `has_own_bg` / `DrawChildren` rule with top-left `ContentLayer` rounded clipping) while masking the live page (`setMask(QRegion(-1, -1, 1, 1))`, zero spurious `hideEvent`/`showEvent`, zero child repaints, guarded against mid-setup `resizeEvent`), boosting slide frame speed at `1.5×` DPI to **`0.80–0.86 ms/frame`** (`5.3×–8.4×` faster: `HeavyScroll` `4.58 -> 0.86 ms/f`, `EndgameTab` `6.87 -> 0.82 ms/f`, `AxisRecorderTab` `6.08 -> 0.80 ms/f`). Verified `0.00%` diff and `(0/0)` flash pixels across 21 page/theme/backdrop combinations (`light/none`, `light/acrylic`, `dark/acrylic`).
  - **Single lazy global touch-scroll hub** (`ok/ui/qt/util/touch_scroll.py`): replaced per-tab `QApplication` event filters with one lazily-installed `_TouchScrollEventHub` (armed only while a `QScroller` is actively dragging/scrolling, automatically uninstalled when idle/destroyed/quitting) plus `O(1)` event-type prefiltering — reducing desktop mouse global `eventFilter` calls to **literally `0`** (`EndgameTab.show()` `36,195 -> 3,237` calls, `0.043s -> 0.012s`).
  - **`LazyPage` single-slide & idle pre-warming** (`ok/ui/qt/MainWindow.py`): eliminated the blank-slide → freeze → second-slide sequence on first visit to `SettingsPage`/`GlobalConfigTab`/`TemplateTab` (builds on next tick with cancellation if navigated away) and added idle-only warmup (`1.5s` post-startup, `800ms` spacing, skipped while running tasks or starting the game).
  - **Backdrop clipping, icon caching & `EndgameTab` polish** (`ok/ui/qt/kit/window.py`, `ok/ui/qt/kit/navigation.py`, `src/gui/EndgameTab.py`): clipped `KitWindow.paintEvent()` to `event.region() ∩ _mica_region()` (skipping `~78%` occluded `ContentLayer` interior), cached `NavItem` icon pixmaps per `(selected, dpr)`, deferred `wastes_cache`/`tower_cache` `_replan()` past the `160ms` slide, and skipped redundant `QTableWidgetItem` writes in `_show_plan()`.

## 3.9.49-beta.1 (2026-12-28)
- PC borderless 2K (`2560×1440`) auto-resize adaptation and shutdown `eventFilter` recursion fix beta (no release package built, appears in launcher under prerelease/test versions):
  - **PC 2K borderless fallback** (`ok/util/win32_window.py`, `ok/util/window.py`, `ok/device/capture_methods/hwnd_window.py`, `ok/core/start_controller.py`, `ok/util/GlobalConfig.py`, `i18n/zh_{CN,TW}`):
    - Added `get_window_frame_size()` (estimates DPI-scaled borders via `AdjustWindowRectExForDpi` without flashing the title bar) and `hide_title_bar()` (saves original `style`/`exstyle`, strips frame/caption/maximize flags, sets `WS_POPUP` safely via signed 32-bit `_to_signed_long()` to avoid `pywin32` `OverflowError`); upgraded `show_title_bar()` to restore saved styles losslessly.
    - Updated `HwndWindow.try_resize_to(..., borderless_sizes=None)` so an explicit target resolution (such as `Auto Resize Resolution = 2560x1440` or `--resize`) automatically switches to centered **borderless** mode when windowed borders exceed the screen (e.g. `2582×1496` on `2560×1600` or `2560×1440` monitors), while falling back cleanly to the next fitting windowed size if rejected and preserving default `Auto` windowed behavior.
    - Updated `Auto Resize Resolution` description and `zh_CN`/`zh_TW` `.po`/`.mo` translations (`70/70`).
  - **Shutdown `eventFilter` recursion fix** (`ok/ui/qt/util/touch_scroll.py`, `ok/ui/qt/tasks/mouse_buttons.py`):
    - Removed global `QApplication` event filters on `destroyed` / `aboutToQuit`, guarded against `QApplication.closingDown()` and duplicate filter installation, and returned `False` directly in `GlobalMouseButtonFilter.eventFilter` instead of invoking `super().eventFilter()` during teardown — eliminating the chained `RuntimeError: Error calling Python override of QObject::eventFilter()` spam on exit.

## v3.9.48 (2026-12-27)
- Formal release consolidating `3.9.47-beta.1` through `3.9.48-beta.6`, **2560×1440 (2K)** resolution support, and Apple-design polish across the new Gacha / Other pages (triggers CI portable package build):
  - **2560×1440 (2K) support & resolution fixes**:
    - Added `'2560x1440'` to **Cloud Game → Screen Resolution** (`config.py`, `src/cloud_compat.py`), added linked **`Auto Resize Resolution`** dropdown (`Auto`, `2560x1440`, `1920x1080`, `1600x900`, `1280x720`) under **Basic Options → Game** (`ok/util/GlobalConfig.py`, `ok/core/start_controller.py`, `ok/device/capture_methods/hwnd_window.py`, `zh_CN`/`zh_TW` i18n), and added `'2K 2560×1440'` preset to Axis Recorder (`src/plugins/axis_recorder/media.py`). Note: windowed 2K requires a monitor larger than `2560×1440` (otherwise safely falls back to the largest fitting 16:9 size with clear logging).
    - Fixed cross-resolution concerto area mismatch in `src/task/BaseCombatTask.py` via `_con_full_size_meta` / `_con_full_size_by_res` (preserves 100% area-based `count_rings`; prevents false 99% full concerto when switching `1080p ↔ 2K`).
  - **New "其他 → 抽卡记录" Apple-design polish** (`src/gui/{OtherTab,GachaPanel,GachaForecast,GachaManual}.py`):
    - `OtherTab`: dynamic theme-aware icon name (`'grid'`) and `AnimatedStackedWidget` section container.
    - `GachaPanel`: spring-animated `Bar` (`SPRING_FLUID`), tactile `PoolButton` (hover/press/selection springs, keyboard-only focus ring, `RoundCap` arc, `11px` caption), single-row header layout (`889px` verified, zero wrap/clip), `setParent(None)` before `deleteLater()`, and OpenType `tnum` tabular numerals throughout.
    - `GachaForecast`: `tnum` + optical negative tracking on display digits, WCAG AA `readable_text_accent()` (`4.91:1` Light / `5.58:1` Dark on `surface`), Apple-Stocks vertical fade fill under `OddsCurve`, and improved weapon bar contrast in `StepBars`.
    - `GachaManual`: bounded `260px` smooth-scroll `QScrollArea` (20+ rows keep panel at `668×504`), `setParent(None)` detachment, themed completer popup border/radius, and `tnum` figures.
  - **Dual-upstream sync (from `3.9.48-beta.6`)**: `okww v4.0.1 -> v4.0.2` (except `#1971` `measure_con_arc`), selective `ok-script 3.0.34 -> 3.0.35` (including `ContentLayer.hasHeightForWidth() -> False`), `coco-ww v2.0.10 -> main` preview (`keybar` background/z-order/`_in_team` fix, `src/gacha/*`, `EndgameTab` theme-aware `issue_icon`, `RecorderTab` chip spacing; gold `#F2C14E` theme overwrite skipped), and 2 missing workshop i18n keys (`70/70`).
  - **Apple-design UI & motion overhaul (from `3.9.47-beta.1` – `3.9.48-beta.5`)**: physics spring engine (`spring.py`), idle-stopping `FrameClock`, glass/shadow surfaces (`surface.py`), unified single `52px` top bar & Dynamic Run Island, original `FONT_FAMILY` + `600/700` weights, soft recessed `Switch`, WCAG AA contrast calibration, keyboard focus rings/navigation, popover overlap & `CollapsiblePane` black-flash fixes, `ConnectionPopover` full height preserved, async workshop/toolbox I/O, responsive `FlowLayout`/`QSplitter` upgrades, and `shiboken6.isValid()` theme guards.

## 3.9.48-beta.6 (2026-12-27)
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

## 3.9.48-beta.5 (2026-12-27)
- Comprehensive 4-batch Apple-design audit, bug fixes, WCAG AA contrast calibration, keyboard focus/navigation, and responsive layout beta across 42 files (no release package built; appears in launcher under prerelease/test versions):
  - **Batch 1 — Core bugs, background idle fixes & safety guards**: `CollapsiblePane` reuses live snapshots and blends velocity on mid-expand reversal; `Toast` gains spring rebound, flick-to-dismiss animation, and timer recovery on release outside; `StatusDot`/`ProgressRing` detach cleanly from `frame_clock` when minimized/inactive; `Switch` fixes pixel-space momentum projection, preserves subtle bounce, isolates per-instance focus state, and insets focus ring; `UiConfig` decouples `motion_changed` from `theme_changed` (no QSS rebuild or grab crossfade on motion toggle); `MainWindow` supports negative multi-monitor coordinates; `child_session_tab` fixes `settings_pane.set_expanded(True)` and contradictory `enabled` status copy; `RecorderTab` syncs `whole_label` width in all-lanes mode (fixing 148px offset), guards `Space`/`Home`/`End` while typing, animates symmetric drawer closing, refreshes theme-bound colors, and marks clear-exports `danger=True`; `EndgameTab` tracks `excluded_pane.is_expanded()`, recolors `plan_table` on theme switch, caches `special_icon()` per theme color, and uses dark text on bright rover badges; `CharacterCodeTab` removes ignored modal prompt from `hideEvent`, adds 14 missing `dialog.deleteLater()` calls, marks delete/reset `danger=True`, and refreshes diff highlights on theme switch; `character_code/tab.py` syncs dialog text boxes with `theme.changed`, clamps workshop dialog height for `<520px` screens, adds `deleteLater()`, and confirms preset deletion; `MultiAccountConfigTab` confirms account deletion (`danger=True`); `backup.py` replaces hardcoded local default path with `~/Documents/okww_character_code_backup` and catches `OSError`; hardened `None`/zero-size/alpha/escaping guards across `cards.py`, `inputs.py`, `Card.py`, `icons.py`, `config_editors.py`, `TemplateFactory.py`, `EditTaskTab.py`, and `dialogs.py` (`parent=None`).
  - **Batch 2 — WCAG AA contrast, keyboard accessibility & shell craft**: calibrated `text_tertiary`, light `success`/`warning`, dark primary button fills (`readable_accent(..., 4.5)`), dark close hover (`#DC2626`), and `RecorderTab` semantic colors (`>= 4.5:1`); added keyboard focus rings, arrow navigation, `accessibleName`, and `tnum` tabular numerals across `buttons.py`, `options.py`, `tabs.py`, `inputs.py`, `feedback.py`, `qss.py`, and `ImportWarningDialog.py` (timer starts in `open()`); added popover auto-flip, resize tracking, and deactivation dismissal (`popover.py`); made `Dialog` focus Cancel on `danger=True`, restore prior focus, and reverse mid-close; made `smooth_scroll.py` honor `reduced_motion` and flush opposite-direction inertia; linked `table.py` scrollbars to `theme.changed` + `install_scroll_edge`; made `MessageWindow` adaptive/scrollable; updated `MainWindow` top bar page title; aligned `RunBar` capsules (`30px` concentric height), dynamic sidebar width & elision, and `tone` property; upgraded `ConnectionPopover` hints/status semantics (keeping full height without `QScrollArea`); gave `LogPage` a 2-row responsive toolbar, `Ctrl+F`/`Esc`, and clickable `WARN`/`ERROR` pills.
  - **Batch 3 — Async I/O, responsive layouts & semantic states**: moved `CharacterCodeTab` workshop index/download to background threads + Qt signals; stopped `child_session_tab` 700ms COM audio polling while disconnected; switched `EndgameTab` plan/wastes bars to `FlowLayout`; added `QSplitter`, keyboard tree focus, and red `stop` recording button in `EditTaskTab`; added 2-row header and search-empty state in `TemplateTab`; stacked `tasks_page` detail header cleanly; added `QSplitter`, wrapped hints, and elided filenames in `MarkUpWindow`; prevented collapsing `RecorderTab` `NowPanel` and added `Ctrl+F`/`Home`/`End`.
  - **Batch 4 — Consistency & teardown guards**: moved inline error colors and `QSplitter::handle` rules to `tone`/`qss.py`, added `tabular=True` (`AboutTab`, `ScheduleTaskTab`, `character_code/tab.py`) and `Ctrl+S`, and guarded dynamic `theme.changed` icon refreshes with `shiboken6.isValid()`.

## 3.9.48-beta.4 (2026-12-26)
- Popover overlap, snapshot black flash, and `ConnectionPopover` regression fix beta across 5 files (no release package built; appears in launcher under prerelease/test versions):
  - **`AxisPicker` / `TeamPicker` footer overlap fix** (`src/gui/EndgameTab.py`, `ok/ui/qt/kit/popover.py`): detach and hide cleared filter chips/heads/roster previews before `deleteLater()`, call `.show()` immediately on newly created chips and avatar buttons, recursively `ensurePolished()` + `invalidate()` + `activate()` nested layouts in `Popover._activate_subtree()`, and make the picker list elastic (`stretch=1`, `min/max height`) so footer hints can never overlap list rows across all tested window heights (`540/720/900`).
  - **`CollapsiblePane` snapshot black flash fix** (`ok/ui/qt/kit/motion.py`): replace `self._content.grab()` (which leaked OS dark `QPalette.Window` `#1e1e1e` onto transparent containers like `EndgameTab.roster_body` and `ChildSessionTab.settings_group`) with a DPR-aware transparent `QPixmap` + `render(..., flags)` using `DrawChildren` only for transparent containers and `DrawWindowBackground | DrawChildren` for styled frames/scroll areas.
  - **`ConnectionPopover` restored** (`ok/ui/qt/shell/connection.py`): reverted the `QScrollArea` wrapper added in `3.9.48-beta.3` back to the full-height `3.9.48-beta.2` layout (`520×624`).
  - **`OptionGroup` live update hardening** (`ok/ui/qt/kit/options.py`): hide/detach removed `OptionCard`s and `.show()` newly created cards immediately so visible popovers measure accurate heights on refresh.

## 3.9.48-beta.3 (2026-12-26)
- Font revert & 4-batch UI motion, responsiveness, and bug-fix beta across 33 files (no release package built; appears in launcher under prerelease/test versions):
  - **Font revert**: restored the original `FONT_FAMILY` (`Segoe UI Variable Text`, `Segoe UI`, `Microsoft YaHei UI`, `PingFang SC`) and `600/700` weights across `theme.py`, `qss.py`, `EndgameTab.py`, `RecorderTab.py`, and `character_code/tab.py`, while preserving the redesigned soft recessed `Switch` (`18px / PAD 3px`) and `RecorderTab` `_minimap_box()` fade-out crash fix.
  - **Batch 1 — Shared clock, freezes & bugs**: `spring.py` adapts `frame_clock` interval to the active window's screen refresh rate; `feedback.py` migrates `StatusDot` and `ProgressRing` onto `frame_clock` (auto-pauses when minimized/inactive/reduced motion); `smooth_scroll.py` merges wheel interpolation onto `frame_clock`; `inputs.py` migrates `ComboBox` popup slide to `Spring(SPRING_SNAPPY)` honoring `should_skip_motion()`; `dialogs.py` adds symmetric exit spring + modal `Tab`/`Shift+Tab` focus trap; `table.py` adds `SPRING_MICRO` scrollbar expansion + reusable `style_item_view()`; `buttons.py`/`navigation.py` cache press sink margin updates; `cards.py` makes `SettingRow` control width responsive; `qss.py` fixes L158 rule break and uses `{mono}` on `#logView`; `PythonHighlighter.py` becomes light/dark theme-aware; `OverlayWidget.py` stops its 50ms timer while hidden; `MarkUpWindow.py` replaces per-mousemove QSS swatch updates with a `paintEvent` `_ColorSwatch`; `toolbox/{mirror,backup,common}.py` move cache downloads and `takeown/icacls` permission repair to daemon worker threads (removing `processEvents()` freezes), move `denied_card` above the teams table, and add `ProgressRing` + Chinese strings.
  - **Batch 2 — Tabular numerals, smooth scrolling & shadows**: added `tabular=True` to live counters (`tasks_page`, `diagnosis_page`, `ScheduleTaskTab`, `TemplateTab`, `MarkUpWindow`, `StartLoadingDialog` + 9-patch shadow) and `install_smooth_scroll` (with scroll-edge hairline) across 10 missed scroll views (`UpdateCard`, `TemplateTab`, `ModifyListDialog`, `EditTaskTab`, `TemplateFactory`, `Dialog._MessageScrollArea`, `log_page`, `diagnosis_page.shot_list`, `MarkUpWindow.feature_list`, `RecorderTab` `NowPanel`).
  - **Batch 3 & 4 — Collapsible motion, splitters & bug fixes**: added `CollapsiblePane` to `child_session_tab.py`, `UpdateCard.py` (using `tone` property for errors), and `EndgameTab.py` (`excluded_pane` + `style_item_view`); animated `RecorderTab.py` splitter transitions + `style_item_view`; wrapped `ConnectionPopover` options in a smooth `QScrollArea`; converted `tasks_page.py` and `diagnosis_page.py` sidebars to `QSplitter`; added `40ms` resize debounce to `TemplateTab.FlowWidget`; lowered `MarkUpWindow` min size to `960×600` with `Esc` cancel.
  - **Verification fixes**: fixed frame-0 stuck-open bug in both `Dialog._finish()` and `Popover.dismiss()`, hidden-init width locking in `SettingRow`, and `RecorderTab` `self.events -> self.table` reference typo.

## 3.9.48-beta.2 (2026-12-26)
- Polish & regression fix beta (no release package built; appears in launcher under prerelease/test versions):
  - **Typography clarity (`Noto Sans SC` `Medium 500`)**: `ok/ui/qt/kit/theme.py` now puts `"Noto Sans SC"` first in the font chain when installed (`font_family()`) and switches `11.5–15px` bold UI weights to `500 Medium` (`strong_weight()`, avoiding Qt DirectWrite dropping `500` to `400` when `Segoe UI Variable Text` leads and avoiding its variable-font quirk on `Noto Sans SC` at `600`); machines without `Noto Sans SC` automatically fall back to `Microsoft YaHei UI` + `600`. Updated `qss.py`, `EndgameTab.py`, `RecorderTab.py`, and `character_code/tab.py` to use `theme.strong_weight()`.
  - **`Switch` control redesign**: `ok/ui/qt/kit/switch.py` replaces the harsh `#8D92A0`/`#484D60` wireframe border and flat white OFF fill with a soft translucent recessed vertical-gradient slot, subtle `0.75px` inner rim, fuller `18px` thumb (`PAD=3.0`, same `44×24` footprint), dual-layer soft ambient thumb shadow, and subtle vertical accent gradient when ON.
  - **`RecorderTab` minimap fade crash fix**: `src/plugins/axis_recorder/RecorderTab.py` splits `_minimap_box()` for fade-out rendering (keeping `minimap_rect()` returning `None` at `zoom <= 1.0` for hit-testing), guards `_paint_minimap()` against `None`, and moves `_minimap_spring.set_target(...)` out of `paintEvent()` into `set_zoom()` / `set_frame()` (snapping alpha to `0.0` when the frame is cleared).

## 3.9.48-beta.1 (2026-12-26)
- Apple-design fluid UI, material depth, and single top bar shell refactor beta across 26 files (no release package built; appears in launcher under prerelease/test versions):
  - **Phase 1 — Physics, Materials & Optical Typography**: added `ok/ui/qt/kit/spring.py` (closed-form dual-parameter springs `SPRING_MICRO`/`SNAPPY`/`FLUID`/`GENTLE`/`MOMENTUM`, single shared idle-stopping `FrameClock`, `project_momentum()`, `rubberband()`, combat-background zero-overhead governor `should_skip_motion()`) and `ok/ui/qt/kit/surface.py` (specular top rim + curvature gradient `paint_glass_surface()`, LRU-cached 9-patch `paint_ambient_shadow()`, scroll-edge hairline `install_scroll_edge()`); upgraded `theme.py`, `qss.py`, `labels.py`, and `common/config.py` with Obsidian dark / Ceramic light 5-layer depth, optical tracking, OpenType `tnum` tabular figures, and persisted `motion` mode (`fluid` / `reduced`).
  - **Phase 2 — Tactile Spring Kit Controls**: upgraded `motion.py` (velocity-continuous `SlidingIndicator`, pure-move interruptible `AnimatedStackedWidget`, `RotatingChevron`, snapshot-accelerated `CollapsiblePane`), `smooth_scroll.py` (edge `rubberband()` + `scroll_to_smooth()`), `buttons.py` (pointer-down sink, hover sheen, concentric `capsule` radius), `switch.py` (continuous color lerp, thumb stretch, 1:1 drag + momentum flick), `dialogs.py`/`popover.py`/`feedback.py` (removed `QGraphicsOpacityEffect`, added 9-patch `_FloatingShadow`, symmetric spring enter/exit, `Toast` hover-pause/flick-dismiss/re-stacking, breathing `StatusDot`), `tabs.py`, and `kit/__init__.py`.
  - **Phase 3 — Unified Single Top Bar Shell**: refactored `window.py`, `navigation.py`, `shell/run_bar.py`, and `MainWindow.py` into a full-height sidebar + single `52px` top bar with a floating glass Dynamic Run Island, `160ms` snapshot theme crossfade, and single-pass sidebar compact toggle.
  - **Phase 4 — Core Pages Polish**: updated `tasks_page.py` (fluid row indicator, rotating chevrons, pulsing status dot), `settings_page.py` (scroll-following indicator, smooth anchor scroll, `motion` selector), `log_page.py` (smooth tail scroll), `EndgameTab.py` (mode ambient glow crossfade, 59-char snapshot `CollapsiblePane`, `CharTile` press spring), `RecorderTab.py` (focal-point spring zoom, minimap fade, stage rim), `MultiAccountConfigTab.py` (FLIP reorder animation, `CollapsiblePane`), and `character_code/tab.py` (aligned glass borders/insets).
  - **Final Audit Fixes & Benchmarks**: fixed `_FrameClock._tick()` reentrancy when `on_rest()` spawns/restarts springs, skipped `StatusDot` pulse when minimized/inactive, switched sidebar brand header to stacked 2-line layout (`#brandSubBadge`), and deferred `RunBar` telemetry clamping to `showEvent` with concentric capsule button radii. Verified 20 concurrent springs at `0.0506 ms/frame` (idle `FrameClock` stopped, 0% CPU), 9-patch shadow cache `49/50` hits, and zero clipping (`clip_w=308 natural_w=308`).

## 3.9.47-beta.1 (2026-12-24)
- UI performance & motion optimization beta (no release package built; appears in launcher under prerelease/test versions):
  - `src/gui/EndgameTab.py`: reuse `PickCombo`, matrix buff, and wastes token `ComboBox` widgets across `_show_plan()` with dynamic row bindings (6-row replan `77.1ms -> 0.7ms`, ThemeManager roots steady), skip unnecessary `resizeRowsToContents()`, isolate `ChainPopover` QSS onto a `body` child widget (fixing outer `Popover` QSS overwrite), move all 3 picker QSS updates to `__init__` + `theme.changed`, and skip redundant hidden-mode status formatting while still polling `task_active()` for all 3 modes.
  - `src/plugins/axis_recorder/RecorderTab.py`: add `prefix_max_end` binary-range filtering in `TimelineCanvas._visible()`, cache `FrameView` clip path and overlay `QFont`/`QFontMetrics`, restrict `LapStrip.set_cursor()` to `9px` dirty rects + cache font, deduplicate `NowPanel` HTML `setText()` calls (keeping live timers/countdowns intact), and throttle `export_usage()` scans to 20s (plus immediate refresh on `showEvent`, forced refresh, and recording end).
  - `src/gui/MultiAccountConfigTab.py`: switch status polling to `1000ms` busy / `2000ms` idle, skip unchanged `status_table` rebuilds and `schedule_fit()`, and reset visibility tracking in `close_task_info()`.
  - `ok/ui/qt/kit/table.py`: repaint only old/new hover row bands (`±2px` divider margin) and cache `_TableHeader` rounded `QPainterPath`.
  - `ok/ui/qt/kit/smooth_scroll.py`: enable `PreciseTimer` while scrolling and dynamically adapt interval (`60–120Hz`, `[8, 16]ms`) to the active screen refresh rate.
  - `ok/ui/qt/kit/inputs.py`: align `ComboBox._popup_animation` to `OutQuart` and guard `_configure_popup()` by popup window identity.
  - `ok/ui/qt/debug/OverlayWidget.py`: skip redundant 20Hz `update()` when idle (no live boxes and no `custom_painters`).

## v3.9.46 (2026-12-24)
- Fixed startup `ESC` looping, Battle Pass reward overlay skipping, and post-clear Tacet empty-attacking:
  - `src/task/BaseWWTask.py`: add `TAP_TO_CONTINUE_PATTERN` and `dismiss_tap_to_continue()` (click only when the literal prompt text is detected); in `is_main(esc=True)`, dismiss tap-to-continue overlays before pressing `ESC`, add a `0.5s` first-frame grace check before firing the first `ESC`, and log a throttled `WARNING` (with `hwnd_visible`) after 3+ consecutive `ESC` presses.
  - `src/task/DailyTask.py`: call `dismiss_tap_to_continue(after_sleep=0.5)` inside `_wait_for_battle_pass_rewards()` so plain `Items Obtained / Click anywhere to continue` overlays no longer cause Battle Pass rewards to be skipped.
  - `src/combat/CombatCheck.py`: enforce horizontal bar aspect ratio (`>= 2.5` on PC, `>= 3` on cloud) in `has_health_bar()`, raise top-center `boss_health_color` minimum width to `40/3840` (`20px` at 1080p), and add a 10s-throttled diagnostic log showing matched box coordinates.
  - `src/task/TacetTask.py`: lower `target_enemy_time_out` from `10` to `5` seconds (saving 5s of idle retargeting after clearing each run; late wave spawns remain covered by `clear_tacet_and_reach_reward()`).

## v3.9.45 (2026-12-24)
- Synced `coco-ww v2.0.9 -> v2.0.10` selectively (skipped `LogExport` / 5 `ok/ui/qt/` edits, `HomeTab`, `README`, `char_fuzz`, and `tests/`):
  - Echo casting fixes for Qingxiao, Suisui, and YangYangSp (`src/char/{Qingxiao,Suisui,YangYangSp}.py`).
  - Added optional floating key bar overlay (`src/keybar/*`, off by default under Basic Options → Game; adapted to `src.plugins.axis_recorder`, `LiveLog.close()`, zero startup window creation, zero DWM/graphics-effect overhead, and zero idle timers when off) plus `LiveLog` in `src/plugins/axis_recorder/gamelog.py`, `keybar` skip in `src/plugins/axis_recorder/recorder.py`, and hooks in `config.py` / `src/globals.py`.
- Included Endgame live-log fixes (`src/task/{arena_common,TowerTask,MatrixTask,process_feature}.py`):
  - Fixed `walk_to_marker()` A/D camera-orbit oscillation (`WALK_SIDE_ONLY = 0.42`, cross-center flip damping, early exit from `v=s` when marker swings wide) and unified `TowerTask.fight_once()`, `MatrixTask.start_round()`, and `press_start()` onto `walk_to_marker()`.
  - Reset `_last_dismiss_at` when `dismiss_arena_details()` closes a popup, trimmed `MatrixTask` formation waits, and generalized native-4K pre-binarization in `process_feature.py` to `purple_target_distance_icon` and `e_forte`.
- Pointed `config.py` `links.github` to `https://github.com/ENRIN233/ok-wuthering-waves`.

## v3.9.44 (2026-12-23)
- Further sped up Endgame formation picking (`src/endgame/formation.py`, `src/task/TowerTask.py`, `src/task/WastesTask.py`):
  - Two-stage exact `_rank()` screening: computes the shared outer-mask denominator once via unmasked `TM_CCORR` across all candidates, then re-scores top-8 (plus `target`) with exact OpenCV masked `TM_CCOEFF_NORMED` (`0/59` recall misses; `preview` ~4.2x faster, `card_wastes` ~3.2x faster, empty preview slots ~6x faster).
  - Lazy-load `other_team` in `WastesTask.set_team()` only when entering `probe_unknown_cards()` (skips 2 unnecessary `read_team(other)` scans per Wastes run), and trim row-open sleep from `1.2s` to `0.7s`.
  - `TowerTask.set_formation()` checks preview after `0.25s` and only sleeps an extra `0.35s` to re-read if the UI has not updated yet.

## v3.9.43 (2026-12-23)
- Fixed Wastes/Tower/Matrix start marker (`abyss_tower_start_marker`) not being detected at 1080p/1440p/900p/720p, which prevented `walk_to_marker()` and pressing `F` to start combat:
  - `src/task/process_feature.py`: binarize the native 4K `abyss_tower_start_marker` template before downscaling with `INTER_AREA` instead of binarizing after downscale (1080p score raised from `0.702` to `0.825`, 720p from `0.573` to `0.712`, 1440p from `0.731` to `0.772`).
  - `src/task/BaseCombatTask.py`: lower `abyss_tower_start_marker` threshold from `0.75` to `0.70` so all supported resolutions including 720p pass reliably (max false-positive score across 23 non-marker screenshots is `0.398`).

## v3.9.42 (2026-12-23)
- Speeded up Endgame formation picking (~6-8x faster preview matching):
  - `read_preview()` now probes center size `144` first (`~4.4x` faster on strong matches) and falls back to the remaining sizes only when ambiguous (`src/endgame/formation.py`).
  - `TowerTask.set_formation()` reuses the post-click `after` preview as the next iteration's `current` (halving `read_preview()` calls) and trims `after_sleep` from `0.8s` to `0.5s` (`src/task/TowerTask.py`).
- Improved Wastes arena entry and start-marker walking performance & diagnostics:
  - Throttled `dismiss_arena_details()` OCR inside `find_start_marker()` to at most once per `1.5s`, and skipped OCR inside `walk_to_marker()` (`src/task/TowerTask.py`, `src/task/arena_common.py`).
  - Stopped `WastesTask.wait_arena_or_result()` from calling `in_combat()` (which triggered premature `load_chars()` before the marker was reached); added direct target/health checks and clear diagnostic logs + 10s missing-marker capture (`src/task/WastesTask.py`, `src/task/arena_common.py`).

## v3.9.41 (2026-12-23)
- Auto-pick in Endgame planner now prefers local custom axes over un-downloaded workshop axes (`is_live` first, then archived local variants, then `KIND_SCORES` order) in `src/endgame/planner.py`.
- Added missing Chinese localization for `Lily` (`莉莉`), `Qingxiao` (`清霄`), and `Suoming` (`锁暝`/`鎖暝`) in `i18n/zh_CN` and `i18n/zh_TW` `.po`/`.mo`, and unified `Suoming` spelling (`锁瞑 -> 锁暝`) in `src/plugins/character_code/tab.py`.

## v3.9.40 (2026-12-23)
- Fixed Endgame planner hiding local team presets in two cases (using Aemeath/Linnai/Mornye as the repro case):
  - Local `KIND_ADVANCED` presets (`entry.local_folder` present, e.g. `爱琳莫基础4R2进阶轴`) are no longer excluded by `allow_advanced=False`, so they stay visible and selectable in both 「本地配队」 and the axis dropdown (`src/endgame/planner.py`). Un-downloaded workshop advanced axes remain excluded.
  - Active local presets (`is_live=True`) now take precedence over newer un-downloaded workshop versions during version deduplication, and the manual picker keeps both the highest local version and highest workshop version visible (`src/endgame/planner.py`, `src/gui/EndgameTab.py`).
- Added missing Chinese localization for Anna (`Anna -> 安娜` in `src/plugins/character_code/tab.py` and `i18n/zh_CN` + `i18n/zh_TW` `.po`/`.mo`).

## v3.9.39 (2026-12-23)
- Merged `okww v3.8.37 -> v4.0.1` deltas (keeping `GalGameTask` and `RahaiBlocksTask`, skipping `src/user_data_transfer.py`):
  - Cloud browser hides the system pointer and keeps the pointer in place on middle-click camera centering (`src/cloud_input.py`, `src/globals.py`, `config.py`, `src/task/BaseWWTask.py`; toggleable in Cloud Game settings).
  - Login waits through long game updates and reconnects to the restarted client without launching a duplicate (`src/game_launcher.py`, `src/task/BaseWWTask.py`).
  - Daily Task checks event check-in gifts and collects mail attachments at startup (`Claim Version Rewards`, enabled by default) and safely dismisses the free Battle Pass reward popup with Confirm while preserving `F4` priority, Terminal fallback, off-season `暂未开播` skip, and 4s final recheck (`src/task/DailyTask.py`).
  - F2 Nameless Explorer farming verifies Rechallenge and boss spawn before approaching (`src/task/FarmEchoTask.py`).
  - Aemeath stays on field and attacks when paired with a lone healer (`src/char/Aemeath.py`).
- Selective `ok-script 3.0.29 -> 3.0.34` non-UI fixes (no `ok/ui/` changes, keeping custom `browser.py` backoff and `opencc_t2s.py`):
  - Keep COM MTA alive via `CoIncrementMTAUsage` to prevent WGC restart crashes (`ok/rotypes/roapi.py`).
  - Allow WebRTC browser capture without WGC availability, merge `--disable-blink-features`, improve Windows device preference matching, and propagate `task_exit_code` (`ok/device/DeviceManager.py`, `ok/device/browser_cdp.py`, `ok/device/capture_methods/browser.py`, `ok/task/TaskExecutor.py`, `ok/task/task.py`, `ok/__init__.py`, `ok/cli.py`).
- Merged `coco-ww v2.0.6 -> v2.0.9` deltas (excluding `MacroKit`, `CustomCharLoader`, `CharacterCodeTab`, `BossBook`, and branding/shortcut changes):
  - Added version 4.0 character Anna with dual-mode main-DPS/support rotation, avatar, templates, and endgame registration (`src/char/Anna.py`, `assets/char_heads/Anna.png`, `assets/templates/*anna*`, `src/Labels.py`, `src/char/CharFactory.py`, `src/endgame/*`).
  - Reduced combat character misrecognition during switch cooldown gray-out (`src/char/CharFactory.py`, `src/task/BaseCombatTask.py`).
  - Updated Hiyuki and Suisui rotations, guarded Lucilla when `Use Liberation` is off, and scoped `AxisWatch` F-key watching to foreground game (`src/char/Hiyuki.py`, `src/char/Suisui.py`, `src/char/Lucilla.py`, `src/combat/AxisWatch.py`).
  - Endgame fixes: reset combat state before esc/restart dialogs, reject distant tower `12/12` counts, dedupe Wastes selected cards, recognize full-width `＋` in Matrix overwrite prompts, separate Rover form keys in `planner.py`, and fix tower resistance/anomaly parsing (`src/task/{Matrix,Tower,Wastes}Task.py`, `src/endgame/{matrix_run,planner,tower_buffs,tower_run}.py`).
  - Fixed `axis_recorder` minimap drag-zoom crash, `slot=None` `char_name` crash, `_begin`/`end_run` sink race, and `screenrec._press_start` self-deadlock (`src/plugins/axis_recorder/*`).
- Merged 6 new i18n msgids across 5 locales and recompiled `.mo` files (preserving existing Rahai Blocks and Character Code entries).

## v3.9.38 (2026-12-21)
- Cloud-game runtime and capture fixes:
  - Progressive `ws-failed` retry backoff (`5s -> 10s -> 30s`), throttled status logs, and immediate reset on `None` response in `ok/device/capture_methods/browser.py`.
  - Keep largest ring component area (with `is_full=False`) and throttle multi-ring warnings to once per 5s in cloud mode (`src/task/BaseCombatTask.py`).
  - Relax `walk_to_treasure()` timeout to `45s` in cloud mode and recheck suspicious low `get_stamina()` OCR values (`< 60`) once (`src/task/BaseWWTask.py`).
  - Deduplicate repeated `任务已开始` tray bubbles per active task cycle (`src/task/TrayNotifier.py`).
- Synced `okww` `v3.8.35 -> v3.8.37` deltas:
  - Fit cloud browser window once using measured renderer geometry (`src/cloud_window.py`, `src/globals.py`).
  - Distinguish `暴击` from `暴击伤害` and stop if Echo main stat selection cannot be verified (`src/task/ChangeEchoTask.py`).
  - Recheck cultivation stock on unreadable reward details and stop if increase cannot be confirmed (`src/task/CultivationTask.py`).
  - Merged `DailyTask.py`: keep `F4` first, fall back to Terminal in browser mode or `Alt+click` on PC, verify Battle Pass title & level beside XP bar, detect off-season `暂未开播` popup to skip cleanly, and shorten post-claim recheck timeout to `4s`.
- Synced `coco-ww` `v2.0.3 -> v2.0.6` deltas (excluding `MacroKit`, `ok/ui/qt/kit/dialogs.py`, and unreleased `v2.0.7`):
  - Built-in OpenCC Traditional-to-Simplified fallback table (`ok/third_party/opencc_t2s.py`, `ok/task/task.py`).
  - Auto-endgame upgrades across Matrix, Tower, and Wastes (`src/endgame/*`, `src/task/{Matrix,Tower,Wastes}Task.py`, `src/task/arena_common.py`, `src/task/BaseCombatTask.py`, `src/task/BaseWWTask.py`, `src/char/{BaseChar,Carlotta,Changli}.py`, `src/combat/CombatCheck.py`, `src/gui/EndgameTab.py`): enemy affix & monster element reading, target score stop, expected-gain/coco-axis retries, opener slot-1 check, `stop_after_fight()` result detection, Wastes token damage-profile scoring & remaining-use tracking, and `返回海墟` recovery, while preserving fork-specific UI, local-team priority, `yamadafz` mirror, and offline fallback patches.

## v3.9.37 (2026-12-20)
- Fixed Battle Pass opening in DailyTask (`src/task/DailyTask.py`): try pressing `F4` first before falling back to `Alt+click` (wrapped in `try/finally` to always release `Alt`), and log a clear warning when the Battle Pass page is not detected (merged with upstream `v3.8.35`).
- Fixed Concerto ring detection under cloud-game WebRTC compression (`src/task/BaseCombatTask.py`): added `CLOUD_CON_COLOR_RELAX = 15` (non-overlapping across all 6 element ranges) and a `5x5` closing kernel when `is_browser()` is true, keeping PC behavior unchanged.
- Synced `okww` `v3.8.31 -> v3.8.35` deltas:
  - Cloud Game opt-out (`Enable Cloud Game`), Traditional Chinese OCR login prompt (`点击联线`/`点击联接`), `openF2Book(select_tab=...)` and revive navigation guard (`BaseWWTask.py`, `BaseCombatTask.py`).
  - Nightmare Nest retry caps (`NightmareNestTask.py`), Cultivation row-scoped challenge & weekly/map checks (`CultivationTask.py`), Echo Enhancement optional second substat group (`EnhanceEchoTask.py`), and 4C Echo reconnect/Rechallenge verification (`FarmEchoTask.py`).
  - Selectively ported `ok-script 3.0.29` non-UI fixes (no `ok/ui/` files touched): browser viewport check independent of desktop window size (`ok/device/capture_methods/browser.py`), PC duplicate-launch guard (`ok/core/start_controller.py`), PC selection fallback (`ok/device/DeviceManager.py`), and resilient UI log handler (`ok/util/logger.py`).

## v3.9.36 (2026-12-18)
- Fixed custom-width `Dialog` panels being clamped back down to `440px` during `open()`/`_fit()`: `ok/ui/qt/kit/dialogs.py` now promotes an explicit `panel.setFixedWidth(...)` set by subclasses (`WorkshopDialog`, `ImportTeamDialog`, `ExportTeamDialog`, `TeamInfoDialog`, etc.) before fitting to the window.
- Enlarged `PolishedWorkshopDialog` (`src/plugins/character_code/tab.py`) to `1140px` width and adaptive height up to `700px` with adjusted column widths (`108px` for Action), so the entire table through the last "Import" column fits cleanly in windowed `1200x800` mode without horizontal clipping.

## v3.9.35 (2026-12-17)
- Fixed the connection panel losing its game-window, capture-method and interaction drop-downs: `ok/util/win32_window.py` now skips a window that vanishes during `EnumWindows` (pywintypes error 1400 from `GetClassName`/`GetWindowText`) instead of aborting the whole device scan and leaving `device_dict` empty.

## v3.9.34 (2026-12-17)
- **Synced okww v3.8.31 functional fixes (packaging/netdisk changes skipped)**: Cloud Game compatibility mode (configurable 1080p/900p/720p browser viewport and optional ESC rate limit while returning to the main screen) and cloud-input throttling.
- **Account switching reliability**: require the Connect prompt before clicking a switch-account match, retry opening the ESC menu, dismiss monthly-card / tap-to-continue reward popups, and confirm logout before switching accounts.
- Added the corresponding i18n entries in all 6 languages; kept the fork's independent packaging, pyappify, dependency pins, release notes and self-use markers untouched.

## v3.9.33 (2026-12-15)
- **Synced coco-ww v2.0.2 → v2.0.3 (Auto endgame "Full Auto Analysis (test)" style)**: added a per-mode style selector in the recommended-team card; in Full Auto Analysis the planner ignores manual picks, Tower reads each floor's hazard debuffs before picking teams, Matrix uses the scoring model to read enemies and order teams with retry/switch-team support and damage-profile-based buff card picks, and Wastes picks teams and tokens automatically; added `src/endgame/{damage_profile,matrix_cards,matrix_model}.py` plus the matrix retry-count setting.
- **Axis recorder game-log matching**: added `src/plugins/axis_recorder/gamelog.py` to read the game's `Client.log` after each run and store skills, rejected casts, ultimate time-stop, concerto, swaps and boss states as `<run>.game.json`; added the "Game" lane, "Now · in game" section and a manual match action in the Recorder tab, keeping legacy run-format support.
- **Workshop and team UI integration**: opening the workshop from the character-code tab now refreshes the auto-endgame workshop cache; team hover cards show structured details using the fork's redesigned UI, while keeping fork-specific patches (local-team priority bonus, `yamadafz` offline mirror, unchanged pyproject/requirements pins).

## v3.9.32 (2026-12-14)
- **Zero-Flash Page Transitions (`ok/ui/qt/kit/motion.py`)**: Replaced `QGraphicsOpacityEffect` + per-frame `setGeometry()` in `AnimatedStackedWidget` with pure `page.move()` position translation and `OutQuart` easing (`160 ms` / `16 px`), eliminating full-page offscreen rasterization overhead and alpha-0 black-flash artifacts.
- **Adaptive Smooth Scrolling (`ok/ui/qt/kit/smooth_scroll.py`)**: Added `SmoothScrollFilter` / `install_smooth_scroll` (`QElapsedTimer` ease-out quadratic wheel interpolation with native touchpad `pixelDelta` and boundary passthrough) across `Tab`, `NavigationView`, `TasksPage`, `SettingsPage`, `GlobalConfigTab`, `AboutTab`, `PluginTab`, and `ScheduleTaskTab`.
- **UI Motion & Layout Polish**: Updated `NavItem`, `Switch`, `Dialog`, `Popover`, and `Toast` animations to `OutQuart` with snappier durations, and added same-width `Resize` `heightForWidth()` deduplication in `SettingRow` (`ok/ui/qt/kit/cards.py`).

## v3.9.31 (2026-12-14)
- Reverted the experimental `v3.9.29`/`v3.9.30` UI changes (removed `_TransitionOverlay` pixmap compositing, removed `TaskDetail` `ConfigForm` `takeWidget()` caching, restored native `PluginTab` loading and original `Dialog`/`Popover`/`Toast` animations) back to the `v3.9.28` rendering baseline to eliminate Windows page-switch black flashes and transient window popups.
- Retained conservative, zero-rendering-risk performance optimizations on top of `v3.9.28`:
  - Cached `ThemeManager` colors/accent/tokens/stylesheet/palette with single-pass `set_all()`, plus `@lru_cache` SVG/tinted icon rasterization in `ok/ui/qt/kit/icons.py`.
  - Added idle tick/style deduplication and minimized-window skips in `Button`, `RunBar`, `ConnectionPill`, `TaskRow`, and `TaskDetail`.
  - Pre-converted `NavItem` blend images, tightened `AnimatedStackedWidget`/`SlidingIndicator` duration/distance (`180 ms` / `16 px`), and deferred `AxisRecorderTab` initial load & polling timer to `showEvent`/`hideEvent`.

## v3.9.30 (2026-12-14)
- Fixed black flash during `AnimatedStackedWidget` page transitions (`ok/ui/qt/kit/motion.py`): resolved the opaque `Card`/`window` surface color behind the stack and filled `_TransitionOverlay` with `WA_OpaquePaintEvent` before compositing snapshots.
- Fixed transient top-level desktop window popup when switching tasks in `TaskDetail` (`ok/ui/qt/tasks/tasks_page.py`): kept detached/cached `ConfigForm` widgets parented to `TaskDetail`, attached via `setWidget()` before calling `show()`, and hid before disposal.
- Restored Chinese localization ("插件") for the lazy-loaded Plugins sidebar item using `QCoreApplication.translate("PluginTab", "Plugins")` (`ok/ui/qt/MainWindow.py`).

## v3.9.29 (2026-12-14)
- **UI Smoothness & Animation Performance**:
  - Replaced per-frame `QGraphicsOpacityEffect` + `setGeometry` child repaints in `AnimatedStackedWidget` with a lightweight pixmap-composited transition overlay (`OutQuart` 180 ms, ~7.6x faster per-frame rendering) and pre-converted `NavItem` diagonal icon blend images, while tightening `Dialog`/`Popover`/`Toast` easing to `OutQuart`.
  - Added caching for `ThemeManager` colors/accent/tokens/stylesheet/palette plus single-pass `set_all()`, and `@lru_cache` SVG/tinted icon rasterization in `ok/ui/qt/kit/icons.py`.
  - Eliminated redundant idle timer/style work in `Button`, `RunBar`, `ConnectionPill`, `TaskRow`, and `TaskDetail`, cached `ConfigForm` per task across task switches, lazy-loaded `PluginTab` via `LazyPage` (faster 40 ms lazy build), and deferred `AxisRecorderTab` initial load and polling timer until visible (`showEvent`/`hideEvent`).
- **Silent Runtime Hygiene (`src/runtime_guard.py`, default-on, zero UI)**:
  - Added log message sanitization, `PROCESS_QUERY_LIMITED_INFORMATION` Win32 process lookup, OpenVINO GA4 telemetry silence, 0.5 s `DeleteDC` hang protection, and `BlockInput` no-op.

## v3.9.28 (2026-12-14)
- Fixed direct-launch update checking and version detection when running without the PyAppify launcher:
  - Removed the stale `pyappify` rule (and scoped `update/` to `/update/`) in `.gitignore` so launcher updates actually sync `working/pyappify/` and `ok/update/` instead of keeping stale files from earlier builds.
  - Updated `pyappify/__init__.py` to detect the local repository tag via `detect_app_checkout()` whenever `PYAPPIFY_VERSION` is unset (even when `ok-ww.exe` exists on disk), so direct launch shows the real version and delta release notes instead of `dev`.

## v3.9.27 (2026-12-14)
- Fixed the update check error "PyAppify does not support checking for updates for pyappify_version: None": when the launcher exe is detected but the process was not started by the launcher, the check now falls back to the standalone git backend.

## v3.9.26 (2026-12-14)
- Performance optimizations across UI startup, editor responsiveness, background polling, and memory footprint:
  - Auto Clear (`EndgameTab`): deferred building the 61-character roster grid (`_ensure_tiles_built`) until first expansion, saving initial startup decoding/widget cost; added adaptive `500ms`/`2000ms` polling intervals when idle; cached `local_entries()` in `axis_catalog` by file `(size, mtime_ns)`.
  - Character Code (`character_code/tab.py`): added a 150ms debounce timer (`_diff_timer`) for `difflib.SequenceMatcher` diff highlighting during typing.
  - Log (`LogPage`): cached pre-lowercased lines in `LogBuffer` for fast 50k-line search, deferred theme color rehighlighting while hidden, and disabled redundant repaints during bulk filter replacement.
  - Toolbox (`BackupTab`): cached source file SHA256 hashes by `(size, mtime_ns)` and moved copy + verification into a background thread so large backups never freeze the window.
  - Axis Recorder (`media.py`): lowered the lossless export ring cap from 320 MB to 192 MB and post-run idle retention from 60s to 30s.

## v3.9.25 (2026-12-14)
- Fixed the Character Code tab when switching teams: rebuilt `member_tabs` and updated the Preset count before member sync (eliminating `KeyError` and `TabStrip.clear()` overlap artifacts), and switched character portraits to complete `128x128` `assets/char_heads/` assets instead of cropped HUD boxes.
- Auto Clear (`EndgameTab`): collapsed the Roster section by default (click to expand and reveal the character grid).
- Localized the custom Redemption Code task (`RedeemCodeTask`) description, task info fields, and log messages into Chinese.

## v3.9.24 (2026-12-14)
- Redesigned the Toolbox (`MirrorTab` / `BackupTab`) and Multi-account configuration UI: added fixed header `TabStrip('pill')` + `AnimatedStackedWidget` switching, Workshop cache KPI tiles + `SettingGroup`/`Switch` controls + progress bar, Kit `Table` team backup view with semantic status pills and auto-collapsing permissions panel, order badges and inline reordering for multi-account cards, and fixed `MultiAccountConfigDialog` panel width sizing while removing duplicate headers.
- Polished the About/Update, Log, Game Hotkey, Tasks, Scheduled Task dialog, Diagnosis, and Kit overlay transitions: rebuilt `AboutTab` / `UpdateCard` into a two-tier brand card and structured updater; upgraded `LogPage` to pill level filters, incremental warn/error pills, and bottom jump-to-latest control; grouped Game Hotkeys into categorized keycap rows; converted task multi-selection checkboxes to rounded option chips; replaced native `QTimeEdit`/`QCheckBox` in `ScheduleForm`; added wheel zoom + two-line `ShotDelegate` to `DiagnosisPage`; aligned the Axis Recorder feedback dialog with Kit `Dialog`, Endgame tower copy chip, and soft entrance fades for Kit overlays.

## v3.9.23 (2026-12-14)
- Redesigned the Character Code tab and its dialogs inside `character_code/tab.py`: organized the left team sidebar into a Kit `Card` with live team/character search and consolidated secondary/destructive actions under a More menu; upgraded the right studio to rounded character portraits (with `char_heads` fallback), a 3-member `TabStrip('pill')` switcher, semantic code-state pills, and an inset-card code editor header showing file name and diff line count; aligned `WorkshopDialog` and import/info dialogs by removing redundant table gridlines and structuring key-value rows.

## v3.9.22 (2026-12-14)
- Redesigned the Auto Clear (Endgame) tab: added a top mode cockpit with an always-accessible Start/Stop primary action and live status strip, turned the Roster into a collapsible lightweight card grid (single shared resonance-chain popover + mini avatar preview when collapsed), streamlined the team plan table to 6 columns with inline-hover controls, pill level selectors for Whimpering Wastes, and native `SettingGroup` / `Switch` run settings.
- Refined the Axis Recorder replay tab: aligned `TimelineCanvas` and `LapStrip` with the kit's dark/light theme tokens, rounded event spans, gradient scroll edges, and playhead cap; refreshed the stage control bars and glass HUD overlay, grouped Now panel sections into inset cards, and upgraded the bottom drawer switcher to `TabStrip` + `AnimatedStackedWidget`.

## v3.9.21 (2026-12-14)
- Restored card/button outlines in the Toolbox tab: removed an inline stylesheet whose border:0 cascaded onto child widgets.

## v3.9.20 (2026-12-14)
- Fixed the Toolbox tab (workshop cache / team backup) showing a dark background by using the app TabStrip with a transparent host instead of QTabWidget.

## v3.9.19 (2026-12-14)
- Fixed the redemption-code settings page: removed the oversized fixed input width that squeezed the description into a narrow vertical column on non-fullscreen windows.
- Merged the workshop offline mirror and team backup pages into one Toolbox tab (sub-tabs); auto endgame moved to the Run section; character config folded into the Settings page instead of a standalone tab.
- Hardened Windows tray notifications: added diagnostic logging, bypassed the secondary system-notification gate with a tray-icon fallback, and added a test_notification() helper.

## v3.9.18 (2026-12-14)
- Added a player-configured redemption-code task: type your own codes (separated by spaces) in the task settings, redeemed once per account and followed by optional mail reward claim.
- Upgraded the bundled ok-script to 3.0.27b2: browser cloud capture now uses the DevTools Protocol instead of Playwright, and OpenCV/OpenVINO use minimal builds. Keeping Edge as the preferred browser.
- Synced the Rahai Blocks reward-popup retry fix and coco-ww auto endgame team improvements (standard-team priority, higher-chain carry first, matrix fatigue-aware planning).
- Kept all fork-specific features (local team-code priority, offline workshop mirror, character heads, TrayNotifier, non-concertato combat logic). The coco-ww team-export card UI was deferred.

## v3.9.17 (2026-12-12)
- Synced upstream fixes from v3.8.21 to v3.8.26 and upgraded the bundled ok-script from 3.0.19 to 3.0.26: RDP GPU post-processing checks skip remote sessions and run asynchronously, WGC capture fallback race fixed, closing the app only signs out child sessions it started, and overflowing tab labels truncate with hover tooltips.
- Ported fixes for Echo YOLO DirectML/OpenVINO fallback, skill cooldown dim-text OCR fallback, Cultivation Target absent/met Skill Materials rows, Daily Task leaving realm after relog, Fenrico domain Echo farming teleport skip, and 3.8 GalGame journey entry retries (while keeping area-based concerto detection, character-code hot swap, and TrayNotifier).
- Updated README.md to position the repository as an independent project, crediting both coco-ww and the original upstream projects.

## v3.9.16 (2026-12-10)
- Restored the character head assets (58 default heads, 12 skin/female-Rover variants, 3 card faces). Avatars in the auto-clear page and the in-game character-list recognition work again.
- Auto Clear team picker: local custom teams are listed as "Local team" rows; choosing one also pins its local axis, so the run uses that code instead of a higher-scoring workshop axis.
- Release workflow: pushing a v* tag now builds and publishes portable 7z packages to GitHub Releases, so the fork can be installed without a Python toolchain.

## v3.9.15 (2026-12-10)
- Endgame planning weighs local code higher: +10 for a local copy and +20 more when it is the custom team currently in effect. A workshop axis only wins when it is a full tier better.
- When a workshop axis cannot be downloaded, the floor falls back to another local axis of the same team, or to built-in code, and logs the substitution instead of stopping the run.

## v3.9.14 (2026-12-10)
- Auto Clear now reads the role-code workshop cache (yamadafz/ok-ww-char-code and the okww-toolbox offline mirror) as a second source, growing the axis catalog from 39 to 118 entries.
- Axes already mirrored locally install without network and are labelled "local mirror".

## v3.9.13 (2026-12-10)
- Ported coco-ww's auto team formation and auto endgame: a new "Auto Clear" page covers Tower of Adversity, Whimpering Wastes and the Matrix.
- Includes a character roster with chains, recommended teams, manual picks, per-mode options and one-click start; team code switches without restarting the app.
- Team code can come from the workshop, from local custom teams, or from built-in code.

## v3.9.12 (2026-12-10)
- Built in the axis recorder (coco-ww v2.0.0): HUD-aware switch-timing diagnostics, A/B run comparison, a cinema-style replay tab with speed control, slow motion, event jump and per-lap bars, and adjustable capture quality.
- Old recordings (pre-0.4.x format) remain readable.

## v3.9.11 (2026-12-07)
- Synced upstream v3.8.18 -> v3.8.21 and upgraded the bundled ok-script to 3.0.19.
- Fixed retargeting without waiting for lock-on, skill-cooldown OCR crossing slot boundaries, the monthly-card threshold, activity progress above 100, re-entry after death, and the title-screen account panel.
- Kept the fork's area-based concerto detection and the character-code hot swap; the upstream angle-based rewrite is not merged.

## v3.9.10 (2026-11-28)
- Translated the tray notification settings group (12 strings) into all five UI languages; it no longer shows English in a Chinese UI.

## v3.9.9 (2026-11-28)
- Fixed .gitignore hiding 16 vendored ok-script files. Fresh installs of v3.9.6-v3.9.8 could not start, and the WebRTC cloud capture added in v3.9.6 was never actually shipped.

## v3.9.8 (2026-11-28)
- Rahai Blocks now runs on cloud gaming through CDP: no PC window and no foreground requirement.

## v3.9.7 (2026-11-28)
- Added tray notifications for task start, completion and interruption, with per-event switches under "Tray Notification".
- Fixed the GalGame invite loop: an invite that stays on screen after the affinity cap is now treated as locked instead of repeating forever.

## v3.9.6 (2026-11-28)
- Upgraded the bundled ok-script to 3.0.15b2 and enabled WebRTC cloud-game capture: the browser can stay minimized.

## v3.9.5 (2026-11-28)
- Synced upstream v3.8.13 -> v3.8.18: character and task fixes, 12 echo-box templates, child-session and browser-capture settings.

## v3.9.4 (2026-11-23)
- Synced upstream v3.8.5 -> v3.8.13: new Cultivation and GalGame tasks, plus daily, echo and Rahai Blocks fixes.

## v3.9.3 (2026-11-20)
- Merged upstream v3.8.5: Rahai Blocks task, waypoint retry when map icons overlap, six-language changelogs and strings.

## v3.9.2 (2026-11-18)
- Restored the Chinese strings of the character-code UI (113 entries) and recompiled the catalogues.

## v3.9.1 (2026-11-18)
- Removed the unpublished ok-script==3.0.6 pin that made pip fail and the launcher roll back to v3.8.3.

## v3.8.26 (2026-12-11)
- Updated ok-script to 3.0.26. Closing ok-ww now signs out the Windows child session only if ok-ww started it, so it no longer ends a child session shared with OK-Manager and the game running in it. Tab labels that do not fit, such as the English task filter tabs, are now shortened with an ellipsis and show the full name on hover instead of being cut off.
- README and docs: recommend OK-Manager for downloading and managing ok-ww, and show an animated tour of the current UI.

## v3.8.25 (2026-12-10)
- Updated ok-script to 3.0.24. GPU driver post-processing checks now skip RDP sessions and run asynchronously, and a WGC capture fallback race when switching window classes is fixed.
- Daily Task: leaves a realm cleanly after relogging before opening the daily page, avoiding failures when a relog starts inside a realm.
- Skill cooldown OCR: falls back to a dim-text threshold when cooldown digits are unreadable, and fixes crossed-slot re-OCR during dim fallback.

## v3.8.24 (2026-12-09)
- 3.8 GalGame: retry entering the journey up to 3 times until leaving the activity lobby, avoiding repeated reward-page clicks and false return-to-lobby errors when a click does not register.
- 4C Echo farming: skip open-world boss teleportation for Fenrico when farming inside a domain so continuous domain restarts proceed normally.
- Cultivation Target: skip absent or already-met Skill Materials rows instead of stopping when the row or weekly claims count is not shown.
- Echo YOLO detection: fall back to OpenVINO with a warning when `onnxruntime` is unavailable with `use_openvino` turned off, and configure DirectML session options and float32 preprocessing in `OnnxYolo8Detect`.

## v3.8.21 (2026-12-07)
- Updated ok-script to 3.0.19. Exported logs are now limited to the past 1 day and 20 MB, and log output runs off calling threads.
- Fixed enemy retargeting to wait briefly after pressing lock-on and check a fresh frame before retrying, avoiding repeated lock/unlock toggling and monthly-card check recursion.
- Fixed skill cooldown OCR misattributing values when recognized text spans across the Resonance Skill, Echo, and Resonance Liberation slot boundaries.

## v3.8.20 (2026-12-04)
- Updated ok-script to 3.0.18. Windows child sessions now support passwordless sign-in, use Pynput input, and keep the game window on top.
- Improved task description dialogs with better layout, scrolling for long text, and theme-aware rich-text and link display.

## v3.8.19 (2026-12-01)
- Open-world Echo farming now resumes after the party revives. Auto Dialog leaves the revival prompt available for recovery.
- Daily Task recognizes activity scores above 100. When Cultivation Target is selected, the task uses Tacet Suppression if the app is set to a language other than Simplified Chinese.
- Multi-account setup opens the account panel from the game’s title screen.
- Fixed the in-game mail screen being mistaken for the monthly card prompt.
- Updated ok-script to 3.0.17. Fixed an issue where the overlay could fail to appear, prevented nested Windows child sessions, and kept the window size set by `--resize` throughout the run.

## v3.8.18 (2026-11-27)
- Daily Task: added an optional "Use Echo Box for Daily Echo" setting (off by default) to use one Echo box from the Bag when daily activity is still below 100 and then claim daily rewards (Simplified Chinese, Traditional Chinese, and English game UI).
- Auto Combat: fixed Lily's Slumberland hand-off stalls, post-combat switches back to a sleeping Lily, alternate heavy-attack handling, and mid-switch Concerto spike / stale combat-check edge cases.
- “3.8 拉海洛方块·逆转”: bounded move search on four-tray stages with a 3-second time limit so move planning no longer hangs.

## v3.8.17 (2026-11-27)
- Child session: fixed the game view covering pop-ups and tooltips, more reliable reconnects, and the game is muted while the window is in the background (ok-script 3.0.15b2).

## v3.8.16 (2026-11-26)
- New option: run the PC game in a Windows child session, so tasks never move your own mouse or keyboard (ok-script 3.0.15b1, beta).
- Installers and portable archives are smaller.

## v3.8.15 (2026-11-25)
- Fixed repeated OCR errors and restored Simplified Chinese conversion when using the Traditional Chinese interface.
- Scheduled runs now exit if game login times out, and revive recovery gives waypoint travel more time to finish.
- Domain farming can re-enter from the Guidebook if Rechallenge fails to reach the next start prompt.
- Auto Combat reads the Concerto gauge more accurately and spends less time on stalled skill attempts and support swaps. Fixed an extra switch after Suisui's Resonance Skill.
- Auto Combat respects Lily's Slumberland timing when choosing who to switch in and preserves custom mouse button bindings during OCR hotkey detection.

## v3.8.14 (2026-11-24)

- Cloud game: frames are now read straight from the game's video stream instead of capturing the browser window, so capture keeps working while the browser is minimized (ok-script 3.0.13).
- Cloud game: starting again after a failed browser launch now works without restarting ok-ww (ok-script 3.0.12).
- When a task stops with an error, the screenshot is now saved even if the error came right after a wait, and goes to `screenshots/error/` named like `error_DailyTask_CannotFindException` (ok-script 3.0.11).
- “3.8 拉海洛方块·逆转” no longer saves a screenshot every time a placement preview misses; it still retries and logs a warning.

## v3.8.13 (2026-11-23)

- “3.8 拉海洛方块·逆转”: no longer crashes when a stage clears more blocks than predicted (explosive and faulty blocks).
- “3.8 拉海洛方块·逆转”: closes the mechanic manuals that appear over the board in the new stages, and recognizes boards with four piece trays.
- “3.8 拉海洛方块·逆转”: recognizes the board even when its top border sits a few pixels higher or lower.

## v3.8.12 (2026-11-22)

- Moved Daily Task back to the top of the task list.
- The command-line docs now start tasks by class name (for example `-t DailyTask -e`) instead of list position, and list the common task class names.

## v3.8.11 (2026-11-22)

- Publishes the v3.8.10 changes listed below; the v3.8.10 build was not released. No additional user-facing changes.

## v3.8.10 (2026-11-22)

- Added the manual task “Cultivation Resource Farm”, which follows the Guidebook cultivation target: it clears the echo set Nightmare Nest (no Waveplates), farms Resonator Ascension and Skill Materials first (respecting the 3 weekly Skill Material claims), then spends the remaining Waveplates on the echo set Tacet Suppression. Supports the Simplified Chinese game UI at 16:9 only.
- Added “Cultivation Target” to the Daily Task “Which to Farm” option; it farms with the Cultivation Resource Farm task settings.
- Added an Export Logs button to the Log tab (ok-script 3.0.10).

## v3.8.9 (2026-11-20)

- Fixed “3.8 GalGame” getting stuck on additional first-time tutorials, including the save-button prompt (`点击【档案存储】`), multi-page help popups (`「疲劳」`), and the commission-tab tutorial triggered while switching schedule tabs.

## v3.8.8 (2026-11-20)

- Fixed the “3.8 GalGame” task getting stuck on the first-time schedule rest tutorial (`执行【休息】类行为后，会【减少】疲劳`) and closing the save-management overlay (`档案管理`) if it blocks opening event reward pages.

## v3.8.7 (2026-11-20)

- Fixed the “3.8 GalGame” task failing to open or return from event reward pages during menu transitions.
- Updated Daily Task to run Nightmare Nest after stamina farming, claiming daily rewards first when Tacet Suppression rewards were collected.
- Improved Tacet Suppression to resume combat when the reward is not yet available during active combat, and to locate the Rechallenge button by text recognition with a fallback position.

## v3.8.6 (2026-11-20)

- Added the “3.8 GalGame” task under Daily Activities for the Simplified Chinese client. Start on the Second Solaris event page to advance the semester and claim available event rewards.

## v3.8.5 (2026-11-20)

- Added the Simplified Chinese Windows PC task “3.8 拉海洛方块·逆转” at the top of Daily Activities. Open the event stage list and keep the game in the foreground. The task attempts unlocked, uncleared difficulties and returns to the list after each clear.
- Supports both two-tray and three-tray boards, including the 4,500-point stage with fixed gray corner blocks. The task checks the placement preview before dropping each piece.
- Fixed recovery teleporting when overlapping map icons block the nearest waypoint. The task now tries other nearby waypoints.

## v3.8.5-beta.2 (2026-11-18)

- Maintenance release: updated GitHub release-note generation; no additional user-facing changes.

## v3.8.4 (2026-11-18)

- Restored cloud browser play at 1080p, with Edge preferred and corrected capture colors on HDR displays.
- Improved cloud combat target and health-bar detection, including long action bars and compressed low-health bars.
- Added recovery from cloud disconnect dialogs (errors 1020 and 4012).

## v3.8.3 (2026-11-15)

- Added Pynput as a selectable input method; PostMessage remains the default.

## v3.8.2 (2026-11-15)

- Updated text recognition to PP-OCRv6 small.

## v3.8.1 (2026-11-14)

- Fixed tasks started from the command line (`-t`/`-e`) not running after the game launches.
- Smoother dropdown menus and task list filtering.

## v3.8.0-beta.1 (2026-11-12)

- Added combat automation for Lily.
- Added Hiyuki's alternate skin recognition.
- Automatically dismiss optional Abyss character introductions when restarting a challenge.
- Show patch notes in the selected interface language, with English fallback.
- Added the standalone PyAppify update manager.

## v3.7.20 (2026-11-11)

- Added portable application archives.
- Limit update repositories to the 30 newest releases.
- Added per-account options in the integrated multi-account interface.
- Fixed issues with combat automation for Zani.
- Fixed issues with starting challenges from the team screen.
- Distribute portable releases without setup installers or code signing.

## v3.7.20-beta.8 (2026-11-11)

- Distribute portable releases without setup installers or code signing.

## v3.7.20-beta.7 (2026-11-11)

- Make China portable archives available through MirrorChyan.

## v3.7.20-beta.6 (2026-11-11)

- Added per-account options in the integrated multi-account interface.
- Fixed issues with combat automation for Zani.
- Fixed issues with starting challenges from the team screen.

## v3.7.20-beta.5 (2026-11-10)

- Limit update repositories to the 30 newest releases.

## v3.7.20-beta.4 (2026-11-10)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.20-beta.3 (2026-11-10)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.20-beta.2 (2026-11-10)

- Added portable application archives.

## v3.7.20-beta.1 (2026-11-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.19 (2026-11-05)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.18 (2026-11-04)

- Check for application updates only after the game exits.

## v3.7.17 (2026-11-04)

- Removed the legacy multi-account configuration tab.
- Removed sponsorship links.

## v3.7.16 (2026-11-04)

- Removed download and community links in the interface.
- Updated source installation instructions.

## v3.7.15 (2026-11-04)

- Removed the legacy character-code tab.

## v3.7.14 (2026-11-04)

- Improved character combat automation.
- Improved character recognition.
- Fixed issues with avoiding Heart Key interactions during auto-pickup.
- Updated download links.
- Added the Qt interface with grouped tasks and themed game icons.
- Updated the dialogue-skip icon.

## v3.7.14-beta.7 (2026-11-03)

- Updated the dialogue-skip icon.

## v3.7.14-beta.6 (2026-11-03)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.14-beta.5 (2026-11-03)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.14-beta.4 (2026-11-03)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.14-beta.3 (2026-11-03)

- Added the Qt interface with grouped tasks and themed game icons.

## v3.7.14-beta.2 (2026-11-01)

- Updated download links.

## v3.7.14-beta.1 (2026-11-01)

- Improved character combat automation.
- Improved character recognition.
- Fixed issues with avoiding Heart Key interactions during auto-pickup.

## v3.7.13 (2026-10-30)

- Added automatically challenging the Tacet Elimination finale for a higher score.
- Fixed issues with Abyss combat detection after the start prompt disappears.

## v3.7.13-beta.1 (2026-10-29)

- Fixed issues with Abyss combat detection after the start prompt disappears.

## v3.7.12 (2026-10-28)

- Added Tacet Elimination automation.
- Fixed issues with Suisui's HUD recognition on ultrawide displays.
- Fixed issues with resetting one-time combat tasks before restarting.
- Fixed issues with avoiding Heart Key interactions during auto-pickup.
- Added viewing team descriptions after import.
- Added detecting and exporting the current team.
- Improved combat automation for Roccia.

## v3.7.12-beta.2 (2026-10-28)

- Fixed issues with resetting one-time combat tasks before restarting.
- Fixed issues with avoiding Heart Key interactions during auto-pickup.
- Added viewing team descriptions after import.
- Added detecting and exporting the current team.
- Improved combat automation for Roccia.

## v3.7.12-beta.1 (2026-10-27)

- Added Tacet Elimination automation.
- Fixed issues with Suisui's HUD recognition on ultrawide displays.

## v3.7.11 (2026-10-25)

- Added automatic game asset-quality detection.
- Fixed issues with damage-dealer selection in teams with two healers.
- Added separate task settings for each account.
- Added combat automation for Lingyang, Aalto, Lumi, Yangyang.
- Fixed issues with tinted skip icons and ultrawide quest confirmations.

## v3.7.11-beta.3 (2026-10-25)

- Fixed issues with tinted skip icons and ultrawide quest confirmations.

## v3.7.11-beta.2 (2026-10-24)

- Added separate task settings for each account.
- Added combat automation for Lingyang, Aalto, Lumi, Yangyang.

## v3.7.11-beta.1 (2026-10-23)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.10 (2026-10-23)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.9 (2026-10-23)

- Fixed issues with Workshop access errors and obsolete download links.

## v3.7.8 (2026-10-23)

- Updated the custom team Workshop.

## v3.7.7 (2026-10-22)

- Added combat automation for Suoming.

## v3.7.6 (2026-10-21)

- Added HDR and Auto HDR capture methods.
- Improved releasing Buling's enhanced heavy attack according to the divination bar.
- Fixed issues with resetting auto-combat state after disabling or restarting.
- Updated translated character and task labels.
- Improved healer field time and switch priority.
- Added scrolling long team descriptions.

## v3.7.5 (2026-10-08)

- Improved centering the camera before moving to collect Echoes.
- Fixed issues with Aemeath taking the field without an Intro in two-support teams.
- Fixed issues with Mornye's airborne state being mistaken for a knockback.
- Improved combat targeting, cooldown checks, and switching.
- Improved combat automation for Hsin.

## v3.7.4 (2026-10-05)

- Fixed issues with 4-cost boss farming.
- Added combat automation for Rover's Electro form.
- Fixed issues with Echo-per-hour statistics after daily tasks.

## v3.7.3 (2026-10-03)

- Updated batch Echo upgrading.
- Fixed issues with resuming farming after character death.
- Added direct teleportation to special Nightmare bosses.
- Fixed issues with Nightmare settlement farming.

## v3.7.2 (2026-10-03)

- Maintenance release; no additional user-facing changes recorded.

## v3.7.1 (2026-10-01)

- Updated configured game launch arguments.
- Updated Tacet Field farming.
- Added combat automation for Hsin.

## v3.7.0 (2026-10-01)

- Updated compatibility with game version 3.7.
- Fixed issues with multi-account login and switching.
- Fixed issues with combat automation for Ciaccona.
- Added switching between imported and built-in team code.
- Fixed issues with dialogue confirmation button detection.
- Added browsing, searching, and importing Workshop teams.
- Fixed issues with completion status after all accounts finish daily tasks.

## v3.6.9-beta.1 (2026-09-25)

- Fixed issues with dialogue confirmation button detection.
- Added browsing, searching, and importing Workshop teams.
- Fixed issues with completion status after all accounts finish daily tasks.

## v3.6.8 (2026-09-11)

- Added combat automation for JingRan.
- Updated combat automation for Zani, Phoebe, Rover.

## v3.6.7 (2026-09-06)

- Improved combat automation for Lucy, Rebecca, Mornye.
- Fixed issues with opening and navigating the Guidebook.
- Improved avoiding unwanted mouse movement.
- Added combat automation for Lingyang.
- Added character recognition.
- Improved automatic login.

## v3.6.7-beta.2 (2026-09-05)

- Added combat automation for Lingyang.
- Added character recognition.

## v3.6.7-beta.1 (2026-08-29)

- Improved combat automation for Lucy, Rebecca, Mornye.
- Fixed issues with opening and navigating the Guidebook.
- Improved avoiding unwanted mouse movement.

## v3.6.6 (2026-08-27)

- Fixed issues with Workshop team URL handling.

## v3.6.6-beta.1 (2026-08-25)

- Fixed issues with Workshop team URL handling.

## v3.6.5 (2026-08-24)

- Fixed issues with opening and navigating the Guidebook.
- Improved combat automation for Qingxiao, Zani, Phoebe, Rover.

## v3.6.4 (2026-08-21)

- Maintenance release; no additional user-facing changes recorded.

## v3.6.3 (2026-08-21)

- Maintenance release; no additional user-facing changes recorded.

## v3.6.2 (2026-08-20)

- Maintenance release; no additional user-facing changes recorded.

## v3.6.1 (2026-08-20)

- Maintenance release; no additional user-facing changes recorded.

## v3.6.0 (2026-08-20)

- Updated compatibility with game version 3.6.
- Added combat automation for Qingxiao.
- Improved custom team management.
- Added deleting custom teams.
- Fixed issues with unreadable custom team folders.
- Fixed issues with Rover's Aero form initialization.
- Updated batch Echo merging.
- Improved starting challenges from the team screen.

## v3.5.32 (2026-08-18)

- Added the custom team Workshop.
- Added retrying Nightmare settlements when an Echo is not collected.
- Updated download links.
- Improved custom team management.
- Fixed issues with startup failures caused by missing DLLs.

## v3.5.32-beta.2 (2026-08-18)

- Improved custom team management.

## v3.5.32-beta.1 (2026-08-18)

- Added the custom team Workshop.
- Added retrying Nightmare settlements when an Echo is not collected.
- Updated download links.

## v3.5.31 (2026-08-17)

- Updated the launcher.
- Fixed issues with application startup.

## v3.5.30 (2026-08-17)

- Improved the application interface.

## v3.5.29 (2026-08-17)

- Stop checking for updates through the legacy launcher.

## v3.5.28 (2026-08-17)

- Added level-90 weekly boss selection.
- Improved combat automation for Zani, Phoebe, Rover.
- Added Echo upgrading at multiple resolutions.
- Added Echo merging on 21:9 displays.
- Fixed issues with Aemeath getting stuck waiting for a healer Intro.
- Added custom tasks enabled by default.
- Updated download links.
- Updated source installation instructions.
- Improved combat automation for Zani, Phoebe.
- Improved the portable download size.
- Added the website link in the launcher.

## v3.5.28-beta.9 (2026-08-16)

- Added the website link in the launcher.

## v3.5.28-beta.8 (2026-08-16)

- Improved the portable download size.

## v3.5.28-beta.7 (2026-08-16)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.28-beta.6 (2026-08-16)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.28-beta.5 (2026-08-10)

- Improved combat automation for Zani, Phoebe.

## v3.5.28-beta.4 (2026-08-09)

- Added custom tasks enabled by default.
- Updated download links.
- Updated source installation instructions.

## v3.5.28-beta.3 (2026-08-08)

- Fixed issues with Aemeath getting stuck waiting for a healer Intro.

## v3.5.28-beta.2 (2026-08-08)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.28-beta.1 (2026-08-08)

- Added level-90 weekly boss selection.
- Improved combat automation for Zani, Phoebe, Rover.
- Added Echo upgrading at multiple resolutions.
- Added Echo merging on 21:9 displays.

## v3.5.27 (2026-08-06)

- Added Garden automation on ultrawide displays.
- Improved combat automation for Aemeath, Denia, Chisa.
- Improved combat automation for Aemeath, Denia, Suisui.
- Added switching to a healer before combat.

## v3.5.27-beta.5 (2026-08-05)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.27-beta.4 (2026-08-05)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.27-beta.3 (2026-08-05)

- Added Garden automation on ultrawide displays.
- Improved combat automation for Aemeath, Denia, Chisa.
- Improved combat automation for Aemeath, Denia, Suisui.
- Added switching to a healer before combat.

## v3.5.26-beta.1 (2026-08-04)

- Added Garden automation on ultrawide displays.
- Improved combat automation for Aemeath, Denia, Chisa.

## v3.5.25 (2026-08-03)

- Improved combat automation for Suisui.
- Added 21:9 display support.
- Improved 21:9 display support.
- Added login on 21:9 displays.
- Fixed issues with Aemeath heavy-attack loops caused by long character-switch presses.
- Improved combat automation for Yangyang's new form.
- Improved the application interface.

## v3.5.25-beta.11 (2026-08-02)

- Improved combat automation for Yangyang's new form.

## v3.5.25-beta.10 (2026-08-02)

- Fixed issues with Aemeath heavy-attack loops caused by long character-switch presses.

## v3.5.25-beta.9 (2026-08-02)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.25-beta.8 (2026-08-02)

- Added login on 21:9 displays.

## v3.5.25-beta.7 (2026-08-01)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.25-beta.6 (2026-08-01)

- Improved 21:9 display support.

## v3.5.25-beta.5 (2026-07-31)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.25-beta.4 (2026-07-31)

- Improved combat automation for Suisui.
- Added 21:9 display support.

## v3.5.24-beta.3 (2026-07-31)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.24-beta.2 (2026-07-31)

- Added 21:9 display support.

## v3.5.24-beta.1 (2026-07-30)

- Improved combat automation for Suisui.

## v3.5.23 (2026-07-30)

- Improved combat automation for Suisui.
- Improved combat automation for Yangyang's new form.

## v3.5.22 (2026-07-30)

- Fixed issues with Tacet Field farming.

## v3.5.21 (2026-07-30)

- Fixed issues with combat automation for Yangyang's new form.
- Added combat automation for Suisui.
- Improved combat automation for Suisui.
- Improved Nightmare Nest farming.

## v3.5.20 (2026-07-29)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.19 (2026-07-27)

- Fixed issues with popups blocking challenge entry.
- Added reporting invalid daily task settings.
- Fixed issues with the weekly Garden task.
- Removed the old automatic roguelike task.

## v3.5.19-beta.1 (2026-07-26)

- Fixed issues with popups blocking challenge entry.
- Added reporting invalid daily task settings.

## v3.5.18 (2026-07-26)

- Updated the launcher.
- Improved daily task execution.

## v3.5.17 (2026-07-25)

- Maintenance release; no additional user-facing changes recorded.

## v3.5.16 (2026-07-25)

- Added launching the game on the app's first run.

## v3.5.15 (2026-07-25)

- Added 4-cost boss farming after daily tasks.
- Run Nightmare Nests before spending daily stamina.
- Fixed issues with Nightmare Nest farming.

## v3.5.15-beta.2 (2026-07-24)

- Run Nightmare Nests before spending daily stamina.

## v3.5.15-beta.1 (2026-07-24)

- Added 4-cost boss farming after daily tasks.

## v3.5.14 (2026-07-24)

- Added automatically merging over 1,000 discarded Echoes.

## v3.5.13 (2026-07-24)

- Fixed issues with the application icon in the launcher.

## v3.5.12 (2026-07-23)

- Added the application icon in the launcher.

## v3.5.11 (2026-07-23)

- Improved exiting Nightmare instances after the daily Echo target is met.
- Fixed issues with combat automation for Phoebe, Zani.
- Updated character form and variant names.
- Fixed issues with dialogue and quest skipping.
- Fixed issues with daily farming with less than 240 stamina.
- Improved the application interface.
- Fixed issues with character form and variant names.
- Improved the weekly Garden task.

## v3.5.11-beta.3 (2026-07-22)

- Improved exiting Nightmare instances after the daily Echo target is met.
- Fixed issues with combat automation for Phoebe, Zani.
- Updated character form and variant names.
- Fixed issues with dialogue and quest skipping.
- Fixed issues with daily farming with less than 240 stamina.
- Improved the application interface.

## v3.5.10-beta.2 (2026-07-22)

- Fixed issues with dialogue and quest skipping.
- Fixed issues with daily farming with less than 240 stamina.

## v3.5.10-beta.1 (2026-07-20)

- Improved exiting Nightmare instances after the daily Echo target is met.
- Fixed issues with combat automation for Phoebe, Zani.
- Updated character form and variant names.

## v3.5.9 (2026-07-18)

- Improved combat automation for Zani, Phoebe, Shorekeeper.

## v3.5.8 (2026-07-17)

- Improved teleporting directly to a selected 4-cost boss.
- Improved Nightmare Nest farming.

## v3.5.7 (2026-07-14)

- Fixed issues with Nightmare Nest farming.

## v3.5.6 (2026-07-14)

- Updated Nightmare Nest farming.
- Updated Nightmare settlement farming.

## v3.5.5 (2026-07-12)

- Improved starting challenges from the team screen.

## v3.5.4 (2026-07-12)

- Added game 3.5 character skin recognition.

## v3.5.3 (2026-07-12)

- Added signed Windows executables.

## v3.5.2 (2026-07-11)

- Improved opening and navigating the Guidebook.
- Improved starting challenges from the team screen.
- Fixed issues with character recognition.

## v3.5.1 (2026-07-11)

- Updated Nightmare Nest farming.
- Updated translated character and task labels.
- Improved automatic login.

## v3.5.0 (2026-07-10)

- Added combat automation for Yangyang's new form.
- Updated Tacet Field farming.
- Fixed issues with using stored stamina.
- Improved returning from a failed Garden challenge.
- Improved character switching.

## v3.4.18-beta.1 (2026-07-07)

- Improved returning from a failed Garden challenge.
- Improved character switching.

## v3.4.17 (2026-07-01)

- Improved combat automation for Hiyuki, Lucilla, Verina, Lucy, Rebecca.
- Fixed issues with combat automation for Zani, Phoebe.
- Fixed issues with the weekly Garden task.

## v3.4.16 (2026-06-30)

- Improved daily task navigation.
- Improved the weekly Garden task.

## v3.4.15 (2026-06-28)

- Fixed issues with multi-account login and switching.
- Improved combat automation for Hiyuki, Lucilla.

## v3.4.14 (2026-06-26)

- Fixed issues with combat automation for Rebecca.
- Improved combat automation for Verina.

## v3.4.13 (2026-06-25)

- Fixed issues with incorrect combat detection while climbing.
- Improved the weekly Garden task.

## v3.4.12 (2026-06-25)

- Fixed issues with combat automation for Lynae.
- Improved combat automation for Hiyuki, Lucilla.
- Fixed issues with Garden reward selection.

## v3.4.11 (2026-06-24)

- Improved the weekly Garden task.
- Improved opening the map before revival teleportation.
- Improved combat automation for Lynae, Buling.
- Updated translated character and task labels.

## v3.4.10 (2026-06-22)

- Added combat automation for Rebecca.
- Improved combat automation for Lucy, Lucilla.
- Fixed issues with character utility hotkey settings.

## v3.4.10-beta.1 (2026-06-21)

- Added combat automation for Rebecca.
- Improved combat automation for Lucy, Lucilla.

## v3.4.9 (2026-06-21)

- Fixed issues with combat-state detection.
- Updated translated character and task labels.

## v3.4.8 (2026-06-19)

- Improved combat automation for Lucilla.
- Improved character switching.
- Improved combat automation for Lucilla, Hiyuki.
- Added a configurable Guidebook hotkey.
- Fixed issues with Nightmare Nest farming.
- Fixed issues with the weekly Garden task.
- Fixed issues with opening the map before revival teleportation.
- Added combat automation for Lucy.
- Improved character combat automation.
- Fixed issues with character recognition.

## v3.4.8-beta.4 (2026-06-18)

- Fixed issues with the weekly Garden task.
- Fixed issues with opening the map before revival teleportation.

## v3.4.8-beta.3 (2026-06-18)

- Added a configurable Guidebook hotkey.
- Fixed issues with Nightmare Nest farming.

## v3.4.8-beta.2 (2026-06-18)

- Improved character switching.
- Improved combat automation for Lucilla, Hiyuki.

## v3.4.8-beta.1 (2026-06-18)

- Improved combat automation for Lucilla.

## v3.4.7 (2026-06-16)

- Fixed issues with Tacet Field farming.
- Fixed issues with daily task execution.
- Added combat automation for Lucilla.
- Fixed issues with resuming farming after character death.
- Fixed issues with opening and navigating the Guidebook.
- Added the weekly Garden task.
- Updated in-game message skipping.
- Added remembering the selected character-code mode.
- Improved combat automation for Aemeath, Hiyuki.
- Improved combat automation for Phrolova, Shorekeeper.
- Added combat automation for Lucilla.
- Improved combat automation for Verina, Cartethyia, Lynae.
- Added spending remaining stamina after daily tasks.

## v3.4.7-beta.9 (2026-06-16)

- Added spending remaining stamina after daily tasks.

## v3.4.7-beta.8 (2026-06-16)

- Added combat automation for Lucilla.
- Improved combat automation for Verina, Cartethyia, Lynae.

## v3.4.7-beta.7 (2026-06-15)

- Added the weekly Garden task.
- Improved combat automation for Phrolova, Shorekeeper.

## v3.4.7-beta.6 (2026-06-15)

- Updated in-game message skipping.
- Added remembering the selected character-code mode.
- Improved combat automation for Aemeath, Hiyuki.

## v3.4.7-beta.5 (2026-06-14)

- Improved the weekly Garden task.

## v3.4.7-beta.4 (2026-06-14)

- Added the weekly Garden task.

## v3.4.7-beta.3 (2026-06-14)

- Fixed issues with opening and navigating the Guidebook.

## v3.4.7-beta.2 (2026-06-14)

- Added combat automation for Lucilla.
- Fixed issues with resuming farming after character death.

## v3.4.7-beta.1 (2026-06-12)

- Fixed issues with Tacet Field farming.
- Fixed issues with daily task execution.

## v3.4.6 (2026-06-11)

- Automatically close the launcher after the app starts.

## v3.4.5-beta.2 (2026-06-11)

- Automatically close the launcher after the app starts.

## v3.4.5-beta.1 (2026-06-11)

- Automatically close the launcher after the app starts.

## v3.4.4 (2026-06-10)

- Maintenance release; no additional user-facing changes recorded.

## v3.4.3 (2026-06-10)

- Fixed issues with daily task execution.

## v3.4.2 (2026-06-09)

- Fixed issues with daily activity reward collection.

## v3.4.1 (2026-06-09)

- Fixed issues with daily task execution.
- Fixed issues with challenge teleportation.
- Updated opening and navigating the Guidebook.

## v3.4.0 (2026-06-09)

- Updated compatibility with game version 3.4.
- Updated opening and navigating the Guidebook.
- Fixed issues with Global-server login windows.

## v3.3.81-beta.1 (2026-06-06)

- Fixed issues with Global-server login windows.

## v3.3.80 (2026-06-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.79 (2026-06-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.78 (2026-06-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.77 (2026-06-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.76 (2026-06-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.75 (2026-06-06)

- Fixed issues with Global-server login windows.
- Fixed issues with daily task execution.
- Updated the launcher.
- Improved the custom character-code editor.
- Improved translated character and task labels.
- Fixed issues with teleportation during double-reward events.
- Fixed issues with startup when the PATH environment variable is missing.

## v3.3.75-beta.6 (2026-06-05)

- Fixed issues with startup when the PATH environment variable is missing.

## v3.3.75-beta.5 (2026-06-05)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.75-beta.4 (2026-06-05)

- Improved the custom character-code editor.
- Improved translated character and task labels.
- Fixed issues with teleportation during double-reward events.

## v3.3.75-beta.3 (2026-06-05)

- Updated the launcher.

## v3.3.75-beta.2 (2026-06-05)

- Fixed issues with daily task execution.

## v3.3.75-beta.1 (2026-06-05)

- Fixed issues with Global-server login windows.

## v3.3.74 (2026-06-05)

- Updated signed Windows executables.

## v3.3.73 (2026-06-04)

- Added signed Windows executables.

## v3.3.72 (2026-06-03)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.71 (2026-06-03)

- Added the custom character-code editor.

## v3.3.70 (2026-06-03)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.69 (2026-06-01)

- Improved combat automation for Chisa.
- Improved the application interface.

## v3.3.68 (2026-06-01)

- Fixed issues with the semi-automatic roguelike task.

## v3.3.67 (2026-06-01)

- Fixed issues with automatic login.
- Improved daily task execution.

## v3.3.66 (2026-05-31)

- Fixed issues with monthly pass reward handling.
- Fixed issues with automatic login.

## v3.3.65 (2026-05-30)

- Fixed issues with combat automation for Hiyuki.
- Improved 4-cost boss farming.

## v3.3.64 (2026-05-30)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.63 (2026-05-30)

- Updated the launcher.

## v3.3.62 (2026-05-30)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.61 (2026-05-30)

- Added displaying update notes.

## v3.3.60 (2026-05-30)

- Fixed issues with daily task navigation.
- Improved combat automation for Iuno.
- Fixed issues with exiting after daily tasks.

## v3.3.59 (2026-05-28)

- Improved combat automation for Lynae.

## v3.3.58 (2026-05-28)

- Fixed issues with combat automation for Phrolova.

## v3.3.57 (2026-05-28)

- Fixed issues with character switching.
- Improved combat targeting, cooldown checks, and switching.

## v3.3.56 (2026-05-26)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.55 (2026-05-26)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.54 (2026-05-26)

- Improved combat automation for Phrolova.

## v3.3.53 (2026-05-26)

- Fixed issues with application startup.

## v3.3.52 (2026-05-26)

- Added hiding the game UID in Settings.

## v3.3.51 (2026-05-25)

- Updated NVIDIA graphics settings guidance.
- Fixed issues with Nightmare Nest farming.

## v3.3.50 (2026-05-24)

- Updated NVIDIA graphics settings guidance.
- Improved character combat automation.

## v3.3.49 (2026-05-24)

- Improved character combat automation.
- Fixed issues with Nameless Explorer boss farming.

## v3.3.48 (2026-05-24)

- Added teleporting directly to a selected 4-cost boss.
- Added grouped daily task options.
- Improved challenge teleportation.
- Improved combat automation for Aemeath.
- Improved combat automation for Aemeath, Denia, Chisa.

## v3.3.47-beta.1 (2026-05-23)

- Added teleporting directly to a selected 4-cost boss.
- Added grouped daily task options.
- Improved challenge teleportation.
- Improved combat automation for Aemeath.

## v3.3.46 (2026-05-22)

- Fixed issues with character combat automation.

## v3.3.45 (2026-05-22)

- Improved character combat automation.
- Added resuming farming after character death.

## v3.3.44 (2026-05-22)

- Fixed issues with character combat automation.

## v3.3.43 (2026-05-21)

- Fixed issues with character combat automation.

## v3.3.42 (2026-05-21)

- Updated character switching.

## v3.3.41 (2026-05-21)

- Added combat automation for Denia.

## v3.3.40 (2026-05-21)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.39 (2026-05-21)

- Fixed issues with resuming paused tasks and exporting logs.

## v3.3.38 (2026-05-20)

- Improved multi-account daily tasks.
- Improved batch Echo upgrading.

## v3.3.37 (2026-05-20)

- Added multi-account login and switching.
- Improved UI navigation and graphics-filter guidance.

## v3.3.36 (2026-05-18)

- Improved multi-account daily tasks.

## v3.3.35 (2026-05-18)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.34 (2026-05-18)

- Fixed issues with batch Echo upgrading.

## v3.3.33 (2026-05-17)

- Fixed issues with avoiding unwanted mouse movement.

## v3.3.32 (2026-05-17)

- Fixed issues with multi-account login and switching.

## v3.3.31 (2026-05-17)

- Fixed issues with missing recognition templates.

## v3.3.30 (2026-05-17)

- Improved multi-account daily tasks.

## v3.3.29 (2026-05-17)

- Fixed issues with multi-account daily tasks.
- Updated in-game message skipping.

## v3.3.28 (2026-05-16)

- Fixed issues with multi-account daily tasks.

## v3.3.27 (2026-05-15)

- Improved opening and navigating the Guidebook.

## v3.3.26 (2026-05-14)

- Fixed issues with using stored stamina.
- Updated teleportation during double-reward events.

## v3.3.25 (2026-05-13)

- Fixed issues with resuming farming after character death.
- Improved combat automation for Phoebe, Roccia.

## v3.3.23 (2026-05-09)

- Fixed issues with Nameless Explorer boss farming.

## v3.3.22 (2026-05-09)

- Fixed issues with using stored stamina.

## v3.3.21 (2026-05-08)

- Added pausing after a successful Echo upgrade.
- Added switching to a healer after boss fights.

## v3.3.20 (2026-05-08)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.19 (2026-05-08)

- Improved combat automation for Cartethyia.

## v3.3.18 (2026-05-07)

- Improved multi-account daily tasks.
- Improved combat automation for Mornye, Hiyuki, Sigrika.
- Updated download links.

## v3.3.17 (2026-05-06)

- Fixed issues with Nightmare Nest farming.

## v3.3.16 (2026-05-06)

- Fixed issues with daily task execution.
- Fixed issues with challenge teleportation.

## v3.3.15 (2026-05-06)

- Added Mornye's alternate skin recognition.

## v3.3.14 (2026-05-04)

- Fixed issues with character heavy attacks.

## v3.3.13 (2026-05-04)

- Improved combat automation for Hiyuki.

## v3.3.12 (2026-05-04)

- Added combat automation for Hiyuki.
- Added graphics driver checks for GPU text recognition.

## v3.3.11 (2026-05-03)

- Fixed issues with switching characters after combat for Echo pickup.

## v3.3.10 (2026-05-03)

- Updated Nightmare Nest farming.

## v3.3.9 (2026-05-03)

- Updated batch Echo upgrading.

## v3.3.8 (2026-05-03)

- Fixed issues with text recognition.

## v3.3.7 (2026-05-03)

- Updated dialogue and quest skipping.
- Fixed issues with monthly pass reward handling.

## v3.3.6 (2026-05-02)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.5 (2026-05-02)

- Fixed issues with batch Echo merging.

## v3.3.4 (2026-05-02)

- Fixed issues with multi-account login and switching.

## v3.3.3 (2026-04-30)

- Fixed issues with character heavy attacks.

## v3.3.2 (2026-04-30)

- Maintenance release; no additional user-facing changes recorded.

## v3.3.1 (2026-04-30)

- Updated compatibility with game version 3.3.

## v3.2.12 (2026-04-25)

- Updated download links.

## v3.2.11 (2026-04-23)

- Improved NPU text recognition.

## v3.2.10 (2026-04-21)

- Improved combat automation for Sigrika.

## v3.2.9 (2026-04-21)

- Fixed issues with multi-account login and switching.

## v3.2.8 (2026-04-14)

- Improved in-game message skipping.
- Updated Korean UI translations.

## v3.2.7 (2026-04-12)

- Added NPU driver update guidance.

## v3.2.6 (2026-04-12)

- Maintenance release; no additional user-facing changes recorded.

## v3.2.5 (2026-04-09)

- Added in-game message skipping.

## v3.2.4 (2026-04-08)

- Fixed issues with dialogue and quest skipping.

## v3.2.3 (2026-04-08)

- Improved batch Echo merging.
- Added Traditional Chinese Echo merging.

## v3.2.2 (2026-04-07)

- Fixed issues with trigger-task enable switches.

## v3.2.1 (2026-04-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.2.0 (2026-04-06)

- Improved character recognition.

## v3.1.94 (2026-04-04)

- Removed cloud-gaming support.
- Fixed issues with challenge teleportation.
- Improved combat automation for Aemeath, Lynae, Mornye.

## v3.1.93 (2026-04-01)

- Improved multi-account login and switching.
- Improved combat automation for Luuk Herssen.

## v3.1.92 (2026-03-30)

- Fixed issues with combat automation for Sigrika.

## v3.1.91 (2026-03-30)

- Improved waiting for the game to restart after updates.
- Improved combat automation for Mornye.

## v3.1.90 (2026-03-26)

- Added exiting after daily tasks.
- Added separate task settings for each account.
- Improved automatic login.

## v3.1.89 (2026-03-24)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.88 (2026-03-24)

- Fixed issues with automatic login.
- Added multi-account login and switching.

## v3.1.87 (2026-03-24)

- Fixed issues with combat-state detection.
- Improved Tacet Field reward collection.
- Improved combat targeting, cooldown checks, and switching.

## v3.1.86 (2026-03-23)

- Fixed issues with character combat automation.

## v3.1.85 (2026-03-23)

- Added Bilibili client login.

## v3.1.84 (2026-03-22)

- Added China-server login window interaction.

## v3.1.83 (2026-03-21)

- Fixed issues with Nightmare Nest farming.

## v3.1.82 (2026-03-20)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.81 (2026-03-20)

- Fixed issues with Tacet Field farming.

## v3.1.80 (2026-03-20)

- Added combat automation for Sigrika.

## v3.1.79 (2026-03-20)

- Fixed issues with Tacet Field farming.
- Added scheduled task execution.
- Fixed issues with daily activity reward collection.

## v3.1.78 (2026-03-18)

- Updated download links.

## v3.1.77 (2026-03-18)

- Improved combat automation for Augusta.

## v3.1.76 (2026-03-18)

- Added Nameless Explorer boss farming.
- Improved automatic login.
- Improved challenge teleportation.

## v3.1.75 (2026-03-17)

- Fixed issues with Echo stat recognition and filtering.

## v3.1.74 (2026-03-17)

- Fixed issues with Echo stat recognition and filtering.

## v3.1.73 (2026-03-17)

- Improved batch Echo upgrading.
- Fixed issues with Tacet Field reward collection.
- Fixed issues with monthly pass reward handling.

## v3.1.72 (2026-03-16)

- Fixed issues with switching characters after combat for Echo pickup.
- Improved dialogue and quest skipping.

## v3.1.71 (2026-03-14)

- Fixed issues with Nightmare Nest farming.

## v3.1.70 (2026-03-13)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.69 (2026-03-13)

- Improved combat automation for Aemeath, Lynae.

## v3.1.68 (2026-03-13)

- Improved combat automation for Aemeath, Lynae.

## v3.1.67 (2026-03-13)

- Updated monthly pass reward handling.

## v3.1.66 (2026-03-13)

- Updated monthly pass reward handling.
- Fixed issues with capture errors while the game window changes.

## v3.1.65 (2026-03-11)

- Improved NPU text recognition.
- Fixed issues with batch Echo upgrading.

## v3.1.63 (2026-03-10)

- Improved NPU text recognition.

## v3.1.62 (2026-03-09)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.61 (2026-03-09)

- Added scheduled task execution.
- Updated translated character and task labels.
- Improved combat automation for Verina.

## v3.1.59 (2026-03-09)

- Added scheduled task execution.

## v3.1.58 (2026-03-09)

- Fixed issues with automatic Intel Ultra NPU selection.
- Improved combat automation for Chisa.

## v3.1.57 (2026-03-07)

- Fixed issues with NPU text recognition.
- Added combat automation for Chisa.

## v3.1.56 (2026-03-06)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.55 (2026-03-06)

- Improved automatic Intel Ultra NPU selection.

## v3.1.54 (2026-03-05)

- Added automatic Intel Ultra NPU selection.

## v3.1.53 (2026-03-03)

- Show the Echo upgrading task only when the interface language is Chinese.

## v3.1.52 (2026-03-03)

- Improved opening and navigating the Guidebook.

## v3.1.51 (2026-03-02)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.50 (2026-03-02)

- Fixed issues with combat automation for Augusta.

## v3.1.49 (2026-03-02)

- Improved combat targeting, cooldown checks, and switching.
- Improved combat automation for Aemeath.

## v3.1.48 (2026-03-02)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.47 (2026-03-02)

- Fixed issues with combat targeting, cooldown checks, and switching.
- Fixed issues with Tacet Field farming.

## v3.1.46 (2026-03-01)

- Improved Levitator checks during combat.
- Fixed issues with combat automation for Shorekeeper, Verina.

## v3.1.45 (2026-02-28)

- Improved combat automation for Shorekeeper, Verina.

## v3.1.44 (2026-02-28)

- Added the Echo upgrade reminder to enable synchronized tuning.

## v3.1.43 (2026-02-28)

- Fixed issues with daily task execution.
- Fixed issues with 4-cost boss farming.

## v3.1.42 (2026-02-28)

- Improved daily task execution.
- Improved automatic login.
- Improved combat automation for Rover.

## v3.1.41 (2026-02-27)

- Improved combat automation for Lynae.

## v3.1.40 (2026-02-27)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.39 (2026-02-27)

- Fixed issues with daily tasks getting stuck on the Convene screen.

## v3.1.38 (2026-02-27)

- Fixed issues with normal attacks continuing after combat.

## v3.1.37 (2026-02-27)

- Fixed issues with cloud-gaming support.

## v3.1.36 (2026-02-26)

- Improved Echo stat recognition and filtering.

## v3.1.35 (2026-02-26)

- Improved Echo critical-stat checks.

## v3.1.34 (2026-02-26)

- Fixed issues with remaining in the Echo inventory after an upgrade.

## v3.1.33 (2026-02-26)

- Added changing capture methods in Settings.

## v3.1.32 (2026-02-26)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.31 (2026-02-26)

- Added combat automation for Luuk Herssen.

## v3.1.30 (2026-02-26)

- Added the debug application build.

## v3.1.29 (2026-02-25)

- Improved screen capture.

## v3.1.28 (2026-02-25)

- Fixed issues with normal attacks continuing after combat.

## v3.1.27 (2026-02-25)

- Improved character recognition.

## v3.1.26 (2026-02-25)

- Fixed issues with startup timeouts.

## v3.1.25 (2026-02-24)

- Fixed issues with startup with background mute and no audio device.

## v3.1.24 (2026-02-24)

- Fixed issues with startup timeouts.
- Improved dialogue and quest skipping.

## v3.1.23 (2026-02-24)

- Fixed issues with character recognition.

## v3.1.22 (2026-02-24)

- Improved Echo critical-stat checks.

## v3.1.21 (2026-02-24)

- Improved batch Echo merging.
- Updated Echo stat recognition and filtering.
- Fixed issues with normal attacks continuing after combat.
- Fixed issues with batch Echo upgrading.

## v3.1.20 (2026-02-23)

- Fixed issues with normal attacks continuing after combat.

## v3.1.19 (2026-02-19)

- Updated combat automation for Mornye.
- Fixed issues with daily task execution.

## v3.1.18 (2026-02-18)

- Added HDR capture for cloud gaming.

## v3.1.17 (2026-02-18)

- Fixed issues with cloud-gaming support.
- Improved stamina recognition and spending.

## v3.1.16 (2026-02-18)

- Added batch Echo main-stat changes.

## v3.1.15 (2026-02-18)

- Fixed issues with preserving locked Echoes during upgrades.

## v3.1.14 (2026-02-18)

- Fixed issues with preserving locked Echoes during upgrades.

## v3.1.13 (2026-02-18)

- Fixed issues with 4-cost boss farming.

## v3.1.12 (2026-02-17)

- Fixed issues with batch Echo upgrading.
- Improved daily task navigation.

## v3.1.11 (2026-02-16)

- Maintenance release; no additional user-facing changes recorded.

## v3.1.10 (2026-02-16)

- Improved healer field time and switch priority.
- Improved combat automation for Aemeath.

## v3.1.9 (2026-02-16)

- Improved combat automation for Aemeath.
- Improved healer field time and switch priority.
- Improved 4-cost boss farming.

## v3.1.8 (2026-02-15)

- Fixed issues with batch Echo merging.
- Fixed issues with combat automation for Aemeath.

## v3.1.7 (2026-02-15)

- Fixed issues with batch Echo upgrading.

## v3.1.6 (2026-02-15)

- Improved combat automation for Aemeath.

## v3.1.5 (2026-02-14)

- Improved combat automation for Aemeath.
- Updated combat automation for Mornye.

## v3.1.4 (2026-02-13)

- Improved combat automation for Aemeath.

## v3.1.3 (2026-02-13)

- Improved combat automation for Aemeath.

## v3.1.2 (2026-02-13)

- Improved combat automation for Aemeath, Mornye.

## v3.1.1 (2026-02-12)

- Improved batch Echo upgrading.

## v3.1.0 (2026-02-12)

- Added batch Echo upgrading.

## v3.0.35 (2026-02-12)

- Removed automatic utility-wheel switching.
- Improved avoiding unwanted mouse movement.
- Fixed issues with switching characters after combat for Echo pickup.

## v3.0.34 (2026-02-11)

- Improved combat-state detection.

## v3.0.33 (2026-02-11)

- Improved application startup.
- Improved switching characters after combat for Echo pickup.
- Improved Nightmare Nest farming.

## v3.0.32 (2026-02-11)

- Fixed issues with combat-state detection.

## v3.0.31 (2026-02-11)

- Added the light theme.
- Fixed issues with the launcher window appearing correctly.

## v3.0.30 (2026-02-11)

- Fixed issues with cloud-gaming support.

## v3.0.29 (2026-02-09)

- Improved combat automation for Aemeath.

## v3.0.28 (2026-02-08)

- Improved Nightmare Nest farming.

## v3.0.27 (2026-02-07)

- Updated Tacet Field farming.
- Improved combat automation for Lynae, Mornye.
- Improved Nightmare Nest farming.
- Improved combat-state detection.

## v3.0.26 (2026-02-06)

- Added combat automation for Aemeath.
- Improved combat automation for Chisa.
- Added automatic 16:9 window resizing.

## v3.0.25 (2026-01-30)

- Removed cloud-gaming support on older Windows versions.

## v3.0.24 (2026-01-30)

- Removed automatic 16:9 window resizing.

## v3.0.23 (2026-01-29)

- Maintenance release; no additional user-facing changes recorded.

## v3.0.22 (2026-01-29)

- Improved cloud-gaming support.
- Fixed issues with the launcher window appearing correctly.

## v3.0.21 (2026-01-21)

- Improved waiting for the game to restart after updates.

## v3.0.20 (2026-01-20)

- Fixed issues with stopping tasks during combat.

## v3.0.19 (2026-01-20)

- Improved combat-state detection.
- Improved combat interaction-key handling.
- Improved Nightmare Nest farming.
- Improved combat automation for Sanhua, Zani.
- Improved Resonance Liberation timing.

## v3.0.18 (2026-01-16)

- Improved switching characters after combat for Echo pickup.

## v3.0.17 (2026-01-16)

- Improved combat automation for Mornye.

## v3.0.16 (2026-01-15)

- Added combat automation for Mornye.

## v3.0.15 (2026-01-13)

- Improved switching characters after combat for Echo pickup.

## v3.0.14 (2026-01-11)

- Updated cloud-gaming instructions.

## v3.0.13 (2026-01-10)

- Added Hyvatia boss farming.
- Improved stamina recognition and spending.

## v3.0.12 (2026-01-09)

- Improved combat automation for Lupa.

## v3.0.11 (2026-01-08)

- Improved multi-monitor window handling.
- Improved automatic game restart after game updates.

## v3.0.10 (2026-01-07)

- Added automatic game restart after game updates.

## v3.0.9 (2026-01-07)

- Maintenance release; no additional user-facing changes recorded.

## v3.0.8 (2026-01-01)

- Improved combat interaction-key handling.
- Improved daily task execution.

## v3.0.7 (2025-12-29)

- Improved combat interaction-key handling.
- Added 15 Forgery Challenge runs.

## v3.0.6 (2025-12-29)

- Updated running Nightmare Nests before daily stamina tasks.

## v3.0.5 (2025-12-28)

- Fixed issues with Nightmare Nest farming.

## v3.0.4 (2025-12-28)

- Fixed issues with Nightmare Nest farming.

## v3.0.3 (2025-12-28)

- Fixed issues with Nightmare Nest farming.

## v3.0.2 (2025-12-27)

- Maintenance release; no additional user-facing changes recorded.

## v3.0.1 (2025-12-27)

- Improved Nightmare Nest farming.
- Improved Nightmare settlement farming.

## v3.0.0 (2025-12-27)

- Updated Nightmare Nests and settlements in the daily task group.
- Improved Nightmare Nest farming.
- Improved Nightmare settlement farming.
