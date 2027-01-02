# Changelog

版本历史从v3.0.0开始。

> v3.9.x 为本项目的独立版本线，接在上游 v3.8.21 之后。

## 4.0.7-beta.2 (2027-01-02)
- 全仓 `2K`（`2560x1440`）缩放识别深度排查修复与近期实机日志缺陷修复（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复 `GardenTask` 每周乐园进度 OCR 误读（`2K` 与 `1080p` 通用）**（`src/task/GardenTask.py`）：将 `is_weekly_garden_completed()` 识别框 `to_y` 从 `0.956` 收紧至 `0.925`，完整避开「游历值」（`y=0.8852..0.9215`）下方的装饰乱码行（`y=0.9278..0.9313`），根治 `2` / `22 7??` / `470652271484027` 导致的 `DailyTask` 报错。已在 3 张实机截图（`2K` ×2、`1080p` ×1）验证 `3/3` 通过。
  - **修复 `BaseWWTask` 退格回弹 `TypeError` 与 `find_one(list)` 刷屏警告**（`src/task/BaseWWTask.py`、`src/task/guide_targets.py`、`src/task/NightmareNestTask.py`、`src/task/DailyTask.py`、`src/task/MergeEchoTask.py`）：移除 `super(BaseWWTask, self).back()` 误传的 `returning_to_main=True`（解决日志中的 `Skipping version mail: BaseInteraction.back() got an unexpected keyword argument 'returning_to_main'`）；将列表参数 `find_one([...])` / `wait_feature([...])` 改为 `_find_best_feature([...])`，消除单次运行 `33–38` 条 `too many 2` 刷屏。
  - **修复 6 名角色共鸣回路 FFT 阈值与最小宽度未随分辨率缩放**（`src/char/{Changli,Lupa,Carlotta,Zhezhi,Phoebe,Ciaccona}.py`、`src/char/Zani.py`）：按 `(screen_height / 2160)²` 缩放 `min_amp`、按 `max(16, round(64 * screen_height / 2160))` 缩放最小宽度，修复 `Changli`/`Lupa`/`Carlotta`/`Zhezhi`/`Phoebe`/`Ciaccona` 在 `2K`/`1080p`/`720p` 下回路判定不可达或被截断的问题（`6` 角色 × `4` 分辨率 × `2` 波形 = `48/48` 通过）；修正 `Phoebe.confession_ready` `hcenter=True`（兼容超宽屏）；`Zani.zani_blazes_color` 上限 `257 → 255` 防 NumPy 2.x 溢出。
  - **修复 `2K` 图像处理、奇偶行模糊兜底与取整偏差**（`src/combat/CombatCheck.py`、`src/task/BaseCombatTask.py`、`src/task/BaseWWTask.py`、`src/task/FarmEchoTask.py`、`src/task/boss_picker.py`、`src/endgame/wastes_run.py`、`src/task/MatrixTask.py`、`ok/feature/FeatureSet.py`）：`CombatCheck.check_f_break` 补齐 `target_height=720` 失败后全分辨率兜底（防 `1440p` 细图标模糊）；按比例缩放 `boss_health_box`、传送点去重容差、`isolate_gua_strokes` 顶帽核（`2K` 下 `7×7`、`1080p` 下 `5×5`）、`FarmEchoTask.click_boss_octagon` 闭运算核与搜索偏移、以及 F2 列表稳定性容差；`FeatureSet.find_one_feature` 补齐缩放后尺寸边界保护；`wastes_run._region` 改用 `round()`、`MatrixTask.read_level` 复用 `fatigue_readers(k)[0]`。
  - **多屏与自动无边框 `2K` 窗口调整优化**（`ok/util/{window,win32_window}.py`、`ok/device/capture_methods/hwnd_window.py`、`ok/core/start_controller.py`、`ok/device/DeviceManager.py`）：新增 `get_monitor_rect_for_hwnd()` 按游戏窗口所在显示器计算尺寸与居中位置；`Auto` 模式与 `DeviceManager` 显式调整默认允许无边框 `2560x1440`/`1920x1080`；窗口化调整后补齐 `client_width`/`client_height` 校验。

## 4.0.7-beta.1 (2026-12-31)
- 修复云游戏窗口内「隐藏系统光标」被官方 `.custom-cursor * !important` 样式覆盖失效的问题（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **提升注入 CSS 权重至 `(1, 1, 0)`**（`src/cloud_input.py`）：`HIDE_CURSOR_JS`（`version: 2`）由 `* { cursor: none !important; }` 升级为 `:root:not(#__okww_no_cursor)` 并覆盖 `::before`/`::after`，彻底压过 `mc.kurogames.com/cloud/#/` 进入会话后挂载的 `.custom-cursor * { cursor: url(...), auto !important }`（`0, 1, 0`）；支持从旧版 `v1` 无缝升级，关闭 `设置 → 云游戏 → 隐藏系统光标` 或切换设备后即时恢复原光标。
  - **覆盖子 `<iframe>` 且防阻塞**（`src/cloud_input.py`）：`_evaluate()` 遍历 `page.frames` 同步应用/恢复样式，跳过尚无 `execution context` 的 frame 以避免触发 `30s` 超时等待。

## v4.0.6 (2026-12-31)
- 正式版热修：彻底修复云游戏窗口拉起后立即自动关闭的问题（触发 GitHub Actions CI 构建便携包）：
  - **修复云游戏启动崩溃 `'Page' object has no attribute 'on'`**（`ok/device/browser_cdp.py`）：为纯 CDP 的 `Page` 类补齐 `on(event, handler)` 事件注册（含去重保护），并在 `Page._on_lifecycle()` 收到主框架 `'load'` 生命周期事件时逐个安全派发回调（单回调异常隔离），完整修复 `4.0.3-beta.1`（`3d8b410`）合入 `ok-script 3.0.37` `#159` 后因 [browser.py:354](ok/device/capture_methods/browser.py) 调用 `self.page.on('load', self._on_page_load)` 导致的「拉起 → 秒关 → 5 秒强杀重试循环 → 退出触发 `ExitWatchdog`」问题，并恢复指针锁定重载复位（`pointer_lock_epoch`）。同步全量排查 `ok/device/` 与 `src/`，确认无其他 `browser_cdp` 接口缺失。
  - **随版包含新版 README 展示图床**：将 `v4.0.5` 后补推的 `docs/images/`（`8` 张中文实机图，`481fd24`）一并纳入 `v4.0.6` 发布标签。

## v4.0.5 (2026-12-31)
- 正式版发布：汇总 `4.0.4-beta.1`–`4.0.4-beta.2`、`4.0.5-beta.1`–`4.0.5-beta.7` 及新版图文 `README.md`（触发 GitHub Actions CI 构建便携包）：
  - **双上游增量同步（`coco-ww v4.0.15 → v4.0.16` + `okww` 预览修复 `#2002` / `#2006`）**：自动矩阵新增「算力支援」（最终增伤 `45%`、`MatrixAidDialog`、`AidPickDialog` 与 `增幅` 列 3 头像缩略条）、剔除打崩局估分（6 链下限 `25,000`、进阶/轮椅分开计数、保住现成队、照表打奇点扩张、重打 `3×` 重试、防误触「重新挑战」、深塔/矩阵/海墟开跑切前台）、46 张角色实拍卡面与 `CARD_BACK` 合成、`1080p → 2K` 疲劳放大、`TableRowDrag` 六点把手整行拖拽换序、`TeamVariants._remove_work_folder` 修复只读存档 `WinError 5`（#18）、`walk_to_treasure` 改抛 `WaitFailedException`、`DailyTask` 区分标题语言与未加载提示，并完成 5 语种增量 i18n 合并；完整保留全部自有补丁，跳过黑名单 `CustomCharLoader.py`。
  - **Liquid Glass 视觉重构、浅色双配色与 `468px` 等宽灵动岛**：新增 `LIGHT_PALETTES` 拉开四级明度阶梯（默认 **冰瓷青灰**，可选 **鸣潮岚青**，设置页实时切换并持久化，深色曜石独立不变）；共享零 `QGraphics*Effect` `glass.py`，采用 `0.5×` 半分辨率抓图 + `4×` 降采样 OpenCV 高斯模糊（复开 `30.41ms → 2.50ms`，快 `12.2×`）与单线 `snap_hairline` 圆角；`468px` 方案 1 `RunBar` + `ConnectionPopover`（`edge_dx=(0,0)`）彻底修复点击收缩 `-200px` 与右侧滚动条裁切，升级微沉凹槽 + 浮起白卡（`3px` 主题色竖条 + `✓`）；修复全站 `ComboBox` 仅显示 1 项并接入背景磨砂与滑移悬停胶囊。
  - **全链路 `165 Hz` 物理弹性动效**：`Popover` / `ConnectionPopover` 上线抽纸式弹性缩放（唤出 **`314.2ms · 160.9 FPS`**、峰值 `1.031`；回缩过目标点收口 **`148.2ms · 159.6 FPS`** 淡出至 `0.000` 零停顿零硬切；中途打断 `delta=0.0000` 连续衔接，顶栏小箭头首帧同步旋转，重绘面积 **`-79.5%`**，`LIVE_CALL=10.39ms`）。
  - **四批次 Apple Design 审查、方案 A「自动打本」与旗舰工作台**：修复 `v4.0.3` 残留隐藏控件复活与布局跳变；「自动打本」重构为方案 A 玻璃驾驶舱 + 零 `setCellWidget` 无框清单 + 折叠「用人」抽屉 + 工具栏垂直居中 + 类内懒壳（冷启动 **`593.30ms → 8.69ms`** 快 **`68×`**，热启动 **`163.22ms → 0.60ms`** 快 **`272×`**）；全面升级 `ok/ui/qt/kit/`（双端 AA 对比度、无障碍信号、`60↔165 Hz` `FrameClock`、统一 `info` 语义色与新共用组件）；「跑轴复盘」升级三栏 Pro 工作台并优化窄屏可读性（`SIDEBAR_AUTO_COLLAPSE_W=1280`、`220px` 最小宽、`LapStrip 28px`）；工坊新增 `>=880px` 分栏预览，工具箱新增「目录权限」与 `pre-restore-` 安全一键恢复；「抽卡记录」视觉样式回退至重构前并保留无视觉差异的防泄漏/缓存/防抖修复。
  - **新版 `README.md` 与 `docs/images/` 图床**：重写主页展示内容，重点呈现与原上游分支差异及核心功能，配齐 `8` 张高清中文实机图/设计渲染图并清理失效死链。

## 4.0.5-beta.7 (2026-12-31)
- 全链路连贯衔接的 `Popover` / `ConnectionPopover` 唤出与回缩动画曲线优化，消除末尾停顿感与硬切消失（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **消除回缩末尾停顿与 `0.74 → 0` 硬切**（`ok/ui/qt/kit/popover.py`）：将原本渐近爬行 `140ms` 且卡在 `74%` 实色的 `SPRING_MICRO` 退出改为**过目标点收口弹簧**（`_POPOVER_SPRING_EXIT: damping=1.0, response=0.30s → target=-0.22`，`p <= 0.015` 利落收口、加深 `dy=-32px` 抽回位移），叠加 **`C¹` `smoothstep` 淡出至 `0.000`** 再隐藏（`220ms → 148.2ms`、`25` 帧、**`159.6 FPS`**；末 6 帧 `(p, op)`：`(0.121, 0.040) → (0.096, 0.026) → (0.063, 0.011) → (0.058, 0.010) → (0.032, 0.003) → (0.008, 0.000)`）。
  - **同步优化唤出曲线、砍掉末尾空耗**（`ok/ui/qt/kit/popover.py`）：`_POPOVER_SPRING_ENTER` 调优为 `damping=0.74, response=0.24s, epsilon=0.004, velocity_epsilon=0.08`（**`419.1ms → 314.2ms`**、`45` 帧、**`160.9 FPS`**、峰值 **`1.031`** 柔和微弹回落，消除 `105ms` 无效尾爬），不透明度改用 `0.52 → 1.00` 的 `C¹` `smoothstep`（约 `40ms` 实色防重影且无生硬跳变）。
  - **中途打断零跳变 + 箭头同步收起**（`ok/ui/qt/kit/popover.py`、`ok/ui/qt/shell/run_bar.py`）：记录 `_phase_start_p`/`_phase_start_op`，验证「展开中途点关闭」与「回缩中途再点开」透明度连续 **`delta=0.0000`**；新增 `Popover.closing` 信号接入 `ConnectionPill.set_open(False)`，开始回缩的**同一帧**同步旋转小箭头。

## 4.0.5-beta.6 (2026-12-31)
- 修复浮层高斯模糊发实与圆角双线描边，并上线满血 `165 Hz` 抽纸式弹性缩放弹出动画（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **恢复通透真实高斯模糊 + 抓取提速 `12.2×`**（`ok/ui/qt/kit/glass.py`、`ok/ui/qt/shell/connection.py`、`ok/ui/qt/kit/inputs.py`）：修正此前过白遮罩（`wash_alpha=0.89` + `185/255` 白顶罩 + `blur_sigma=14`）导致几乎看不出模糊的问题，统一调优为 **`blur_sigma=8.0`、`wash_alpha=0.60`（浅）/ `0.58`（深）、`sat_boost=1.24`** 与轻透上沿柔光（`48/255`），`ComboBox` 同步对齐（`7.5` / `0.60` / `0.56`）；新增 `exclude_widgets` 排除阴影与动画层；升级为 **`0.5×` 半分辨率抓图 + `4×` 降采样模糊/鲜活度/底雾混合**（保持等值物理模糊半径），冷开抓模糊 **`35.91ms → 11.48ms`**、复开 **`30.41ms → 2.50ms`**。
  - **彻底消除圆角双线描边**（`ok/ui/qt/kit/glass.py`）：移除 `paint_glass_rim()` 内部闭合珠光环，改用无边框上沿柔光渐变 + 唯一一条 `snap_hairline` 物理像素对齐的单线外描边；`paint_static_glass_capsule()` 底部暗槽改为裁剪内线性填充，同步消除 `ConnectionPopover`、`RunBar` 与 `ComboBox` 四角双线（`4×` 像素放大确认）。
  - **满血 `165 Hz` 抽纸式弹性缩放动画**（`ok/ui/qt/kit/popover.py`、`ok/ui/qt/shell/connection.py`）：新增 `_PopoverRevealOverlay`（零 `QGraphics*Effect`，保留焦点与 `Esc` 中断），从触发底唇裁切抽出（**`dy: -26px → 0`、`scaleY: 0.82 → 1.00`、`scaleX: 0.94 → 1.00`、陡峭不透明度 `0.74 → 1.00` 约 `48ms` 实色防重影**），进入弹簧 `damping=0.76, response=0.28s`（峰值 `1.0254 @ 215ms`，约 `2.5%` 轻柔弹性回落），退出 `SPRING_MICRO` 零回弹无缝反向中断；`_prepare_before_reveal()` 保证第 `0` 帧即携带实时磨砂底图；紧缩动画层包围盒（面积直降 **`79.5%`**），本机 `165 Hz` 实测从 `110.7 FPS` / 点击 `37.6–63.2ms` 跃升至 **`168.6 FPS`（中位 `5.93ms`，P95 `7.34ms`，总起跳仅 `10.39ms`）**。

## 4.0.5-beta.5 (2026-12-31)
- 方案 1 等宽 `468px` Liquid Glass 灵动岛与连接面板、彻底修复点击收缩 `-200px` 与右侧裁切、洁净乳白瓷雾，以及浅色双主体配色预设可选（`冰瓷青灰` / `鸣潮岚青`）（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **浅色双主体配色预设可选（`0 ms` 即时切换，深色模式保持不变）**（`ok/ui/qt/kit/theme.py`、`ok/ui/qt/common/config.py`、`ok/ui/qt/MainWindow.py`、`ok/ui/qt/settings/settings_page.py`）：新增 `LIGHT_PALETTES` 拉开「框架 → 画布 → 凹槽 → 浮卡」四级明度阶梯（从 `~3–4%` 扩至 `12–16%`）——**冰瓷青灰**（`porcelain`，默认：`#DFE5EF / #EDF1F7 / #E4E9F2 / #FFFFFF` + `#0F6CE8`）与**鸣潮岚青**（`wuthering`：`#D9E2E6 / #E9EFF2 / #DFE7EC / #FFFFFF` + `#0E7490`）；`configs/ui_config.json` 持久化 `light_palette`（非法值自动回退）；设置页「应用主题」下方新增「**浅色配色：冰瓷青灰 / 鸣潮岚青**」切换条（支持简/繁/英与搜索关键词），复用 `crossfade_theme_transition` 平滑切换。
  - **浅色 Liquid Glass 质感重写与去污浊乳白磨砂**（`ok/ui/qt/kit/glass.py`）：`frost_pixmap` 默认参数调优为 `blur_sigma=14.0`、`sat_boost=1.06`、`wash_alpha=0.89`（深色 `0.78`）并按当前浅色 `surface_alt` 轻染底雾（彻底打散背后高饱和图标，消除顶部黄/蓝污渍团）；`paint_glass_rim` 改为克制冷光珠光内唇边 + 清晰 `19%` 外缘；`paint_static_glass_capsule` 加入三层柔影、上半曲面高光与底部厚度暗槽。
  - **方案 1 `468px` 等宽 `RunBar` 与零收缩/零裁切 `ConnectionPopover`**（`ok/ui/qt/shell/run_bar.py`、`ok/ui/qt/shell/connection.py`、`ok/ui/qt/kit/qss.py`）：`RunBar` 调至 `HEIGHT=42`（控件 `0px` 精确垂直居中），未连接态改为圆点 + 游戏名 + 圆角小状态签 + 常驻待机舱（`待机 · WGC/PM`、`HDR/PN`、`BitBlt/PM`、`子会话/PM`），宽屏与下拉面板严丝合缝等宽 **`468px`**（`edge_dx=(0,0)`，窄屏自动收起），展开态改为微凹机械内槽；通过 `_option_sig` 原地更新选中态（零 `deleteLater()` 重建、零高度抖动）、真正切设备时先隐藏移除再立即 `.show()` 新行、以及带 `shiboken6.isValid` 保护的 `viewport` `Resize` 宽度锁（永远保证 `scroll_content.width == viewport.width`），彻底根治点击选项收缩 `-200px` 与强制滚动条裁切；清单升级为**微沉凹槽 + 浮起白卡 + `3px` 主题色竖光条 + 右侧 `✓`**，补齐字体对齐的 `_HeaderStatusBadge`、`18px` 圆角与 `18px` 底部留白。

## 4.0.5-beta.4 (2026-12-31)
- 静态 Liquid Glass 灵动岛、紧凑磨砂 `ConnectionPopover`（修复右侧整列裁切）与高斯模糊 `ComboBox`（修复全站下拉框仅显示 1 项 + 动效升级）（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **共享液态玻璃与一次性磨砂底座**（`ok/ui/qt/kit/glass.py`）：纯 `QPainter` + 可选 OpenCV/NumPy 实现（零 `QGraphics*Effect`、零桌面截屏、零闪黑）；`grab_frosted_backdrop` 支持跨浮层叠加抓取窗口底层内容，`2×` 降采样高斯模糊 + `140–142%` 鲜活度提亮（仅打开一瞬 `~4–5 ms`，静止/悬停/滚动均为 `0 ms`）；`reduced_transparency` 下自动降级实底。
  - **顶栏灵动岛 · 静态 Liquid Glass 升级版**（`ok/ui/qt/shell/run_bar.py`、`ok/ui/qt/kit/qss.py`）：瓷白/曜石一体底座叠加立体双高光湿润唇边、微色散棱镜边、底部内暗槽与左侧状态微光晕（`0 ms` 运行开销）；去掉 `WGC`/`PostMessage` 灰色套娃小框改为清爽中点排版（`2560×1440 · WGC · PM`）；未连接自动隐去 `.exe`/捕获/交互噪音（`● 鸣潮 · 未连接 ⌄`）；遥测分隔线仅展开时对称显示；主按钮 `F9` 键帽圆角调优为 `7px`。
  - **紧凑 `ConnectionPopover` + 修复右侧整列裁切**（`ok/ui/qt/shell/connection.py`）：严格锁定 `scroll_content.setFixedWidth(inner_w)`（实测 `446px` 下 `vp_w=408, sc_w=408, ref_r=cap_r=sw_r=426`），彻底修复刷新按钮、`截图` 按钮、`启用标记框` 开关及 6 张卡片右边框被裁切的问题；`截图方式` 改为单一分组内嵌清单（发丝线分隔 + 主题色勾选 `✓`），`交互方式` 改为左右并排双卡片；删去重复 `.exe` 副行，接入磨砂玻璃外框与 4 格等宽底部工具栏（使用 Kit 矢量图标）。
  - **高斯模糊 `ComboBox` + 全站 1 项高度修复 + 4 项动效美化**（`ok/ui/qt/kit/inputs.py`、`ok/ui/qt/kit/qss.py`）：重算弹出高度计入阴影边距与 `viewportMargins`（`2` 项 `vp_h 46 → 72`、`3` 项 `108`、`5` 项 `180`、`12` 项 `360` 仅超 `10` 项才出滚动条，彻底修复 `按配队表` 与 `目标窗口` 下拉框）；新增一次性背景高斯模糊与 Liquid Glass 唇边、锚定触发边展开 + 凝聚显影（`scaleY 0.90 → 1.00`、`scaleX 0.96 → 1.00`、`α 0.18 → 1.00`）以及 `SPRING_MICRO` 液态滑移悬停胶囊。

## 4.0.5-beta.3 (2026-12-31)
- 同步双上游增量（`coco-ww v4.0.15 → v4.0.16` 及 `okww` `v4.0.3` 后 2 个修复提交 `#2002` / `#2006`）并无缝适配本项目「自动打本」方案 A 架构（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **自动矩阵「算力支援」、估分重排与照表打**（`src/endgame/matrix_aid.py`、`matrix_cards.py`、`matrix_model.py`、`matrix_run.py`、`planner.py`、`settings.py`、`axis_overrides.json`、`src/task/MatrixTask.py`、`src/gui/MatrixAidDialog.py`）：新增特殊回路「算力支援」（最终增伤 `45%`、全自动分析开打前 `MatrixAidDialog` 建议/确认、按配队表打 `AidPickDialog` 与 `增幅` 列 3 头像缩略条）；剔除打崩局估分、6 链绯洛穗下限 `25,000`、先保住现成队、椰果/轮椅轴分开计数、按配队表照表打奇点扩张；凑分队固定增幅 1 且倒人最多重开 1 次、重打每步最多重试 3 次并写卡点日志、结算页左下「重新挑战」防误触；深塔/矩阵/海墟开跑自动将鸣潮切至前台（刷 4C 不切）。完整保留全部自有补丁（`build_overrides_with_fallback`、`read_boosts_once`、`LOCAL_BONUS=10`/`LIVE_BONUS=20`、类内懒壳）。
  - **实拍卡面认人与 1080p 疲劳数字放大**（`assets/char_heads/cards/*__card.png`、`src/endgame/formation.py`）：新增 46 张角色实拍卡面，`CARD_BACK` 底色合成（自动复用本地 `_fast_templates` 快筛）、1080p 疲劳数字放大至 2K 再读（`fatigue_readers(k)`）、`unknown_cards(..., target=...)` 与粗筛/细比早停。
  - **矩阵配队表整行拖拽换序 & 只读存档修复**（`src/gui/TableRowDrag.py`、`src/gui/EndgameTab.py`、`src/char/TeamVariants.py`）：适配方案 A 无框 `PlanRowDelegate`（第 0 列六点把手、轻点透传选人/选轴/选增幅、`全自动分析` 下自动禁用）；新增 `_remove_work_folder` 修复带只读属性的存档目录换代码报 `WinError 5`（GitHub #18）。
  - **`okww` 修复提交（`#2002`、`#2006`）**（`src/task/BaseWWTask.py`、`src/task/DailyTask.py`、`i18n/*/LC_MESSAGES/ok.{po,mo}`）：`walk_to_treasure` 失败改抛 `WaitFailedException` 让副本恢复正确接管；培养目标提示区分「窗口标题未识别简体中文」与「任务未加载」（5 语种按 msgid 增量合并）。
  - **按边界跳过**：`src/char/CustomCharLoader.py`（验证黑名单，保留本地 `make_work_folder` ACL 继承修复）、`config.py`（上游版本号）、`src/gui/HomeTab.py`（本仓库无此页）、上游 `tests/*`。

## 4.0.5-beta.2 (2026-12-31)
- 优化小比例下「跑轴复盘」可读性，并将「抽卡记录」UI 样式回退至重构前（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **「跑轴复盘」窄宽/小比例可读性优化**（`src/plugins/axis_recorder/RecorderTab.py`）：将 `SIDEBAR_AUTO_COLLAPSE_W` 从 `1040` 提至 `1280`，展开态锁死 `run_sidebar` 最小宽 `220px`（收起归 `0`），并在 `showEvent` 与窄屏手动展开补齐兜底，彻底杜绝左侧记录栏被压成 `50px` 碎条（`1020×740` 下自动收起、手动展开 `221px`）；将 `0.00s` 时间戳迁入「读屏」卡片标题行右侧，让 `此刻 | 诊断 18 | 原图` 独享检视器整行宽并杜绝 `诊...` 截断（`NowPanel` 最小宽 `260px`）；`FramePanel` `<820px` 精简为 `事件`、`<720px` 自动把帧号换行至右下角；`LapStrip` 高度增至 `28px` 避让顶部橙条，播放头/悬停胶囊左缘留白增至 `4px`。
  - **「抽卡记录」UI 样式回退至重构前**（`src/gui/GachaPanel.py`、`src/gui/GachaForecast.py`、`src/gui/GachaManual.py`）：视觉排版与样式完整回退至 `4.0.4-beta.2`（`4df621d`），仅保留 3 项零视觉差异的性能/防泄漏修复（`theme.changed` 绑定方法零闭包泄漏、`_weapon_pixmap_cache` 有界 LRU、`GachaForecast` `250ms` 防抖与隐藏 flush，以及 `OtherTab` 的 `parent=self`）。

## 4.0.5-beta.1 (2026-12-31)
- 四批次 Apple Design 全站 UI 审查与重构测试版，覆盖 `79` 个文件（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **第 1 批（P0 修复、泄漏与热路径清零）**：修复 `OtherTab` `AnimatedStackedWidget(parent=self)`、`GachaPanel`/`GachaForecast`/`character_code`/`PluginTab` 全部 `theme.changed` 闭包泄漏、武器图标 LRU 缓存、抽卡预期 `250ms` 防抖、`Base.small()` 复用有界瓦片 LRU、`MapRoutePicture` 路线层缓存与 `set_title()` 仅刷底部条、`MapExport.reveal()` 改参数列表；精雕 `EndgameTab`（旧 `int` 增幅兼容、深浅胶囊 AA `>=4.65:1`、异常行警告语义、`hero_summary` 盲区、`fade rect` 等大对齐、清理 ~260 行死代码）；修复角色代码预设菜单解阻/删预设确认/读盘缓存/工坊 `150ms` 防抖与自绘操作列；修复 `BackupTab` `#deniedWarnCard` 样式与避让滚动条的 Delegate 胶囊；修复 `RecorderTab` `←/→` 搜索防抢键、AA 对比度、切主题同步、动态播放头脏矩形、快照抽屉与诊断摘要胶囊；修复 `MirrorChyan` CDK 校验竞态、`PluginTab` 静默检查锁与立即重启、`TemplateTab` `_relayout_timer` 笔误、`ModifyListDialog` 取消零副作用、`StartLoadingDialog` 取消/`Esc` 出口、`LogPage` `record_id` traceback 一致与悬浮追尾、`ScheduleTaskTab` `dispose()`/非阻塞刷新/先建后删、`MarkUpWindow` 底图缓存、`ConnectionPopover` 滚动保护与暂停按钮。
  - **第 2 批（`ok/ui/qt/kit/` 设计系统底座升级）**：双端 AA `accent_text`/`primary_bg`/`text_tertiary`、Windows 无障碍信号、`theme.install()` 跳过子控件重复 QSS 与隐藏窗延迟 apply、`RADIUS`/`SPACE` 6 档同心圆角（消除 `font-weight: 500`）、新增 `more`/`save`/`archive` 图标、`snap_hairline` 与双层 9-slice 预烘焙阴影及 `ContentLayer` 四角补丁消除双边、`FrameClock` `60↔165Hz` 热切与 `StatusDot` `33ms`/`ProgressRing` `16ms` 降频、`SlidingIndicator.rect()` 只读化、`Toast` 上限 3+`500ms` 去重+淡隐、`ComboBox` 阴影与解耦动画短距滑入、统一打通 `info` 语义色（`theme`/`qss`/`feedback`），并新增零泄漏组件 `SearchInput` / `EmptyState` / `NoticeBanner` / `SectionHeader`。
  - **第 3 批（核心页面与悬浮窗重塑）**：主框架单标题顶栏与统一 `(20, 14, 20, 16)` 边距、`MainWindow` `<1040px` 自动折叠侧栏与 `ScheduleTaskTab` `LazyPage`、`RunBar` 三档响应与每秒零重 morph、`TasksPage` 去框减层/快照折叠/`config_editors` 热键隔离与凭据掩码、`SettingsPage` 搜索/枚举映射/撤销重置/繁体动效、`AboutTab` 合并更新卡片+可见下载进度+日志可选、`PluginTab` 增量复用、`DiagnosisPage` 光标缩放+页内完整 OCR、`ChildSessionTab` 隐藏停轮询、`EditTaskTab` 脏态保存按钮、多账号头部排序与吸底栏、`GuideTargetPicker` 全 Kit `Dialog` 与整行勾选、抽卡与大地图全面精修、`KeyBar` 物理像素 `165Hz → 12ms` 脏矩形、`MapOverlay` 细玻璃边/`16ms` 指数平滑/禁区虚框/`15–82Hz` 自适应 `Beacon`、`win32_gdi.py` 后台零轮询/脏区清零/`HPEN`/`HFONT` 缓存、角色代码单主按钮/异步 diff 跳转/`Ctrl+F` 查找条。
  - **第 4 批（旗舰工作台与冷启动极致化）**：`EndgameTab` 类内自托管懒壳（冷启动 `__init__` **`593.30ms → 8.69ms`**，快 **`68×`**；热启动 **`163.22ms → 0.60ms`**，快 **`272×`**；初始控件 `1,217 → 9`、`12/12` `Δy=0, Δh=0, Δview_h=0, cw=0, spread=0.0px`）并新增键盘/右键导航、空态、运行中高亮、搜索/缺链与头像直达定位；`AxisRecorderTab` 三栏 Pro 工作台（虚拟化记录侧栏、`此刻/诊断/原图` 检视器、事件筛选芯片、`LapCompareChart` 对比柱图、反馈打包进度条、悬停虚线、`Shift+滚轮`、`[/]`/`Shift+E` 与偏好持久化）；`PolishedWorkshopDialog` `>=880px` 右侧分栏预览/仅当前队伍/排序/`已存在` 徽章；`ToolboxTab` 独立「目录权限」第三子页、`BackupTab` 异步刷新与带 `pre-restore-` 自动安全备份的一键恢复及可取消单一进度条。

## 4.0.4-beta.2 (2026-12-30)
- 「自动打本」方案 A 全新排版重构 + 工具栏选项垂直居中（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **一体式玻璃驾驶舱 + 「用人」折叠抽屉**（`src/gui/EndgameTab.py`）：将 `TabStrip('pill')` 分段切换内嵌至顶部 `_HeroCockpitCard`，收敛为全页唯一的「开始/停止」主按钮与按需出现的「下载轴(N)」；副行集成 `tabular` 摘要与可点击迷你头像条，点击 `用人 N` 平滑展开 `CollapsiblePane` 角色墙（收起 `gap=0`，修复首展按 `640px` 误测高度问题，`pane_w=1254 / pane_h=715`）。
  - **无框「4 列两行合并」配队清单 & `OptionPopover`**（`src/gui/EndgameTab.py`）：用纯自绘 `PlanRowDelegate` + 弹簧式 `OptionPopover` 替换 6 列 `setCellWidget()` 表格（`位置 | 队伍 · 用轴 | 增幅/信物 | 状态`），**`cellWidget=0`、`FLASHES=0`**、窄至 `860px` 零横向滚动条，提供悬停幽灵热区、即时按压反馈、语义彩色状态胶囊与精简提醒标签（悬停看全文）。
  - **工具栏左右分组与垂直居中**（`src/gui/EndgameTab.py`）：左侧策略、右侧 `刷新索引`，新增 `_CenteredFlowLayout` 将 `进阶/椰果轴`、`按定位凑`、`稳态协议` 与 `刷新索引` 相对 `按配队表` 严格垂直居中（偏差 `≤ 1px`）。
  - **设置双层折叠 & 零跳变 `260ms` 渐变**（`src/gui/EndgameTab.py`）：移除底部重复「开始」按钮，调试/低频项收进默认折叠的 `高级与调试选项`（矩阵总高 `-564px`、海墟 `-306px`）；保留 `hero_section` 下方 `260ms smoothstep` SIMD 交叉渐变（`FADE_ALIGN mean=0.0000`、`24/24` 切换 `Δy=0, Δh=0, Δview_h=0`），`_settle_scroll_layout()` 提速至中位 **`2.98ms`**（快 `4.3×`）。

## 4.0.4-beta.1 (2026-12-30)
- `v4.0.3` 交叉审计修复测试版：修复「自动打本」隐藏控件复活、窄窗横向滚动条裁切与 `FlowLayout` 高度滞后跳变、「跑轴复盘」冷启动竞态、精简版 OpenCV 无效特征计算及角色代码视口 diff 补刷（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复 `EndgameTab` 隐藏单元格控件被 Qt 自动复活**（`src/gui/EndgameTab.py`）：`updateEditorGeometries()` 会把仅 `hide()` 的可见格 `cellWidget` 重新 `show()`（`wastes@1200` 实测 `8` 个 `PickCombo` 复活）。将 `CopiedRow` 与 `plain` 分支 `BUFF_COLUMN` 改回 `table.removeCellWidget()`，跨模式全周期 `flashes=0` 且无残留。
  - **修复窄窗横向滚动条裁切与 `FlowLayout` / `Card` 高度滞后跳变**（`src/gui/EndgameTab.py`）：绑定 `horizontalScrollBar().rangeChanged` 到 `_refit_plan_table_height()`，`header_h` 取 `max(header.height(), header.sizeHint().height())`，`_settle_scroll_layout()` 开头先调 `plan_table.updateGeometries()` 并自底向上 `invalidate` / flush 子布局 `LayoutRequest`。彻底消除 `row_host`（`36px → 92–134px`）、`wastes_box`（`51px → 121px`）膨胀及 `matrix` `dy=56/66px` 跳变（`1200`/`1000`/`860` 共 `18` 次切换全部 `Δy=0, Δh=0, Δview_h=0, CLIPPED=False`）。
  - **补齐 `EndgameTab` 快照脏标**（`src/gui/EndgameTab.py`）：`_set_status()` 与 `_set_busy()` 状态变化时补调 `_mark_snapshot_dirty()`。
  - **修复 `AxisRecorderTab` 冷启动竞态与同局误重读**（`src/plugins/axis_recorder/RecorderTab.py`）：新增 `_cold_gen` 代次 token 作废 `340ms` 内快切离合遗留的 `singleShot`（实测 `forced=1`），并在 `_on_run_selected()` 中跳过 `self.run.path == path`。
  - **跳过无光流时的无效计算**（`src/mapoverlay/look.py`）：`HAS_OPTFLOW=False` 时不再调用 `picture()`（缩放/灰度/CLAHE）与 `goodFeaturesToTrack`。
  - **补刷角色代码视口级差异高亮**（`src/plugins/character_code/tab.py`）：监听 `editor.viewport()` `Resize`（`QTimer.singleShot(0, ...)`）和 `theme.changed`，视口拉高后自动补齐新露出行的差异高亮（`34 → 45`）。

## v4.0.3 (2026-12-30)
- 正式版发布：汇总 `4.0.3-beta.1`–`4.0.3-beta.9` 并合入「自动打本」配队表格渐变零跳变修复（触发 GitHub Actions CI 构建便携包）：
  - **双上游全量增量同步（`okww v4.0.2 → v4.0.3`、`ok-script 3.0.35 → 3.0.37`、`coco-ww v4.0.11 → v4.0.15`）+ 本地 P1/P2/P3 日志修复**（自 `4.0.3-beta.1`）：
    - **`ok-script 3.0.37`**：WGC 静默会话重开与 SDR 跳过 HDR 回退、ADB 解耦与 `request_close_captured_window()`、显式任务退出码、子会话重连重试与 `AGENT_TIMEOUT_SECONDS=300`、浏览器指针锁定与分步移动（保留 `ESC 80ms`）、`editor_factory`/`on_form_ready()`（保留 Apple-design UI）。
    - **`okww v4.0.3`**：修复 `GardenTask`/`CultivationTask`/`DailyTask`/`BaseWWTask`（保留 `_find_best_feature`）/`TacetTask` `[1,4,5,5,7]`（保留页签重试）/`ChangeEchoTask`/`EnhanceEchoTask`；新增 `MainQuestTask`（+22 个 `quest_*.py`）、`boss_picker.py`/`TargetEditor.py`、`guide_targets.py`/`GuideTargetPicker.py`、`standard_fusion.py`、`cloud_restart.py`、`Mouse Lock Mode`（保留 `2560x1440`）、`coco_annotations.json` 无损增量与 5 语种 `i18n`。
    - **`coco-ww v4.0.15`**：自动矩阵 S3 适配与场地防误点「重新挑战」守卫、4C 副本重开（兼容头像选择）、悬浮大地图 + 预装 8 条路线 + 路线工坊 + 画面光标（测试中）、`_drop_wheel_filter()` 与分辨率 `hint`。
    - **本地日志修复**：`TowerTask` 离境守卫 `in_realm()`、`BaseCombatTask` `5.0s` `is_con_full` 节流（保留面积法 `count_rings`）、`matrix_cards.py` 海维夏词条解析与中文错字修正。
  - **悬浮大地图 OpenCV 闪退与测试版更新检测修复**（自 `4.0.3-beta.2`–`4.0.3-beta.3`）：`src/mapoverlay/look.py` 新增 `HAS_OPTFLOW` 安全探测修复精简版 `ok-opencv-minimal 5.1.0` 缺光流闪退；`pyappify/versions.py`/`UpdateCard.py`/`pyappify_startup.py` 优先使用 `version_tag_key()` / `compare_versions()` 正确比较预发布版本并在切换「检查测试版本」开关时自动刷新。
  - **全局 SIMD 渐入渐出、`Dialog`/工坊提速、高分屏 `1.5×` 修复与 `165 Hz` `FrameClock`**（自 `4.0.3-beta.4`–`4.0.3-beta.8`）：
    - 修复阴影 LRU 缓存 `100%` 击穿并默认 `smooth=False`（`surface.py`/`popover.py`，阴影绘制快 `4.3×`）。
    - 全仓库 `Dialog`（含角色代码工坊/路线工坊）升级为不透明双帧预合成 SIMD `smoothstep` 交叉渐变（`220ms`/`170ms`，`1200×800@1.0×` `5.60ms → 0.43ms/帧`、`1.5×` `15.80ms → 3.52ms/帧`），`PolishedWorkshopDialog._update_table()` 批量化防重排。
    - 全局 `AnimatedStackedWidget` 切页统一改为零弹性 `smoothstep` 交叉渐变（轻量 `260ms`，重页面自适应 **`320ms`**），新增 `_CrossfadeBlender`（`cv2.addWeighted`，`1200×800@1.5×` `13.67ms → 3.52ms/帧`、`1920×1080@1.5×` `30.60ms → 7.63ms/帧`，保留 `eff_dpr` 移除 `resetTransform()` 彻底修复 `1.5×` 高分屏先大后缩错位，`max=0`）。
    - `_FrameClock` 刷新上限提至 `165 Hz`（`6ms`，`spring.py`，闲置 `0%` CPU）。
  - **角色代码左平移/右渐变与视口级差异高亮**（自 `4.0.3-beta.7`）：左栏恢复 `150ms RectSpring` 平移胶囊（`_TeamListRowIndicator`），右栏 `editor_frame` 挂载 `220ms` 交叉渐变（`_CodeCrossfadeOverlay`），12 槽 diff 缓存 + `280ms` 延后计算 + 仅视口可见行 `ExtraSelections`（`3,000` 行应用仅 **`4.64ms`**，缓存切人 `96.1ms`）。
  - **自动打本与跑轴复盘流畅度、裁切与布局零跳变修复**（自 `4.0.3-beta.7`–`4.0.3-beta.9` + 终版修复）：
    - opt-in LRU 快照缓存 + `MainWindow` 空闲预热：首次切入 **`154.0ms → 45.1ms`**，复切 **`14.9ms`**（快 `10.3×`）。
    - `plan_table` 改为 `setRowHidden()` 保留控件（`matrix → tower` `162.94ms → 28.18ms`、复切 `wastes` `23.18ms`），修复先 `.show()` 后 `setCellWidget()` 导致的顶层小窗闪现（`TOP_LEVEL_FLASH_COUNT=0`），折叠态跳过 `41` 行 `excluded_table`，`_deferred_replan` 推至 `320ms`。
    - 修复 `hero_summary` 底部笔画裁切（`1.5×` 下余白 `2px → 7px`）；新增共用 `_RegionCrossfadeOverlay` 为「自动打本」三页（`260ms`，偶数 `top_y` 物理对齐、`mean=0.1244`）与「跑轴复盘」冷启动（延迟 `340ms` + `260ms` 淡入）/ 切局（`220ms`）补齐渐变。
    - **修复配队表格渐变期「先完全展开再缩回」**（`src/gui/EndgameTab.py`）：新增 `_fit_plan_table_height()` 按可见行高固定表格高度（`[300, 560]`，预留横向滚动条高度避免末行被挡），并在截 `in_pix` 前调用 `_settle_scroll_layout()` 同步结算 `self.view` 高度，彻底消除 `458px → 300px` 跳变（深塔/海墟 `Δy=0, Δh=0, Δview_h=0`）。

## 4.0.3-beta.9 (2026-12-30)
- 修复「自动打本」顶部摘要行底部裁切，新增「自动打本」三页切换与「跑轴复盘」冷启动/切局渐入渐出测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复 `hero_summary` 底部笔画裁切**（`src/gui/EndgameTab.py`）：`hero_card` 上下边距增至 `16px`、行距增至 `4px`，为 `hero_title`/`hero_summary` 补充垂直留白与 `setMinimumHeight(fontMetrics().height() + 6)`（`1.5×` DPR 下实测底部留白由 `2px` 提升至 `7px`，`top=6px / bot=7px` 对称清晰）。
  - **新增共用区域渐变组件 `_RegionCrossfadeOverlay`**（`ok/ui/qt/kit/motion.py`）：复用 `_CrossfadeBlender` + `_PageFadeDriver`（不透明 SIMD `smoothstep`、保留 `eff_dpr`、截图时自动隐藏自身防自遮挡、半入取整对齐 Qt `qRound()`、支持打断且闲置 `0 MB`）。
  - **「自动打本」三页渐变 & 「跑轴复盘」冷启动/切局渐变**（`src/gui/EndgameTab.py`、`src/plugins/axis_recorder/RecorderTab.py`）：深塔 ↔ 矩阵 ↔ 海墟 切换在 `mode_tabs` 下沿平滑交叉渐变（`260ms`，奇数 `top_y` 向上对齐偶数逻辑像素以精确匹配 `1.5×` 物理像素行，`mean=0.1244`、`flashes=0`，`hideEvent` 自动清理）；`AxisRecorderTab` 首次 `showEvent()` 将同步 `refresh(force=True)` 推迟至 `340ms`（待主窗体 `320ms` 切页渐变收尾，提前切走自动复位）并以 `260ms` 柔和淡入，切换不同对局记录同步接入 `220ms` 交叉渐变。

## 4.0.3-beta.8 (2026-12-30)
- 修复「自动打本」切换时闪现大量小窗口，新增重页面 `320ms` 自适应渐变与 `165 Hz` 帧率上限测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复 `EndgameTab` 顶层小窗闪现**（`src/gui/EndgameTab.py`）：`4.0.3-beta.7` 在 `table.setCellWidget()` 之前对无父控件的新建 `PickCombo`/`ComboBox` 调用 `.show()`，导致 Qt 短暂弹出并立刻关闭多个顶层小窗。现改为先 `setCellWidget()` 挂载（自动显示），仅复用隐藏的已有子控件时才 `.show()`（全局探针验证 `TOP_LEVEL_FLASH_COUNT=0`）。
  - **重页面自适应 `320ms` 渐入渐出**（`ok/ui/qt/kit/motion.py`）：新增 `PAGE_HEAVY_FADE_DURATION = 320` ms，涉及重页面（`cache_snapshot=True` 或单次快照 `>= 8ms`）时过渡更柔和细腻，轻量页面保持 `260ms` 干脆响应。
  - **`_FrameClock` 帧率上限提至 `165 Hz`**（`ok/ui/qt/kit/spring.py`）：将刷新上限由 `120 Hz`（`8ms`）放宽至 `165 Hz`（`6ms`），在高刷屏上让平移胶囊、开关、按压微交互及窗口化渐变更跟手（闲置仍 `0%` CPU，任务运行时自动让路）。

## 4.0.3-beta.7 (2026-12-30)
- 角色代码左平移/右渐变与视口 diff、自动打本快照缓存/空闲预热/行隐藏优化测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **角色代码左栏平移胶囊 + 右栏 SIMD 渐变 + 视口级差异高亮**（`src/plugins/character_code/tab.py`）：恢复 `team_list` 底层圆角胶囊平移（`_TeamListRowIndicator`，`150ms RectSpring` + 纵向拉伸，`item:selected` 透明底不遮圆点与文字，支持筛选隐藏与滚动紧贴且不打断平移）；右栏 `editor_frame` 挂载 `_CodeCrossfadeOverlay`（`220ms smoothstep` SIMD 交叉渐变，切队/切人同步生效、1:1 高分屏对齐、取消未保存弹窗时跳过）；新增 12 槽 diff 缓存并推迟未缓存 diff 至渐变后（`280ms`，修复 `_editor_text_changed` 覆盖 `_defer_diff`），高亮改为**仅视口可见行**（`3,000` 行差异应用仅 **`4.64ms`** / `37` 条选区，缓存切人 `96.1ms` 即时呈现）。
  - **自动打本重页面快照缓存 + 启动空闲预热 + 行隐藏复用 + 懒加载**（`ok/ui/qt/kit/motion.py`、`ok/ui/qt/MainWindow.py`、`src/gui/EndgameTab.py`）：新增 opt-in 脏标感知 LRU 快照缓存（最多 `2` 页，换肤/缩放/变更自动失效）并在 `MainWindow._warmup_next_page()` 空闲预热（首切 **`154.0ms → 45.1ms`**，复切 **`14.9ms`**，快 **`10.3×`**）；`plan_table` 改为 `setRowHidden()` 保留全部 `PickCombo`/`ComboBox` 存活（`matrix → tower` **`162.94ms → 28.18ms`**、`wastes → matrix` **`15.54ms`**、复切 `wastes` **`78.75ms → 23.18ms`**）；折叠态跳过 `41` 行 / `164` 个 `excluded_table` 节点构建；`_deferred_replan` 推后至 `320ms`（避免渐变中途卡顿）；`_on_mode_changed()` 批量化更新；`showEvent()` 仅同步当前玩法并复用 `Button._icon_source` 与 `not isHidden()` 做差量守卫。

## 4.0.3-beta.6 (2026-12-30)
- 修复 Windows 高分屏（`1.5×` DPR）切页/弹窗渐变时「先变大再缩回」问题测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复 `_CrossfadeBlender` 高分屏 `1.5×` 缩放错位**（`ok/ui/qt/kit/motion.py`、`ok/ui/qt/kit/dialogs.py`）：`4.0.3-beta.5` 将物理像素尺寸的 `QImage` 强设为 `dpr=1.0` 并在 `paintEvent()` 调用 `painter.resetTransform()`；在真实 Windows HiDPI `QBackingStore` 下 Qt 仍保留设备级 DPR 缩放，导致渐变帧被放大 `1.5×`、结束时缩回正常尺寸。改为在 `_src_img`/`_dst_img`/`_out_img` 保留实际控件 `eff_dpr` 并移除 `painter.resetTransform()`；已在真实 `windows` QPA（`DPR=1.5`）逐像素验证偏移切页、`12px` 圆角裁切与弹窗开合严格 1:1 对齐（`max=0`，中位数 `4.44ms/帧`）。

## 4.0.3-beta.5 (2026-12-30)
- 全局渐入渐出切页动效 & SIMD 加速不透明 `Dialog` 工坊/弹窗交叉渐变测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **全局换页统一改为 `260ms smoothstep` 渐入渐出**（`ok/ui/qt/kit/motion.py`）：`AnimatedStackedWidget._uses_fade()` 对所有可过渡页面启用对称零弹性交叉渐变，覆盖主侧栏及 `TasksPage`/`OtherTab`/`RecorderTab`/`ToolboxTab` 全部子页切换（保留 `skip_transition`/`WA_NativeWindow`/`graphicsEffect()`/`should_skip_motion` 守卫与页内 `SlidingIndicator`/`TabStrip("pill")` 微交互）。
  - **新增 `_CrossfadeBlender`（`cv2.addWeighted` SIMD 加速混合）**（`ok/ui/qt/kit/motion.py`）：绕开 Qt 6 在 `1.5×` DPR 下 `setOpacity()` 的性能断崖（`1200×800@1.5×` **`13.67ms → 3.52ms/帧`**，`1920×1080@1.5×` **`30.60ms → 7.63ms/帧`**，快 **`4.0×`**；无 `cv2`/`numpy` 时自动回退纯 Qt）；无圆角裁剪时启用 `WA_OpaquePaintEvent`，主窗体 `12px` 圆角仍保留抗锯齿裁切；支持 `start_from()` 中途无跳变反向续接，结束后立即释放缓冲（闲置 `0 MB`）。
  - **全仓库 `Dialog`（含角色代码工坊/路线工坊）升级为不透明双帧交叉渐变**（`ok/ui/qt/kit/dialogs.py`、`ok/ui/qt/kit/surface.py`）：`show()` 前一次性抓取 `_bg_pix`（以 `sidebar` 色垫底兼容 Mica/Acrylic），预合成终帧 `_end_pix` 并开启 `WA_OpaquePaintEvent` 遮蔽 live `self.panel`，彻底消除底层主窗体每帧重画与 `10px` 逐像素位移步进（`220ms` 渐入 / `170ms` 渐出 `smoothstep`；`1200×800@1.0×` **`5.60ms → 0.43ms/帧`**、`1200×800@1.5×` **`15.80ms → 3.52ms/帧`**）；关闭时重抓面板以保留滚动/筛选画面并在关闭/缩放/换肤时释放缓存；`paint_ambient_shadow()` 默认 `smooth=False`（高 DPI 阴影绘制快 `4.3×`，平均像素差仅 `0.087/255`）。

## 4.0.3-beta.4 (2026-12-30)
- 工坊/弹窗/气泡动效提速 `4.7×` 与角色代码页渐入渐出精细化调整测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复阴影 LRU 缓存 `100%` 击穿**（`ok/ui/qt/kit/surface.py`、`ok/ui/qt/kit/popover.py`）：`paint_ambient_shadow()` 新增 `opacity: float = 1.0` 参数，缓存键固定为满值 `alpha`、改用 `painter.setOpacity()` 淡入淡出（16 帧阴影缓存命中从 `0/16` 升至 `15/1`、`122.78ms → 49.59ms`；`Popover` 10 帧命中 `9/1`）。
  - **`Dialog` 开合快照化与工坊表格防重排**（`ok/ui/qt/kit/dialogs.py`、`src/plugins/character_code/tab.py`）：开关动画期间以单次 `QPixmap` 快照 + `setMask` 替代每帧 `panel.move()` 重画重型子控件树，关闭切至 `SPRING_MICRO` 干脆收口并同步 spring 状态（50 行工坊 `Dialog` 16 帧总耗时从 `307.85ms / 19.24ms` 每帧降至 **`65.23ms / 4.08ms`** 每帧，快 **`4.7×`**）；`PolishedWorkshopDialog._update_table()` 包裹 `setUpdatesEnabled(False)` 避免批量改按钮时反复重排。
  - **角色代码页渐入渐出精细化**（`ok/ui/qt/kit/motion.py`）：`_uses_fade()` 收敛为仅**进入** `transition_style == "fade"` 页面时启用，离开角色代码页切回其它页完整恢复原有滑动动效；曲线由过冲偏快的 `200ms ease-out cubic` 调整为对称 **`260ms smoothstep`**（`3t² − 2t³`，`130ms` 精确处于 `50%`），页内全部既有动效完整保留。

## 4.0.3-beta.3 (2026-12-30)
- 测试版更新检测逻辑修复测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复预发布版本号比较失效**（`pyappify/versions.py`）：`is_greater_version()` 改为优先使用同文件已有的 `version_tag_key()`（支持 `alpha < beta < rc < release` 与 `.N` 序号，与启动器 Rust 规则一致），解决 `4.0.3-beta.2` 与 `4.0.3-beta.1` 因纯数字解析抛 `ValueError` 返回 `False`、导致界面误报「无可用更新」且更新按钮置灰的问题；非标准 tag 保留纯数字回退。
  - **增强 `UpdateCard` 与启动对比容错 + 开关自动重检**（`ok/ui/qt/about/UpdateCard.py`、`ok/ui/qt/util/pyappify_startup.py`）：优先调用内置 `ok.util.version.compare_versions()`（回退至 `pyappify.is_greater_version`），兼容旧版启动器注入模块并修复重启后「已更新」判定；页面可见且非忙时切换「检查测试版本」开关立即自动刷新版本列表。

## 4.0.3-beta.2 (2026-12-30)
- 悬浮大地图精简版 OpenCV 闪退修复 & 角色代码页无弹性交叉渐变测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复悬浮大地图启动即崩**（`src/mapoverlay/look.py`）：内置精简版 `ok-opencv-minimal 5.1.0` 不含光流模块（`cv2.OPTFLOW_USE_INITIAL_FLOW` / `cv2.calcOpticalFlowPyrLK`），新增 `HAS_OPTFLOW` 安全探测并在缺失时跳过光流跟踪（修复连续 4 次 `AttributeError` 闪退）。悬浮大地图主体、8 条预装路线、路线工坊与 `Alt+J` 完全恢复正常；默认关闭的测试功能「画面里的光标」自动降级为仅指左右方向（`sure=False`）。
  - **角色代码页无弹性渐变动效**（`ok/ui/qt/kit/motion.py`、`src/plugins/character_code/tab.py`）：为内容较多的「角色代码」页启用 `transition_style = "fade"`，以 `200ms` 单调 `ease-out cubic` 不透明双层 `QPixmap` 快照交叉渐变（复用全局 `frame_clock`，零弹性、零闪黑、零透底发灰、零 `QGraphicsOpacityEffect`、动画期零重排重绘、支持中途打断续接）替代原 `14px` 垂直弹性位移；其余页面保留原动效不变。

## 4.0.3-beta.1 (2026-12-30)
- 双上游全量增量同步（`okww v4.0.2 → v4.0.3`、`ok-script 3.0.35 → 3.0.37`、`coco-ww v4.0.11 → v4.0.15`）+ 本地 P1/P2/P3 日志修复测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **`ok-script 3.0.35 → 3.0.37`（12 个 `ok/` 文件三方精确合并）**：WGC 静默会话重开与 SDR 跳过 HDR 回退（`#170`）；ADB 刷新失败与 PC/浏览器发现解耦及 `request_close_captured_window()`（`#174`）；一次性任务报错尊重显式退出（`#177`）；子会话桌面已连接时重试拉起 agent 与 `AGENT_TIMEOUT_SECONDS=300`（`#178`，保留 Apple-design `child_session_tab`）；浏览器指针锁定模式与分步移动（`#159`，保留 WebRTC 退避日志与 `back()` `down_time=0.08`）；自定义配置编辑器 `editor_factory`/`on_form_ready()`（`#168`，保留 `optionChip`/`keycapEdit`）。
  - **`okww v4.0.2 → v4.0.3`（75 个新增 + 14 个更新 + `coco_annotations.json` 无损增量 + 5 语种 `i18n`）**：修复 `GardenTask` 周常游历值与 6000 上限、`CultivationTask` 末卡截断与 `game_lang`、`DailyTask` `game_lang`、`BaseWWTask` F2 强敌/战歌定位（保留 `_find_best_feature`）、`TacetTask` `[1, 4, 5, 5, 7]` 新联邦首组偏移（保留页签重试）、`ChangeEchoTask` 勾选框暗像素比及 `EnhanceEchoTask` 不清空共享 `screenshots/`；新增 `MainQuestTask` 自动主线（+22 个 `quest_*.py`）、`boss_picker.py`/`TargetEditor.py`（4C 头像选择、重启保留 `#1998`、芬莱克拾取）、`guide_targets.py`/`GuideTargetPicker.py`（图标多选聚落/单选无音区）、`standard_fusion.py` 手动标准融合、`cloud_restart.py` 云游戏 4C 出错重启（默认 `0`）与 `Mouse Lock Mode`（保留 `2560x1440`）。
  - **`coco-ww v4.0.11 → v4.0.15`（110 个新增 + 9 个更新）**：自动矩阵 S3 适配与场地守卫（`formation.py` 保留两阶段快筛并新增 `rank_circle`/`Baizhi.png`/`card_boosted`/`buff_tab`、`matrix_affixes.py`、`matrix_model.py`、`MatrixTask.py` 保留 `build_overrides_with_fallback`/`walk_to_marker`/`load_chars` 并改在角色列表读金色箭头强化、`TowerTask.py`/`WastesTask.py` 新增 `check_screen`/`in_arena`/防误点「重新挑战」）；4C 副本重开（`FarmEchoTask.py` 使用 `self._boss_profile()` 兼容头像选择）；新增「其他 → 悬浮大地图」+ 预装 8 条路线 + 路线工坊 + 画面光标（测试中，`src/mapoverlay/mouse.py` 已适配 `src.plugins.axis_recorder`）；`ok/ui/qt/kit/inputs.py` 补齐退出拆卸 `_drop_wheel_filter()` 与非 16:9 提示 `hint`。
  - **本地 P1/P2/P3 日志修复**：`TowerTask.open_book_periodic()` 新增 `in_realm()` 离境守卫并对齐云端去 `Alt`/`0.08s` 流程；`BaseCombatTask` 对 `is_con_full` 溢出警告加 `5.0s` 节流（保留面积法 `count_rings`）；`matrix_cards.py` 支持解析海维夏词条（`unknown=()`）；修正中文 `ok.po`/`ok.mo` 错别字「按键设置是否正确!」。

## v4.0.2 (2026-12-30)
- 正式版发布：汇总 `4.0.2-beta.1` 并合入角色代码工坊崩溃修复、阵亡队友切换兜底与内置莫宁补协奏优化（触发 GitHub Actions CI 构建便携包）：
  - **修复角色代码页「工坊」必现崩溃**（`src/gui/CharacterCodeTab.py`）：补回缺失的 `import threading`，消除 `_open_workshop()`（原异常还会导致工坊按钮永久置灰）与 `_import_workshop_code()` 的 `NameError` 崩溃。
  - **阵亡队友切换自动兜底**（`src/task/BaseCombatTask.py`）：新增 `_is_char_portrait_dead()` 读取 `box_char_{i+1}` 内圈（`25%–75% × 28%–72%`，跨 1080p/2K/4K 自适应，经 24 个实拍槽位零误判校准），以 `mean_chroma < 4.0 and p90 < 6.0` 识别阵亡纯灰头像。在 `switch_next_char()` 中仅当目标超过 `2.0s` 未切出且连续 `2` 帧纯灰时自动改切其余存活队友（全队只剩当前角色时就地继续战斗），不再干等 `10s` 崩成 `failed switch chars`；同时为 `if switch_to.wait_switch():` 分支补齐 `10s` 超时保护。
  - **内置莫宁补协奏循环优先放 `R`**（`src/char/Mornye.py`）：在空中重击后的 `2s` 补协奏循环中补上 `self.check_combat()` 与 `self.click_liberation()` 优先释放，并在已满协奏或被击飞时跳过补放 `click_echo(duration=0.2)`。
  - **汇总 `4.0.2-beta.1`**：浏览器 `BrowserInteraction.back()` `80ms` `ESC` 防云游戏吞键、终端菜单右上角 `X` 关闭兜底（`(0.942, 0.058)`，上限 `2` 次）、云游戏 `mode=browser` 诊断日志、云游戏 `openF2Book()` 去 `Alt` 改走终端 OCR `索拉指南`、`wait_book()` 阈值 `0.3 -> 0.5`、`_find_best_feature()` 消除多别名 `too many 2` 刷屏、`TacetTask` 侧边栏漏点重试（兜底 `(0.04, 0.297)`）与 `use_stamina()` 日志明确化。

## 4.0.2-beta.1 (2026-12-30)
- 云游戏 `ESC` / `F2` / 无音区标签点击可靠性与 `too many` 刷屏修复测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **延长浏览器 `ESC` 按键时长**（`ok/device/interaction_methods/browser.py`）：重写 `BrowserInteraction.back()` 为 `down_time=0.08`（由 `20ms` 拉长至 `80ms`），避免 WebRTC 云游戏帧边界吞掉 `ESC`（战斗热键保持 `20ms`）。
  - **终端菜单右上角 `X` 关闭兜底与诊断改进**（`src/task/BaseWWTask.py`）：在 `is_main()` 中新增 `_has_esc_menu_close_button()` 与 `ESC_MENU_CLOSE_POS = (0.942, 0.058)`（上限 `2` 次），当已处于终端菜单（`esc_setting >= 0.75`）但按 `ESC` 未能关闭时直接点击右上角 `X` 恢复大世界，避免 `claim_mail()` 卡死 `20s` 超时跳过邮件；`_diagnose_main_hud()` 在云游戏模式下输出 `mode=browser browser_hwnd=<hwnd>`；`use_stamina()` 改为打印 `current={current}, total={total}`。
  - **云游戏 `openF2Book()` 去 `Alt` 化与 `wait_book()` 提阈值**（`src/task/BaseWWTask.py`）：云游戏按 `book_key` 使用 `80ms` 长按并改为 `wait_until(not in_team_and_world)` 响应等待；未打开时浏览器改走 `_open_book_from_terminal()`（按 `ESC` → OCR `索拉指南`/多语言标题 → 点击图标上方），消除 `Alt+Click` 导致 `Alt` 浮层滞留与 `找不到boss列表`；PC 端对齐 `Alt` 时序（`0.15s`/`0.1s`）与实测坐标 `(0.7745, 0.0471)`；`wait_book()` 阈值从 `0.3` 提高至 `0.5`（拦截 `0.31` 垃圾误配，远低于真实最低分 `0.70`）。
  - **消除多别名 `too many 2` 刷屏**（`src/task/BaseWWTask.py`）：新增 `_find_best_feature()`，替换 `click_dialog_right_button()`、`click_dialog_left_button()`、`click_skip_dialog_confirm()` 与 `click_on_book_target()` 的多候选 `find_one()` 调用（保留单模板真重复警告）。
  - **无音区侧边栏漏点重试**（`src/task/TacetTask.py`）：`openF2Book("gray_book_boss")` 后先用 `get_stamina(time_out=2.5, screenshot_on_fail=False)` 快检，未读到体力时立即重点击 `gray_book_boss`（兜底坐标修正为 `(0.04, 0.297)`，不再使用旧版 `(0.04, 0.4)`），随后再执行完整 `10s` 读取。

## v4.0.1 (2026-12-29)
- 正式版发布：汇总 `4.0.1-beta.1`～`4.0.1-beta.3` 并合入 **31 个源码文件**的三批行为代码全面排查修复（触发 GitHub Actions CI 构建便携包）：
  - **核心任务执行与取消安全**（`ok/task/task.py`、`ok/task/TaskExecutor.py`、`src/task/BaseWWTask.py`、`src/task/BaseCombatTask.py`、`src/combat/CombatCheck.py`、`src/combat/AxisWatch.py`）：
    - `send_key_up()` / `mouse_up()` 改为先释放按键再 `reset_scene(check_enabled=False)`，修复停止任务时 `finally:` 抬键失效；`.frame`/`.sleep()` 改抛 `FinishedException()` 替代 `sys.exit(0)`，修复暂停恢复符号反写、负超时/`wait_condition()` 边界并透传 `TaskDisabledException`/`FinishedException`。
    - 为 `do_walk_to_box`（修复误抬 `Dodge Key` 并复位 `running=False`）、`walk_to_yolo_echo`、`send_key_and_wait_f`、`run_until`、`_navigate_based_on_angle`、`open_esc_menu`、`openF2Book` 补全 `try...finally` 抬键；加固月卡检测（重入守卫、提前置 `next_day=True`、`super().sleep()`、`hasattr(self, 'in_combat')`、`hour % 24`）、`in_realm()`/`in_world()`、`ensure_main()`（`_update_seen` 上限 3 轮、关暂停菜单绕过云端 `BackBrake`、尊重 `esc=False`）；修复 `BaseCombatTask` `in_liberation` 残留与状态重置、`CombatCheck` 熊声骸双 `esc` 门控与月卡退出分支、`AxisWatch` 守护线程异常不再永久退出。
  - **日常、刷本与声骸循环修复**（`src/task/SkipBaseTask.py`、`ChangeEchoTask.py`、`RedeemCodeTask.py`、`GardenTask.py`、`TacetTask.py`、`DomainTask.py`、`DailyTask.py`、`EnhanceEchoTask.py`、`MergeEchoTask.py`、`FiveToOneTask.py`、`FarmEchoTask.py`、`FarmMapTask.py`）：
    - 为 `try_click_skip()`（5 次 / 2.5s）、`GardenTask`（补 `import time`、1800s / 120 次停滞 / 10 次重开、修 `is_garden_done()` 与 `not_interested[-1]`）、`TacetTask` 缺领取框 `esc_cancel()`（3 次）、`EnhanceEchoTask` 调谐弹窗（10 次且解析不足保守保留）、`MergeEchoTask`/`FiveToOneTask` 融合循环（200 / 100 + 弹窗文字校验 + `after_sleep`）及 `FarmEchoTask`/`FarmMapTask` 拾取与脱困加上限（接回 `self.stars = sort_stars(...)`、不吞 `CharDeadException`、透传 `TaskDisabledException`、海之女移除盲按 `esc`）。
    - 修复 `ChangeEchoTask` 缺 `'失败声骸数量'` 必现 `TypeError`；统一 `TacetTask`/`DomainTask` 体力守卫；移除 `DailyTask` 过期 `nightmare_task.ensure_main` 猴子补丁；修复 `RedeemCodeTask`（`ctrl+a` `try...finally`、`input_text`、收窄 OCR 正文框、仅记成功码、复用 `DailyTask.claim_mail()`）。
  - **自动打本、多账号、触发器与角色修复**（`src/task/TowerTask.py`、`MatrixTask.py`、`WastesTask.py`、`MultiAccountDailyTask.py`、`AutoCombatTask.py`、`MouseResetTask.py`、`src/char/{BaseChar,Zani,Carlotta,Changli,Augusta,Phoebe,ShoreKeeper}.py`）：
    - `TowerTask`/`MatrixTask`/`AutoCombatTask` 补齐 `TaskDisabledException` 透传与 `None` 守卫，`TeamChangedException` 后补 `load_chars()`；修复 `MatrixTask` 错子模式结算退出/`on_result_page()`/`read_boosts_once()` 停止行为、`WastesTask` 破坏性文本与安全 `keep_new_record()`、`MultiAccountDailyTask` 登出复位与下拉失败中止、`MouseResetTask` 复检 `enabled` 与后台 `4Hz` 降频。
    - 修复 `BaseChar`、`Zani`（`click_liber2` 10s 硬上限与 `finally`）、`Carlotta`（3s 上限、抬 `'w'`、`== -> =`）、`Changli`/`Augusta`（`finally` 复位）、`Phoebe`（5s 上限、`finally`、FFT `frequncy`、`<=`）与 `ShoreKeeper`（`click_resonance()[0]`）中的卡键、死分支与无上限循环。
  - **汇总 `4.0.1-beta.1`～`4.0.1-beta.3`**：`ensure_main()` 暂停菜单误开守卫、`64×36` `A ↔ B` 往返/静止/`12` 次硬上限与 `_diagnose_main_hud()` 诊断截图；15 秒插件风险提示可选持久化「不再提示」（`skip_import_warning`）；GitHub 插件按域名独立路由缓存（`_prefer_direct_by_host`）、`github.com` 网页版 `expanded_assets` 自动回退与 `PluginTab` 错误日志。

## 4.0.1-beta.3 (2026-12-29)
- GitHub 插件网页版 Releases 自动回退与按域名独立路由缓存测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **按域名独立缓存可用路由**（`ok/core/plugins.py`）：将全局 `_prefer_direct` 替换为 `_prefer_direct_by_host`，解决 `api.github.com` 与 `github.com` 在分流代理网络下可达性相反时相互干扰的问题。
  - **新增 `github.com` 网页版 Releases 自动回退**（`ok/core/plugins.py`）：当 `api.github.com` 遇到代理 `403` 限流与直连超时时，自动改走 `releases/latest`（`allow_redirects=False` 仅取跳转头）→ `releases/expanded_assets/<tag>` 提取 `.okscript`/`.zip` 资产（兼容仓库名大小写与仅含预发布仓库），彻底绕开 API 限流。
  - **超时收紧与重试优化**（`ok/core/plugins.py`）：API 超时收紧为 `(6, 12)`、网页 `(6, 15)`、下载保持 `(10, 30)`；支持单次瞬断（`10054`）额外重试，同时跳过 `HTTPError`（`403`）的多余重试。已实网验证 `Ryshcyn/ok-cube-duel` `1.2.5` 端到端下载与清单校验通过。

## 4.0.1-beta.2 (2026-12-29)
- 插件安装体验与 GitHub 插件下载连通性修复测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **15 秒插件风险提示支持可选「不再提示」**（`ok/ui/qt/common/config.py`、`ok/ui/qt/widget/ImportWarningDialog.py`、`ok/ui/qt/plugins/PluginTab.py`、`ok/ui/qt/tasks/EditTaskTab.py`）：在 `configs/ui_config.json` 新增 `skip_import_warning`（默认 `false`，兼容旧配置）；弹窗新增默认不勾选的多语言「不再提示」复选框（保留首次 15 秒倒计时与风险确认，仅勾选并点击确认后才保存）；本地 ZIP、GitHub 安装、插件更新与 `.okscript` 导入统一收口至 `ImportWarningDialog.confirm_import()`。
  - **GitHub 插件下载自动代理/直连双路回退与错误留痕**（`ok/core/plugins.py`、`ok/ui/qt/plugins/PluginTab.py`）：统一添加 `User-Agent: ok-ww`；遇到 `ConnectionError`（含 `10054` 远程主机关闭连接）、`Timeout`、`SSLError`、`ChunkedEncodingError` 及 `HTTP 403/429/5xx` 自动在系统代理与直连间切换重试（并缓存当前进程可用通道 `_prefer_direct`，支持下载中途断流覆盖重下；`404`/`401` 快速失败，显式 `session` 保持原样）；在 `PluginTab._job_finished()` 补全 `logger.warning` 错误日志。

## 4.0.1-beta.1 (2026-12-29)
- 修复 `ensure_main()` 无限连按 `ESC` 死循环与补齐 HUD 诊断测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **暂停菜单误开守卫**（`src/task/BaseWWTask.py`）：按 `ESC` 前后检测 `esc_setting`（`threshold=0.75`，`variance=0.006`）。若从 3D 大世界误按打开终端菜单，立即再按 1 次 `ESC` 干净关闭并重检 `in_team_and_world()`：瞬时延迟直接恢复；连续 2 次仍未认出队伍 HUD 则干净关回大世界、输出完整诊断与截图并抛出 `CannotFindException` 中止（不再在 `LOGIN_TIMEOUT=600s` 下盲按最多 300 次）。若启动时本身开着菜单则正常关闭不误判。
  - **`A ↔ B` 往返守卫、静止暂停与硬上限**（`src/task/BaseWWTask.py`）：按 `ESC` 前采集 `64×36` 灰度缩略图，检测双画面往返（如「终焉矩阵/险境强袭 ↔ 离开确认弹窗」）在第 4 次按键前中止；连续 `4` 次画面无变化暂停按键（变化后自动恢复）；盲按硬上限 `12` 次（云游戏 `BackBrake` 拦截不误计，登录/月卡/重连/点击空白处有进展自动清零）。
  - **全量 HUD 诊断日志与单次截图**（`src/task/BaseWWTask.py`）：`_diagnose_main_hud()` 自动记录分辨率、`hwnd_visible`、窗口/客户区坐标尺寸及 `char_1/2/3_text`、`esc_setting`、`world_earth_icon` 在 `±2%` 搜索框内的最高分、`(dx, dy)` 偏移与缩放比例（循环/暂停时附带 OCR 摘要），单次 `ensure_main()` 仅存 1 张 `ensure_main_hud_miss` 截图。

## v3.9.49 (2026-12-28)
- 正式版发布：汇总 `3.9.49-beta.1`、`3.9.49-beta.2` 并修复表格列宽坍缩与浅色模式缺少上沿描边问题（触发 GitHub Actions CI 构建便携包）：
  - **修复表格表头配置丢失与窄窗适配**（`ok/ui/qt/kit/table.py`、`src/gui/EndgameTab.py`）：
    - 修复 `style_item_view()` 替换为圆角 `_TableHeader` 时丢弃每列 `sectionResizeMode`、`sectionSize`、隐藏状态及表头属性的问题，恢复 `EndgameTab.plan_table`、`excluded_table` 及 `AxisRecorderTab.{table, lap_table, compare_table}` 铺满拉伸布局（不再全部缩成 `100px` 挤在左侧）；
    - 将 `PICK_COMBO_CHARS` 调整为 `16`（全名仍保留于悬停提示与选轴面板），确保默认 `1200×800` 窗口下零横向滚动（`vp=870`：`[156, 145, 278, 0, 185, 106]`、`hbar_max=0`；宽窗 `vp=1070`：`HINT=306`、`hbar_max=0`）。
  - **修复浅色模式控件缺少上沿描边**（`ok/ui/qt/kit/qss.py`、`src/plugins/character_code/tab.py`）：
    - 浅色模式下将 `card_specular` / `spec_line` 改为 `tokens["border"]`，`button_specular` / `float_specular` 改为 `tokens["border_strong"]`，彻底消除白底 `Button`、`Card`、`Popover`、`Toast`、`DialogPanel`、`RunBar` 及角色立绘框顶部描边被白色高光抹掉的问题（深色模式保留微光高光边）。
  - **PC 无边框 2K 自动适配与退出报错修复（来自 `3.9.49-beta.1`）**：显式选择 `2560x1440` 或 `--resize` 时若仅因窗口边框超屏则自动无边框居中缩放（`2560×1600` 屏放至 `(0, 80)`）；`destroyed`/`aboutToQuit` 自动卸载全局事件过滤器，消除退出时数千行 `eventFilter` `RuntimeError` 噪音。
  - **零闪黑切页流畅度与深度性能优化（来自 `3.9.49-beta.2`）**：`AnimatedStackedWidget` 透明安全单张 `QPixmap` 快照平移（`1.5×` DPI `0.80–0.86 ms/帧`，`5.3×–8.4×` 提速，21 组验证 `diff=0.00%`、`flash=(0/0)`）、单全局懒挂载 `_TouchScrollEventHub`（桌面鼠标 `0` 全局开销）、`LazyPage` 单次滑入与空闲预热、`KitWindow` Mica 裁剪、`NavItem` 图标缓存、`EndgameTab` 延后重排与差异更新。

## 3.9.49-beta.2 (2026-12-28)
- 零闪黑切页流畅度与深度 UI 性能优化测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **零闪黑快照切页**（`ok/ui/qt/kit/motion.py`）：`AnimatedStackedWidget` 改用透明安全单张 `QPixmap` 快照平移（复用 `CollapsiblePane` 的 `has_own_bg` / `DrawChildren` 规则并裁剪左上 `12px` 圆角），滑动期用 `setMask(QRegion(-1, -1, 1, 1))` 屏蔽实时控件重绘（零 `hideEvent`/`showEvent` 误触发、零重影、防 `resizeEvent` 竞态）；`1.5×` DPI 单帧提速 **`5.3×–8.4×`**（普通设置页 `4.58 -> 0.86 ms/帧`、`EndgameTab` `6.87 -> 0.82 ms/帧`、`AxisRecorderTab` `6.08 -> 0.80 ms/帧`），`light/none`、`light/acrylic`、`dark/acrylic` × 7 真实页全量 `diff=0.00%`、`flash=(0/0)`。
  - **单全局懒挂载触控过滤中心**（`ok/ui/qt/util/touch_scroll.py`）：将所有标签页各自的 `QApplication` 事件过滤器合并为单个 `_TouchScrollEventHub`，仅在 `QScroller` 进入拖拽/滚动时挂载、空闲/销毁/退出立即卸载，配合 `O(1)` 事件类型快路径，桌面鼠标用户全局 `eventFilter` 开销降为 **`0`**（`EndgameTab.show()` 调用数 `36,195 -> 3,237`、`0.043s -> 0.012s`）。
  - **`LazyPage` 单次滑入与空闲预热**（`ok/ui/qt/MainWindow.py`）：消除首次点击设置/配置/模板页「先空滑 → 卡顿 → 二次滑」，改为先亮侧栏再单次构建滑入（中途切走自动取消），并在启动空闲期逐个预热设置与全局配置页。
  - **背景裁剪、图标缓存与打本页去抖**（`ok/ui/qt/kit/window.py`、`ok/ui/qt/kit/navigation.py`、`src/gui/EndgameTab.py`）：`KitWindow.paintEvent()` 按 `event.region() ∩ _mica_region()` 跳过被 `ContentLayer` 遮挡的约 `78%` Mica 填充；`NavItem` 图标按 `(selected, dpr)` 缓存；`EndgameTab` 缓存重排延后 `180ms` 且 `_show_plan()` 跳过无变化的单元格写入。

## 3.9.49-beta.1 (2026-12-28)
- PC 端无边框 2K（`2560×1440`）自动适配与退出 `eventFilter` 递归报错修复测试版（不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **PC 端 2K 无边框自动回退**（`ok/util/win32_window.py`、`ok/util/window.py`、`ok/device/capture_methods/hwnd_window.py`、`ok/core/start_controller.py`、`ok/util/GlobalConfig.py`、`i18n/zh_{CN,TW}`）：
    - 新增 `get_window_frame_size()`（通过 `AdjustWindowRectExForDpi` 无闪预估带边框尺寸）与 `hide_title_bar()`（保存原 `style`/`exstyle`、移除边框/标题栏/最大化并设 `WS_POPUP`，用 `_to_signed_long()` 避免 `pywin32` 溢出）；升级 `show_title_bar()` 无损恢复原样式。
    - 升级 `HwndWindow.try_resize_to(..., borderless_sizes=None)`：显式指定目标分辨率（如 `Auto Resize Resolution = 2560x1440` 或 `--resize`）仅因窗口边框超屏时（如 `2560×1600` 屏上 `2582×1496` 溢出 `22px`），自动切换为**无边框**居中缩放（`(0, 80)` 不遮挡任务栏）；无边框缩放失败时自动回退至下一个可容纳的窗口化分辨率；默认 `Auto` 行为保持不变。
    - 同步更新 `Auto Resize Resolution` 设置提示与繁简 `.po`/`.mo`（`70/70`）。
  - **退出时 `eventFilter` 链式 `RuntimeError` 修复**（`ok/ui/qt/util/touch_scroll.py`、`ok/ui/qt/tasks/mouse_buttons.py`）：
    - 在 `destroyed` / `aboutToQuit` 时自动断开信号并卸载 `QApplication` 全局事件过滤器，增加 `QApplication.closingDown()` 守卫与防重复安装，`GlobalMouseButtonFilter.eventFilter` 直接返回 `False` 替代 `super().eventFilter()`，彻底消除退出时的数千行递归报错噪音。

## v3.9.48 (2026-12-27)
- 正式版发布：汇总 `3.9.47-beta.1` ~ `3.9.48-beta.6` 全部改进，新增 **2560×1440（2K）分辨率完整支持与自动调整选项**，并完成新增「其他 → 抽卡记录」页面的 Apple-design 动效与布局精修（触发 GitHub Actions CI 构建便携包）：
  - **2560×1440（2K）支持与修复**：
    - 云游戏 `Screen Resolution` 新增 `'2560x1440'`（`config.py`、`src/cloud_compat.py`）；基本设置 `Auto Resize Game Window` 下新增联动子选项 **`Auto Resize Resolution`**（自动 / `2560x1440` / `1920x1080` / `1600x900` / `1280x720`，含 `zh_CN`/`zh_TW` 翻译与窗口化 2K 尺寸提示）；跑轴录制预设新增 `'2K 2560×1440'`（`src/plugins/axis_recorder/media.py`）。
    - 修复 `src/task/BaseCombatTask.py` 协奏面积 `con_full_size` 跨分辨率错配 Bug（新增 `_con_full_size_meta` 与 `_con_full_size_by_res`，100% 保留面积法 `count_rings`，消除 `1080p ↔ 2K` 误判 99% 满协奏）。
  - **新增「其他 → 抽卡记录」Apple-design 精修**（`src/gui/{OtherTab,GachaPanel,GachaForecast,GachaManual}.py`）：
    - `OtherTab`：改用动态图标名 `'grid'`（随主题重绘）与 `AnimatedStackedWidget` 容器。
    - `GachaPanel`：`Bar` 接入 `SPRING_FLUID` 平滑过渡；`PoolButton` 补齐悬停/按压/选中弹簧、仅键盘焦点环、`RoundCap` 圆环与 `11px` 辅助字；头部按钮保持单行零裁切（实测 `889px` 对齐）；`_clear()` 补 `setParent(None)`；全量关键数字启用 OpenType `tnum` 等宽数字。
    - `GachaForecast`：大数字启用 `tnum` 与负字距光学排版；`readable_text_accent()` 校准强调色文字对比度达 WCAG AA（浅色 **`4.91:1`**、深色 **`5.58:1`**）；`OddsCurve` 增加垂直渐变面积填充与圆头折线；`StepBars` 提升武器柱对比度。
    - `GachaManual`：手动补录列表包入 `260px` 有界平滑滚动区（20 条仍保持面板 `668×504`）、补 `setParent(None)`、补圆角描边补全弹窗与 `tnum` 数字。
  - **双上游同步与遗留修复（来自 `3.9.48-beta.6`）**：合入 `okww v4.0.2`（排除 `#1971` `measure_con_arc` 黑名单）、`ok-script 3.0.35`（含 `ContentLayer.hasHeightForWidth() -> False`）、`coco-ww` 预览（悬浮按键框后台/层级/`_in_team` 修复、`src/gacha/*`、`EndgameTab` 位置格警告图标、`RecorderTab` 芯片间距，跳过金色 `#F2C14E` 主题覆盖）及 2 条工坊翻译补齐（`70/70`）。
  - **Apple-design 全量UI/动效重构（来自 `3.9.47-beta.1` ~ `3.9.48-beta.5`）**：引入阻尼弹簧物理引擎 `spring.py`、空闲停表 `FrameClock`、玻璃材质与 9-Patch 柔影缓存 `surface.py`、通顶侧栏 + 单行 `52px` 顶栏与灵动运行岛，恢复原版 `FONT_FAMILY` 与 `600/700` 字重，重绘柔和 `Switch`，达成全量 WCAG AA 对比度与键盘焦点环/导航，修复弹窗重叠与 `CollapsiblePane` 展开黑闪，保持 `ConnectionPopover` 原有全高，完成异步工坊/工具箱、响应布局与 `shiboken6.isValid()` 生命周期守卫。

## 3.9.48-beta.6 (2026-12-27)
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

## 3.9.48-beta.5 (2026-12-27)
- 4 批 Apple-design 全面评估优化、WCAG AA 对比度校准、键盘无障碍与异步/响应布局测试版（共 42 个代码文件，`+1061 / -307`；不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **第一批 · 真 Bug 清零、后台止转与安全防护**：`CollapsiblePane` 展开途中反转复用活快照并保留速度；`Toast` 新增 `_drag_spring` 弹簧回弹、甩出滑出动画与拖离计时恢复；`StatusDot`/`ProgressRing` 最小化/失焦彻底移出 `frame_clock` 停转；`Switch` 修复像素动量投射、保留微回弹、实例焦点隔离并内缩焦点环；`UiConfig` 拆分 `motion_changed`（切动效不再重算 QSS/抓图淡入）；`MainWindow` 支持多屏负坐标；`child_session_tab` 修复引导面板展开及 `enabled` 矛盾文案；`RecorderTab` 修复「全部泳道」148px 错位、补齐打字快捷键守卫、对称收起抽屉、刷新主题色并给清空原图加 `danger=True`；`EndgameTab` 修复已排除表文案、`plan_table` 主题重绘、`special_icon` 按主题缓存及亮色漂泊者角标深字；`CharacterCodeTab` 移除 `hideEvent` 忽略弹窗、补 14 处 `dialog.deleteLater()`、删除/重置改 `danger=True` 并重跑差异高亮；`character_code/tab.py` 弹窗文本框联动主题、矮屏防裁切、删预设加危险确认；`MultiAccountConfigTab` 删账号加确认；`backup.py` 替换硬编码本机路径并捕获 `OSError`；补齐 `cards.py`/`inputs.py`/`Card.py`/`icons.py`/`config_editors.py`/`TemplateFactory.py`/`EditTaskTab.py`/`dialogs.py` 空值、禁用态、转义与 `parent=None` 防护。
  - **第二批 · WCAG AA 对比度、键盘导航与壳层质感**：校准暗色主按钮（`readable_accent(..., 4.5)`）、深浅 `text_tertiary`、亮色 `success`/`warning`、暗色关闭按钮（`#DC2626`）与 `RecorderTab` 对比度（全部 `>= 4.5:1`）；补齐 `Button`/`OptionCard`/`TabStrip`/`NumberBox`/`qss.py`/`Pill` 键盘焦点环、方向键、`accessibleName` 与 `tnum` 等宽数字；`ImportWarningDialog` 改为 `open()` 启表；`Popover` 边缘自动翻转、跟随缩放、失焦收起；`Dialog` 危险默认聚焦取消、关闭恢复焦点、途中重开平滑反转；`smooth_scroll.py` 遵守 `reduced_motion` 并清反向惯性；`table.py` 滚动条跟主题 + `install_scroll_edge`；`MessageWindow` 自适应滚动并隐藏最大化按钮；`MainWindow` 联动顶栏页标题；`RunBar` 同心 `30px` 高度、读取真实侧栏宽与省略号；`ConnectionPopover` 补运行中说明与状态语义统一（保持全高无 `QScrollArea`）；`LogPage` 双行工具栏、`Ctrl+F`/`Esc` 与可点击 `WARN`/`ERROR` 胶囊。
  - **第三批 · 异步 I/O、响应布局与空态**：`CharacterCodeTab` 工坊拉取/下载移至后台线程；`child_session_tab` 未连接跳过 COM 音频轮询；`EndgameTab` 筛选栏/海墟芯片栏改 `FlowLayout`（实测 `720px` 自动换行零重叠）；`EditTaskTab` 升级 `QSplitter`、模板树焦点与红底 `stop`；`TemplateTab` 双行头部与无匹配空态；`tasks_page` 详情头双层排版；`MarkUpWindow` 升级 `QSplitter`、提示换行与文件名省略；`RecorderTab` 防拖塌此刻栏并补 `Ctrl+F`/`Home`/`End`。
  - **第四批 · 一致性与生命周期加固**：下沉错误 `tone` 与 `QSplitter::handle` 至 `qss.py`，补 `tabular=True` 与 `Ctrl+S`，所有动态 `theme.changed` 图标刷新均加 `shiboken6.isValid()` 防析构报错守卫。

## 3.9.48-beta.4 (2026-12-26)
- 选轴/选人弹窗重叠、用人面板展开黑闪与游戏窗口弹窗高度回退修复测试版（共 5 个代码文件；不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **修复选轴/选人弹窗页脚与列表重叠**（`src/gui/EndgameTab.py`、`ok/ui/qt/kit/popover.py`）：清理旧筛选芯片/头像/预览头像时补齐 `hide() + setParent(None) + deleteLater()`，新建按钮/芯片立即 `.show()`；`Popover._activate_subtree()` 递归执行 `ensurePolished() + invalidate() + activate()`；列表改为弹性 `stretch=1` + `min/max` 限高（实测 `540/720/900` 共 `30` 组零重叠、页脚高度 `<=28px`）。
  - **修复 `CollapsiblePane` 快照展开黑闪**（`ok/ui/qt/kit/motion.py`）：替代会泄漏 Windows 深色 `QPalette.Window`（`#1e1e1e`）的 `self._content.grab()`，改用 DPR 对齐透明 `QPixmap` + `render()`（透明容器仅 `DrawChildren`，自带背景控件带 `DrawWindowBackground | DrawChildren`），实测 `EndgameTab` 用人面板与 `SettingGroup` 角点均为纯透明 `(0, 0, 0, 0)`，零黑闪。
  - **恢复 `ConnectionPopover` 完整高度**（`ok/ui/qt/shell/connection.py`）：回退 `3.9.48-beta.3` 引入的 `QScrollArea` 包裹，恢复 `3.9.48-beta.2` 原有完整展开高度（`520×624`）。
  - **加固 `OptionGroup.set_options()` 动态刷新**（`ok/ui/qt/kit/options.py`）：移除旧卡先 `hide()`，新建卡立即 `.show()`，避免可见弹窗刷新选项时测高过期。

## 3.9.48-beta.3 (2026-12-26)
- 字体回退与 4 批 UI 动效/响应/卡顿修复测试版（共 33 个代码文件；不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **字体回退**：恢复 `theme.py`、`qss.py`、`EndgameTab.py`、`RecorderTab.py` 与 `character_code/tab.py` 至原版 `FONT_FAMILY`（`Segoe UI Variable Text` → `Segoe UI` → `Microsoft YaHei UI` → `PingFang SC`）及 `600/700` 字重；保留重绘后的柔和 `Switch` 开关与 `RecorderTab` 小地图淡出防崩溃修复。
  - **第一批 · 共享时钟与卡顿修复**：`spring.py` 适配活动窗口所在屏刷新率；`feedback.py`（`StatusDot`/`ProgressRing`）与 `smooth_scroll.py` 并入共享 `frame_clock` 并在后台/最小化/简约模式下自动停转；`inputs.py` `ComboBox` 改用 `Spring(SPRING_SNAPPY)`；`dialogs.py` 补对称退场弹簧与 `Tab` 焦点陷阱；`table.py` 补滚动条展开弹簧与 `style_item_view()`；`buttons.py`/`navigation.py` 缓存按压边距；`cards.py` `SettingRow` 改响应式宽；`qss.py` 修复 L158 换行与 `#logView` `{mono}`；`PythonHighlighter.py` 支持深浅色自动刷新；`OverlayWidget.py` 隐藏停表；`MarkUpWindow.py` 新增 `paintEvent` 色块 `_ColorSwatch`；工具箱 `mirror.py`/`backup.py`/`common.py` 下载与权限修复全下沉后台线程（清零 `processEvents()` 假死）、告警卡上移至队伍表上方并补齐中文词条。
  - **第二批 · 等宽数字、平滑滚动与柔影**：为 6 处实时计数/倒计时补 `tabular=True`（含 `StartLoadingDialog` 9-Patch 阴影）；为 10 处遗漏滚动区补齐 `install_smooth_scroll`（同步自动启用渐显顶边线）。
  - **第三、四批 · 折叠动效、可拖侧栏与防抖**：`child_session_tab.py`、`UpdateCard.py`、`EndgameTab.py` 接入 `CollapsiblePane`（及 `style_item_view`）；`RecorderTab.py` 分割条弹簧过渡 + `style_item_view`；`ConnectionPopover` 选项区包入可滚 `QScrollArea` 防矮屏裁切；`tasks_page.py`/`diagnosis_page.py` 改可拖动 `QSplitter`；`TemplateTab.FlowWidget` 加 `40ms` resize 防抖；`MarkUpWindow` 最小尺寸降至 `960×600` 并补 `Esc` 退出绘制/删除模式。
  - **实测抓出的 4 个 Bug 修复**：修复 `Dialog._finish()` 与 `Popover.dismiss()` 在第 0 帧立刻关闭时的卡死问题、`SettingRow` 隐藏构造期预锁宽度问题，以及 `RecorderTab` `self.events -> self.table` 笔误。

## 3.9.48-beta.2 (2026-12-26)
- 字体清晰度、`Switch` 开关视觉与小地图崩溃修复测试版（共 6 个代码文件；不构建发行包，请在启动器开启「检查测试版本」获取）：
  - **加粗字体清晰度优化**：`ok/ui/qt/kit/theme.py` 新增运行时字体探测 `font_family()` / `strong_weight()`；本机检测到 `Noto Sans SC` 时将其置顶并改用 `500 Medium` 替代过粗粘连的 `msyhbd.ttc (700)`（同时规避 `Segoe UI Variable Text` 置顶导致 `500` 退回 `400` 及 Qt DirectWrite 在 `Noto Sans SC 600` 的字重映射异常）；未安装 `Noto Sans SC` 的机器自动回退 `Microsoft YaHei UI` + `600`。同步更新 `qss.py`、`EndgameTab.py`、`RecorderTab.py` 与 `character_code/tab.py`。
  - **`Switch` 开关控件重绘**：`ok/ui/qt/kit/switch.py` 移除浅色纯白底+重灰实线边框的空心线框割裂感，改为柔和半透内凹渐变槽 + 极轻 `0.75px` 内沿微光边；圆钮调为更饱满的 `18px / PAD 3px`（外框仍为 `44×24` 零位移）并叠加双层柔影，开启态采用强调色微渐变。
  - **修复 `RecorderTab` 小地图淡出崩溃**：`src/plugins/axis_recorder/RecorderTab.py` 拆分 `_minimap_box()` 供淡出绘图（`minimap_rect()` 仍严格在 `zoom <= 1.0` 时返回 `None` 供点击判定）、补判空防御，并将 `_minimap_spring.set_target(...)` 移出 `paintEvent()` 放到 `set_zoom()` / `set_frame()` 中（清空画面即刻归零）。

## 3.9.48-beta.1 (2026-12-26)
- Apple-design 流体动效、玻璃材质与单顶栏壳层重构测试版（共 26 个文件；不构建发行包，请在启动器/关于页开启「检查测试版本」获取）：
  - **阶段 1 · 物理引擎、材质与光学排版**：新增 `ok/ui/qt/kit/spring.py`（双参数解析解阻尼弹簧 `SPRING_MICRO`/`SNAPPY`/`FLUID`/`GENTLE`/`MOMENTUM`、全局单一空闲停表 `FrameClock`、`project_momentum()`、`rubberband()`、战斗后台零开销调度器 `should_skip_motion()`）与 `ok/ui/qt/kit/surface.py`（顶部 `1px` 受光高光边与微曲率渐变 `paint_glass_surface()`、LRU 缓存 9-Patch 环境柔影 `paint_ambient_shadow()`、滚动渐显顶边线 `install_scroll_edge()`）；升级 `theme.py`、`qss.py`、`labels.py`、`common/config.py`，拉开「曜石玻璃 / 凝脂白瓷」5 层纵深，支持光学字距、OpenType `tnum` 等宽数字与持久化 `motion` 模式（`fluid` / `reduced`）。
  - **阶段 2 · Kit 控件全触觉化**：升级 `motion.py`（速度连续 `SlidingIndicator`、纯位移可打断 `AnimatedStackedWidget`、`RotatingChevron`、快照加速 `CollapsiblePane`）、`smooth_scroll.py`（边缘橡皮筋回弹与 `scroll_to_smooth()`）、`buttons.py`（按压沉降、悬停微亮与同心 `capsule` 圆角）、`switch.py`（轨道连续变色、按住拉伸、1:1 拖拽与动量投射吸附）、`dialogs.py`/`popover.py`/`feedback.py`（移除 `QGraphicsOpacityEffect`，改用 9-Patch `_FloatingShadow` 与对称弹簧进退场，`Toast` 支持悬停暂停、上划关闭与弹簧补位，`StatusDot` 支持呼吸脉冲）、`tabs.py` 及 `kit/__init__.py`。
  - **阶段 3 · 单顶栏壳层重构**：重构 `window.py`、`navigation.py`、`shell/run_bar.py` 与 `MainWindow.py`，落地通顶侧栏 + 单行 `52px` 顶栏 + 悬浮玻璃「灵动运行岛」、`160ms` 快照主题融变与单次布局侧栏折叠。
  - **阶段 4 · 核心业务页精修**：升级 `tasks_page.py`（游走式行指示胶囊、旋转箭头、脉冲灯）、`settings_page.py`（随动锚点胶囊、平滑跳转与「界面动效：灵动物理 / 简约轻量」选项）、`log_page.py`（平滑滚尾）、`EndgameTab.py`（三模式氛围微光融变、59 角色快照折叠 `CollapsiblePane`、头像回弹）、`RecorderTab.py`（锚点弹簧缩放、小地图淡显、暗场高光框）、`MultiAccountConfigTab.py`（FLIP 交错换位与 `CollapsiblePane`）及 `character_code/tab.py`（统一玻璃边框层次）。
  - **收尾修复与实测基准**：修复 `_FrameClock._tick()` 在 `on_rest()` 新建/重启弹簧时的重入丢帧问题、`StatusDot` 最小化/非前台跳过脉冲与重绘、侧栏品牌栏双行栈式防裁切（`#brandSubBadge`），以及 `RunBar` 构造期预锁宽度裁切 `queue_pill` 与同心圆角问题。实测 20 并发弹簧 `0.0506 ms/帧`（收敛后停表 0% CPU）、9-Patch 阴影缓存命中 `49/50`、`RunBar` 遥测区零裁切（`clip_w=308 natural_w=308`）。

## 3.9.47-beta.1 (2026-12-24)
- UI 性能开销与动效流畅度优化测试版（不构建发行包，请在启动器/关于页开启「检查测试版本」获取）：
  - `src/gui/EndgameTab.py`：`_show_plan()` 复用 `PickCombo`、矩阵增幅与海墟信物下拉控件并改为动态属性绑定（实测 6 行重排 `77.1ms -> 0.7ms`，`ThemeManager` 根数稳定不增长），仅在结构/文案变化时调用 `resizeRowsToContents()`；`ChainPopover` 新增 `body` 子容器隔离样式（修复覆盖外层 `Popover` QSS 的问题），三个弹窗统一改为 `__init__` + `theme.changed` 设置 QSS；后台任务仍持续检测 `task_active()`，仅对当前可见且有变化的卡片拼接文案并 `setText()`。
  - `src/plugins/axis_recorder/RecorderTab.py`：`TimelineCanvas._visible()` 新增 `max_ends` 前缀数组二分筛选；缓存 `FrameView` 裁剪路径与叠加层 `QFont`/`QFontMetrics`；`LapStrip.set_cursor()` 改为 `9px` 窄矩形局部重绘并缓存字体；`NowPanel` 按 HTML 内容判等跳过重复 `setText()`（保留倒计时实时刷新）；`export_usage()` 降频至 `20s` 并在 `showEvent`、强制刷新及录制结束时立即更新。
  - `src/gui/MultiAccountConfigTab.py`：状态轮询改为运行中 `1000ms` / 空闲 `2000ms`；未变化时跳过 `status_table` 重写与 `schedule_fit()`，并在 `close_task_info()` 重置可见状态标记。
  - `ok/ui/qt/kit/table.py`：悬停行改为仅重绘旧/新行窄带（上下各扩 `2px`），`_TableHeader` 按 `(width, height, round_left)` 缓存圆角 `QPainterPath`。
  - `ok/ui/qt/kit/smooth_scroll.py`：滚动期间启用 `PreciseTimer` 并按屏幕刷新率动态调整间隔（`60–120Hz`，`[8, 16]ms`）。
  - `ok/ui/qt/kit/inputs.py`：`ComboBox` 弹出曲线统一为 `OutQuart`，`_configure_popup()` 增加 popup 身份守卫去重。
  - `ok/ui/qt/debug/OverlayWidget.py`：无实时识别框且无 `custom_painters` 时，画面状态未变跳过 20Hz 无条件 `update()`。

## v3.9.46 (2026-12-24)
- 修复启动后反复按 `ESC`、先约电台领奖被奖励遮罩卡住跳过、以及无音区打完怪后空 A 与收尾多等 `10s` 的问题：
  - `src/task/BaseWWTask.py`：新增 `TAP_TO_CONTINUE_PATTERN` 与 `dismiss_tap_to_continue()`（仅在明确识别到「点击空白处继续」等文字时点击底部）；`is_main(esc=True)` 优先关闭该遮罩、首帧先等 `0.5s` 复核防误开菜单，连续按 `>= 3` 次 `ESC` 时每 `10s` 打一条 `WARNING`（含 `hwnd_visible`）。
  - `src/task/DailyTask.py`：`_wait_for_battle_pass_rewards()` 同步调用 `dismiss_tap_to_continue(after_sleep=0.5)`，解决领取先约电台奖励后被纯遮罩挡住而误跳过。
  - `src/combat/CombatCheck.py`：PC 端 `has_health_bar()` 补上横条宽高比过滤（`>= 2.5`，云游戏 `>= 3`），顶部 Boss 血条最小宽度提至 `40/3840`（`1080p` 下 `20px`），并加 `10s` 节流坐标诊断日志。
  - `src/task/TacetTask.py`：`target_enemy_time_out` 由 `10` 调优至 `5`（每局收手后少空等 `5s`，迟来波次仍由 `clear_tacet_and_reach_reward()` 自动兜底接战）。

## v3.9.45 (2026-12-24)
- 选择性同步 `coco-ww v2.0.9 -> v2.0.10`（跳过「导出日志」弹窗及 5 个 `ok/ui/qt/` 改动、`HomeTab`、`README`、`char_fuzz` 与 `tests/`）：
  - 补上清宵、穗穗、秧秧·玄翎内置放声骸（`src/char/{Qingxiao,Suisui,YangYangSp}.py`）。
  - 合入可选「悬浮按键框」（`src/keybar/*`，默认关闭，位于基本设置 → 游戏）：适配 `src.plugins.axis_recorder` 路径、补 `LiveLog.close()` 避免句柄泄漏、无启动建窗/无 `QGraphicsEffect`/关闭时零定时器开销；同步补入 `gamelog.LiveLog`、`recorder.classify()` 跳过 `keybar` 目录及 `config.py` / `src/globals.py` 挂钩。
- 一并合入自动打本实机修复（`src/task/{arena_common,TowerTask,MatrixTask,process_feature}.py`）：
  - 修复 `walk_to_marker()` 在漩涡处的 `A↔D` 绕圈横跳振荡（`WALK_SIDE_ONLY=0.42` + 跨中线跳变阻尼 + 侧边退出盲退），并将深塔、矩阵与 `press_start()` 重试统一改走 `walk_to_marker()`。
  - `dismiss_arena_details()` 关掉弹窗后重置 `_last_dismiss_at` 防双弹窗多等 `1.5s`；缩短矩阵编队固定等待；`process_feature.py` 通用化 4K 先二值化再缩放覆盖 `purple_target_distance_icon` 与 `e_forte`。
- 将 `config.py` 的 `links.github` 跳转链接指向本仓库 `https://github.com/ENRIN233/ok-wuthering-waves`。

## v3.9.44 (2026-12-23)
- 进一步提升自动打本编队选人速度（`src/endgame/formation.py`、`src/task/TowerTask.py`、`src/task/WastesTask.py`）：
  - `_rank()` 改为两阶段等价快筛：用共用外框遮罩 + 无遮罩 `TM_CCORR` 一次算出全库粗分（分母只算 1 次），再对前 8 名（及 `target` 本人）跑原版带遮罩 `TM_CCOEFF_NORMED` 精排（59/59 全角色召回零漏检；满槽 `preview` 提速约 `4.2×`、空槽提速约 `6×`、`card_wastes` 提速约 `3.2×`）。
  - `WastesTask.set_team()` 将仅在 `probe_unknown_cards()`（新皮肤认不出时）才用到的 `other_team` 改为按需延迟读取（每局海墟省去 2 次冗余 `read_team` 扫描），并将点队伍行等待由 `1.2s` 调优至 `0.7s`。
  - `TowerTask.set_formation()` 点击角色卡后改为 `0.25s` 先读一次预览，若画面未更新再补等 `0.35s` 复读，兼顾响应速度与稳定性。

## v3.9.43 (2026-12-23)
- 修复海墟/深塔/矩阵开战标记（`abyss_tower_start_marker`）在 1080p/1440p/900p/720p 下因缩放后再二值化导致识别失败、从而不往前走到标记处并按 `F` 开打的问题：
  - `src/task/process_feature.py`：先在原生 4K 模板上执行 `binarize_for_matching`，再按 `INTER_AREA` 缩放到目标分辨率（避免细白线条被抗锯齿冲淡后被 `244` 阈值吞掉；实测 1080p 置信度 `0.702 -> 0.825`，720p `0.573 -> 0.712`，1440p `0.731 -> 0.772`）。
  - `src/task/BaseCombatTask.py`：将 `abyss_tower_start_marker` 匹配阈值由 `0.75` 调优至 `0.70`，覆盖包括 720p 在内的全分辨率（23 张非标记截图最高噪声仅 `0.398`）。

## v3.9.42 (2026-12-23)
- 大幅提升自动打本编队选人速度（预览匹配提速约 6～8 倍）：
  - `read_preview()` 先以中间尺寸 `144` 快速匹配（高置信且拉得开直接返回，提速约 `4.4×`），仅在模糊时补扫其余尺寸（`src/endgame/formation.py`）。
  - `TowerTask.set_formation()` 复用点击后的 `after` 预览结果作为下一轮 `current`（调用次数减半），并将 `after_sleep` 由 `0.8s` 优化至 `0.5s`（`src/task/TowerTask.py`）。
- 优化海墟进场等待与走向开战标记流程及诊断日志：
  - `find_start_marker()` 内 `dismiss_arena_details()` 的 OCR 弹窗检测节流至每 `1.5s` 最多一次，并在 `walk_to_marker()` 中跳过逐帧 OCR（`src/task/TowerTask.py`、`src/task/arena_common.py`）。
  - `WastesTask.wait_arena_or_result()` 不再提前调用 `in_combat()`（避免未走到标记前就触发 `load_chars()` 并造成卡顿/误导日志），改用直接目标/血条判定，并补充进场/发现标记/移动方向/10s 未识别到标记自动截图日志（`src/task/WastesTask.py`、`src/task/arena_common.py`）。

## v3.9.41 (2026-12-23)
- 自动打本「自动排」现在同一支队内优先使用本地自定义轴（生效中的本地轴最优先，其次本地存档轴，再按轮椅 > 普通 > 进阶顺序排未下载工坊轴，`src/endgame/planner.py`）。
- 补齐 `Lily`（莉莉）、`Qingxiao`（清霄）、`Suoming`（锁暝/鎖暝）的 `i18n/zh_CN` 与 `i18n/zh_TW` `.po`/`.mo` 汉化，并统一 `src/plugins/character_code/tab.py` 中 `Suoming` 字形（`锁瞑 -> 锁暝`）。

## v3.9.40 (2026-12-23)
- 修复自动打本排查出的两处本地轴被隐藏/顶掉的问题（以爱琳莫本地预设复现）：
  - 未勾选「允许进阶轴」时，不再把本地已有的进阶/椰果轴（`entry.local_folder` 存在，如 `爱琳莫基础4R2进阶轴`）排除掉，确保其在「本地配队」和「用哪份轴」下拉中可见并可手选（未下载的工坊进阶轴仍保持排除，`src/endgame/planner.py`）。
  - 版本去重时本地正在生效的代码（`is_live=True`）优先于工坊未下载的新版本，且手选下拉同时保留本地最高版与工坊最高版（如本地 `3.1.0` 与工坊 `3.2.0` 并存可见，`src/endgame/planner.py`、`src/gui/EndgameTab.py`）。
- 补齐安娜中文汉化（`src/plugins/character_code/tab.py` 的 `EXTRA_ZH_NAMES` 及 `i18n/zh_CN`、`i18n/zh_TW` 的 `.po`/`.mo` 补充 `Anna -> 安娜`）。

## v3.9.39 (2026-12-23)
- 合并主上游 `okww v3.8.37 -> v4.0.1` 增量（保留 `GalGameTask` 与 `RahaiBlocksTask`，跳过暂未接 UI 的 `src/user_data_transfer.py`）：
  - 云游戏默认隐藏鼠标指针且中键重置视角不移动指针（`src/cloud_input.py`、`src/globals.py`、`config.py`、`src/task/BaseWWTask.py`，可在云游戏设置单独关闭）。
  - 登录持续等待长更新并在游戏自行重启后接续登录，避免重复启动（`src/game_launcher.py`、`src/task/BaseWWTask.py`）。
  - 日常一条龙新增启动时领取签到赠礼与邮件附件（`领取版本奖励`，默认开启）；先约电台安全点击免费奖励弹窗「确定」并保留 `F4` 优先、终端回退、`暂未开播` 跳过与 4s 收尾复检（`src/task/DailyTask.py`）。
  - F2 副本无铭探索者确认「重新挑战」并等待首领出现后再靠近（`src/task/FarmEchoTask.py`）。
  - 爱弥斯与治疗角色双人队时无论是否触发变奏均留场输出（`src/char/Aemeath.py`）。
- 差量移植 `ok-script 3.0.29 -> 3.0.34` 非 UI 修复（不动 `ok/ui/`，保留 `browser.py` 退避与 `opencc_t2s.py`）：
  - `ok/rotypes/roapi.py` 通过 `CoIncrementMTAUsage` 保持 COM MTA 存活，修复 WGC 重启闪退。
  - 支持无 WGC 时使用 WebRTC 捕获、合并 `--disable-blink-features`、改进 PC 设备回退匹配并传播 `task_exit_code`。
- 合并生态上游 `coco-ww v2.0.6 -> v2.0.9` 增量（排除 `MacroKit`、`CustomCharLoader`、`CharacterCodeTab`、`BossBook` 与桌面快捷方式/图标改动）：
  - 新增 4.0 角色安娜（方案 A：双共鸣模态按队友自动切辅助/主 C、头像、2K 模板及自动打本登记）。
  - 修复切换下场 1 秒头像发灰带 CD 时误认成其他角色（`src/char/CharFactory.py`、`src/task/BaseCombatTask.py`）。
  - 更新绯雪、穗穗内置手法与归刃防脱战；洛瑟菈关大招不再秒切；`AxisWatch` 仅在前台响应 F 键。
  - 自动打本修复：深塔/海墟 `esc` 离场及矩阵倒人重开前先记脱战；深塔防误读隔壁塔 `12/12`、聚爆算异常效应与抗性/移除词条识别；海墟信物卡去重；矩阵认全角 `＋`；`planner.py` 按漂泊者形态隔离队列。
  - 移植跑轴记录器 4 处竞态/崩溃修复至 `src/plugins/axis_recorder/`（小地图拖缩空指针、`slot=None` 崩溃、`_begin`/`end_run` 画面竞态、`screenrec` 自锁死）。
- 按 msgid 追加 5 语种 6 条新词条并重编译 `.mo`（保留原有拉海洛方块与角色代码汉化）。

## v3.9.38 (2026-12-21)
- 云游戏运行与捕获修复：
  - `ok/device/capture_methods/browser.py`：`ws-failed` 改为 `5s -> 10s -> 30s` 渐进退避、增加节流状态日志，`request()` 返回 `None` 时立即重置检测计时。
  - `src/task/BaseCombatTask.py`：云游戏下 `count_rings()` 遇到双连通块时保留最大连通块估算进度（`is_full=False`），并将 `multiple rings` 警告节流为每 `5s` 一次。
  - `src/task/BaseWWTask.py`：云游戏 `walk_to_treasure()` 单次超时放宽至 `45s`，`get_stamina()` 对可疑低值（`< 60`）间隔 `0.3s` 复读一次。
  - `src/task/TrayNotifier.py`：对同一运行周期的任务去重，消除重复或结束前误弹「任务已开始」。
- 同步主上游 `okww v3.8.35 -> v3.8.37` 增量：
  - 新增云游戏窗口按渲染尺寸自动贴合一次（`src/cloud_window.py`、`src/globals.py`）。
  - 批量修改声骸主属性精确区分「暴击」与「暴击伤害」，无法确认则停止（`src/task/ChangeEchoTask.py`）。
  - 培养材料无法读取奖励详情时回培养目标页复核库存，无法确认增量即停（`src/task/CultivationTask.py`）。
  - 函数级合并 `DailyTask.py`：保留优先按 `F4`，未离开大世界时浏览器改走终端、PC 回退 `Alt+点击`；合入浏览器先约电台标题与等级核对、新增「暂未开播」弹窗快速跳过，收尾复检超时收敛至 `4s`。
- 同步生态上游 `coco-ww v2.0.3 -> v2.0.6` 增量（跳过 `MacroKit`、`ok/ui/qt/kit/dialogs.py` 与未发版 `v2.0.7`）：
  - 内置 OpenCC 繁简字表兜底（`ok/third_party/opencc_t2s.py`、`ok/task/task.py`）。
  - 自动打本全链路升级（矩阵/深塔/海墟 `src/endgame/*`、`src/task/{Matrix,Tower,Wastes}Task.py`、`src/task/arena_common.py`、`BaseCombatTask.py`、`BaseWWTask.py`、`BaseChar`/`Carlotta`/`Changli`、`CombatCheck.py`、`EndgameTab.py`）：怪词条与放大镜读怪、总分到 N 停、期望重打与椰果轴凹分保底、开打前切回 1 号位、结算页停手、海墟信物按伤害构成与剩余次数挑、返回海墟重打；保留本项目自有 UI、本地配队优先、`yamadafz` 镜像与离线兜底补丁。

## v3.9.37 (2026-12-20)
- 修复日常任务先约电台打开逻辑（`src/task/DailyTask.py`）：优先按 `F4` 打开先约电台，未离开大世界再回退 `Alt+点击`（`try/finally` 确保释放 `Alt`），并合入上游 `v3.8.35` 的页面识别校验与跳过提示。
- 修复云鸣潮 WebRTC 压缩下协奏环误判归零（`src/task/BaseCombatTask.py`）：仅在 `is_browser()` 时使用 `CLOUD_CON_COLOR_RELAX = 15`（6 属性两两零重叠最大容差）与 `5x5` 闭运算桥接 1~2px 断环，保留 3 点钟方向缺口校验，PC 端逻辑完全不变。
- 同步主上游 `okww v3.8.31 -> v3.8.35` 增量修复：
  - 新增「启用云游戏」开关（`config.py` / `src/cloud_compat.py` / `src/globals.py`）、繁体中文 OCR 简化「点击联线/联接」登录识别、复活回大世界防误触与重试保护（`BaseWWTask.py` / `BaseCombatTask.py`）。
  - 梦魇巢穴重试上限（`NightmareNestTask.py`）、培养材料按所选行定位并核对周本次数/误入地图即停（`CultivationTask.py`）、声骸强化新增可选「备选有效词条」双组判断（`EnhanceEchoTask.py`）、4C 声骸重连与「重新挑战」校验（`FarmEchoTask.py`）。
  - 差量移植 `ok-script 3.0.29` 非 UI 修复（未改动任何 `ok/ui/` 文件）：云游戏按页面尺寸检查分辨率（`browser.py`）、PC 防重复启动（`start_controller.py`）、窗口丢失保留 PC 首选（`DeviceManager.py`）、UI 日志投递异常不中断文件日志（`logger.py`）。

## v3.9.36 (2026-12-18)
- 修复 `Dialog` 在 `open()` / `_fit()` 时把子类显式加宽的面板宽度重新压回默认 `440px` 的问题：`ok/ui/qt/kit/dialogs.py` 现在会在自适应适配前自动同步子类通过 `self.panel.setFixedWidth(...)` 设置的宽度，一并恢复工坊、导出、导入与队伍信息弹窗的完整宽度。
- 扩大角色代码「团队工坊」导入弹窗尺寸（`src/plugins/character_code/tab.py`）：`PolishedWorkshopDialog` 面板扩至 `1140px` 宽、随窗口自适应最高 `700px` 高，并调整各列宽与操作列（`108px`）和按钮边界，使默认 `1200x800` 窗口化下无需横向滚动即可完整容纳到最后一格「导入」按钮。

## v3.9.35 (2026-12-17)
- 修复连接面板的「游戏窗口 / 截图方式 / 选择交互方式」下拉全空问题：`ok/util/win32_window.py` 在 `EnumWindows` 遇到窗口枚举瞬间销毁（`GetClassName`/`GetWindowText` 抛 pywintypes 1400）时跳过该窗口，不再让整个设备扫描中断、`device_dict` 变空。

## v3.9.34 (2026-12-17)
- **同步 okww v3.8.31 功能修复（跳过打包/网盘改动）**：云鸣潮兼容模式（可选 1080p/900p/720p 浏览器分辨率，返回主界面时限流 ESC）与云输入节流。
- **切换账号更稳**：点切号匹配前先确认连接提示、ESC 菜单开不出来会重试、关闭月卡与「点击空白处继续」奖励弹窗、登出前先确认。
- 补齐 6 语种 i18n；本项目独立的打包体系、pyappify、依赖锁定、发布说明与 self-use 标记均保持不变。

## v3.9.33 (2026-12-15)
- **同步 coco-ww v2.0.2 → v2.0.3（自动打本「全自动分析(测试)」）**：推荐配队新增各玩法独立打法下拉；全自动分析不看手选，深塔先读每层深境干扰挑队，矩阵用出分模型读怪/排先后并支持打差了重打或换队、按伤害构成选增幅回路，海墟由程序挑队和信物；新增 `src/endgame/{damage_profile,matrix_cards,matrix_model}.py` 与矩阵重打次数设置。
- **跑轴复盘对上游戏日志**：新增 `src/plugins/axis_recorder/gamelog.py`，每局收尾后读取鸣潮 `Client.log` 挑出招、没放出来、大招演出、协奏、换人与 BOSS 状态存为 `<局>.game.json`；复盘页增加「游戏」泳道、「此刻 · 游戏里」与菜单手动对上日志，并保留旧记录格式兼容。
- **工坊与配队界面联动**：角色代码页打开工坊时顺便缓存工坊索引供自动打本使用；配队表悬停显示结构化队伍卡片，界面适配本项目自有 UI 重构，保留本地队优先加权、`yamadafz` 离线镜像源及原有依赖锁定。

## v3.9.32 (2026-12-14)
- **无闪黑高速切页动效（`ok/ui/qt/kit/motion.py`）**：移除 `AnimatedStackedWidget` 的整页 `QGraphicsOpacityEffect` 离屏透明合成与逐帧 `setGeometry()`，改为纯 `page.move()` 位置平移 + `OutQuart` 缓动（`160 ms` / `16 px`），消除全页透明遮罩导致的闪黑隐患与子控件布局重算。
- **全局 60fps 自适应平滑滚轮（`ok/ui/qt/kit/smooth_scroll.py`）**：新增 `SmoothScrollFilter` / `install_smooth_scroll`（基于 `QElapsedTimer` 真实时间步进的二次缓出插值，完整透传触控板高精度滚动及嵌套边界），覆盖 `Tab`（含自动打本、多账号、工具箱、角色代码、跑轴复盘）、侧边栏、任务页、设置页、全局配置页、关于页、插件页与计划任务页。
- **微交互与布局细节打磨**：将导航指示与图标渐变、`Switch`、`Dialog`、`Popover` 与 `Toast` 动画统一调整为更跟手的 `OutQuart` 曲线；在 `SettingRow`（`ok/ui/qt/kit/cards.py`）中加入同宽 `Resize` `heightForWidth()` 去重保护。

## v3.9.31 (2026-12-14)
- 将 `v3.9.29`/`v3.9.30` 中的实验性 UI 改动完整回退至 `v3.9.28` 渲染基线（移除 `_TransitionOverlay` 快照合成、移除 `TaskDetail` 表单 `takeWidget()` 缓存、恢复 `PluginTab` 原生加载与翻译及弹窗/浮层原生动效），彻底消除界面切换闪黑与桌面闪窗隐患。
- 在 `v3.9.28` 稳定基线上仅保留零渲染风险的纯 CPU 性能优化：
  - 为 `ThemeManager` 增加颜色/强调色/Token/样式表/调色板缓存与单次刷新 `set_all()`，并在 `ok/ui/qt/kit/icons.py` 加入 SVG/着色图标栅格化缓存。
  - 为 `Button`、`RunBar`、`ConnectionPill`、`TaskRow`、`TaskDetail` 增加状态与样式去重，并在不可见或最小化时跳过定时轮询。
  - 预转换 `NavItem` 图标渐变图像，将 `AnimatedStackedWidget` / `SlidingIndicator` 时长与位移收紧至 `180 ms` / `16 px`，并将 `AxisRecorderTab` 首次读盘与定时器延后至 `showEvent`/`hideEvent`。

## v3.9.30 (2026-12-14)
- 修复 `AnimatedStackedWidget` 切页动画闪黑问题（`ok/ui/qt/kit/motion.py`）：改用 `WA_OpaquePaintEvent`，并在合成前后页快照前先探测并填充上层 `Card` 或窗口的不透明背景色。
- 修复 `TasksPage` 切换任务时桌面短暂弹出/闪现独立窗口的问题（`ok/ui/qt/tasks/tasks_page.py`）：缓存/分离的 `ConfigForm` 始终保持父控件归属，严格先通过 `setWidget()` 挂载再 `show()`，清理时先隐藏再释放。
- 修复插件页侧边栏懒加载后的汉化丢失问题（`ok/ui/qt/MainWindow.py`）：使用 `QCoreApplication.translate("PluginTab", "Plugins")` 正确匹配内置 `zh_CN.qm` 译文，恢复显示“插件”。

## v3.9.29 (2026-12-14)
- **界面流畅度与动效性能全面优化**：
  - 将 `AnimatedStackedWidget` 切页动画从逐帧 `QGraphicsOpacityEffect` + 子控件重排重绘重构为离屏双图层快照合成渲染（`OutQuart` 180 ms，单帧绘制提速约 7.6x），预转换 `NavItem` 图标渐变图像，并将导航、弹窗、浮层与 Toast 缓动统一优化为 `OutQuart`。
  - 为 `ThemeManager` 增加颜色、强调色、Token、样式表与调色板缓存及单次合并刷新 `set_all()`；在 `ok/ui/qt/kit/icons.py` 为 SVG/着色图标增加 `@lru_cache` 栅格化缓存。
  - 为 `Button`、`RunBar`、`ConnectionPill`、`TaskRow`、`TaskDetail` 增加状态去重并跳过后台最小化时的定时刷新；`TaskDetail` 按任务实例缓存 `ConfigForm`（切换任务提速约 15x）；`PluginTab` 改为 `LazyPage` 懒加载（等待缩短至 40 ms）；`AxisRecorderTab` 延后首次读盘与定时器至界面可见时启动、隐藏时停表。
- **静默运行时卫生与低干扰保护（`src/runtime_guard.py`，默认开启，无界面改动）**：
  - 集成日志敏感信息脱敏、`PROCESS_QUERY_LIMITED_INFORMATION` 受限进程查询、OpenVINO GA4 遥测静默、`DeleteDC` 0.5 秒防卡死保护以及 `BlockInput` 空操作兼容。

## v3.9.28 (2026-12-14)
- 彻底修复不使用启动器直接启动 ok-ww 时无法检查更新且版本号显示 `dev` 的问题：
  - 移除 `.gitignore` 中遗留的 `pyappify` 忽略规则（并将 `update/` 收敛为 `/update/`），确保启动器同步 `repo` 到 `working` 时能正常更新 `working/pyappify/`（解决 v3.9.27 补丁未同步到运行目录的问题）与 `ok/update/`。
  - 修复 `pyappify/__init__.py`：只要未由启动器拉起（`PYAPPIFY_VERSION` 为空），即使硬盘上存在 `ok-ww.exe` 也通过 `detect_app_checkout()` 读取真实版本标签，使直接启动时的标题栏、关于页版本号及增量更新日志均正常显示并可直接检查远端更新。

## v3.9.27 (2026-12-14)
- 修复「检查更新」报 PyAppify does not support checking for updates for pyappify_version: None：检测到启动器文件但进程非启动器拉起时，回退到 standalone 方式读取版本。

## v3.9.26 (2026-12-14)
- 全面优化页面启动、编辑响应、后台轮询与内存占用：
  - 「自动打本」默认收起状态下延迟构建 61 枚选人卡片及头像解码（点击「展开选人」时再按需创建），空闲时 `tower_timer` 自动降频至 `2000ms`；`axis_catalog.local_entries()` 增加文件 `(size, mtime_ns)` 增量缓存，避免重复读盘与正则解析。
  - 「角色代码」代码编辑器差异高亮增加 150ms 防抖，连续快速输入不再每次击键触发全文件比对卡顿。
  - 「日志」页 `LogBuffer` 预缓存小写文本以加速 5 万行检索，页面隐藏时不触发主题切换重亮，筛选重建时跳过重复状态并屏蔽无效重绘。
  - 「工具箱 -> 队伍备份」加入 `(size, mtime_ns)` SHA256 增量缓存，并将整包复制与逐文件校验迁入后台线程执行，彻底消除大备份时的界面卡顿。
  - 「跑轴记录」`media.py` 将原图环形缓冲上限从 320MB 调优为 192MB、局后驻留时间由 60s 缩减至 30s，降低闲置内存占用。

## v3.9.25 (2026-12-14)
- 修复「角色代码」页切换队伍时右侧角色名、`TabStrip` 成员切换条及预设数量不同步与重影的问题，并将角色头像全面切换为 `assets/char_heads/` 完整 `128×128` 头像素材（不再使用残缺的战斗 HUD 识别框裁剪图）。
- 「自动打本」页面「用人」选人板块默认改为收起状态，点击「展开选人」或已选头像预览条后才展开完整列表。
- 补充完成「兑换码」任务（`RedeemCodeTask`）说明文案、运行状态与日志输出的中文汉化。

## v3.9.24 (2026-12-14)
- 重构「工具箱」与「多账号配置」界面：工具箱接入固定页头 `TabStrip('pill')` + `AnimatedStackedWidget` 切换，工坊镜像新增 KPI 指标卡、`SettingGroup`/`Switch` 开关与下载进度条，队伍备份升级为 Kit `Table` + 状态胶囊并自动折叠健康的权限卡片；多账号卡片新增序号徽章、语义状态胶囊与上移/下移排序，弹窗模式隐藏重复头部并修复对话框宽度被压缩的问题。
- 全面升级「关于」「日志」「游戏热键」「任务」「计划任务」「诊断」及浮层交互细节：「关于/更新」重构为两段式品牌名片与可滚动更新日志框；「日志」改用分段级别筛选、实时 WARN/ERROR 统计胶囊并将「跳到最新」移至底栏；「游戏热键」按功能拆为三组键帽输入；任务多选配置升级为圆角可选 Chip；「计划任务」弹窗替换原生 `QTimeEdit`/`QCheckBox`；「诊断」页新增缩略图列表分层渲染与滚轮缩放看图；「跑轴复盘」打包反馈改用 Kit `Dialog`，自动打本深塔复写改用胶囊开关，并为 Kit 弹窗/气泡/Toast 补上轻量渐入过渡。

## v3.9.23 (2026-12-14)
- 重构「角色代码」页与工坊/导入等弹窗 UI：左侧队伍栏接入 Kit Card、实时搜索筛选与收敛菜单（「导出」「上传」「删除」收拢进更多菜单）；右侧升级为圆角角色头像（支持角色头像兜底）、3 角色 `TabStrip` 秒切分段条、语义化代码状态胶囊与嵌合圆角代码编辑器；同步去除了工坊弹窗表格多余网格线并对齐弹窗字段布局。

## v3.9.22 (2026-12-14)
- 重构「自动打本」界面布局与控件：新增顶部模式驾驶舱（置顶开始/停止主按钮与实时状态），将「用人」改造成可折叠轻量化图鉴卡（单实例共鸣链选单、折叠后展示已选头像预览条），配队表精简合并冗余列并改用平顺内嵌控件、海墟层级切换胶囊及原生 `SettingGroup` / `Switch` 运行设置。
- 精修「跑轴复盘」影院视图与时间线：时间线与分圈条全面对齐应用紫灰双主题令牌，新增圆角事件块、滚动渐变边缘与播放头游标；画面与控制条分层悬浮，「此刻」面板结构化为圆角微卡片，底部抽屉升级为 `TabStrip` + `AnimatedStackedWidget`。

## v3.9.21 (2026-12-14)
- 恢复工具箱页签卡片/按钮描边：移除会级联到子控件、覆盖边框的内联样式表。

## v3.9.20 (2026-12-14)
- 修复工具箱页签（工坊缓存 / 队伍备份）深色背景问题：改用应用自带 TabStrip 和透明容器，不再用 QTabWidget。

## v3.9.19 (2026-12-14)
- 修复兑换码设置页：去掉过宽的输入框固定宽度，描述文字不再在非全屏窗口被挤成竖排。
- 工坊离线缓存与队伍备份合并为「工具箱」页签（子标签切换）；自动打本移到「运行」板块；角色设置并入「设置」页，不再单独开页。
- 加固 Windows 托盘通知：补充诊断日志、绕过框架二次系统通知开关并加托盘图标兜底，新增 test_notification() 便于测试。

## v3.9.18 (2026-12-14)
- 新增「自定义兑换码」任务：在任务设置里填入自己的兑换码（空格分隔），按账号各兑换一次并可选领取邮件奖励。
- 内置 ok-script 升级至 3.0.27b2：云游戏抓屏改用开发者协议（不再依赖 Playwright），OpenCV/OpenVINO 换用精简版；保留 Edge 优先。
- 同步拉海积木奖励弹窗重试修复、coco-ww 自动打本配队改进（标准队优先、高命座主C优先、矩阵疲劳感知配队）。
- 保留全部自有功能（本地代码优先、工坊离线镜像、角色头像、增强托盘通知、非角度法协奏逻辑）；coco-ww 导出队伍卡片界面暂缓。

## v3.9.17 (2026-12-12)
- 同步上游 v3.8.21 → v3.8.26 的核心修复，并将内置 ok-script 从 3.0.19 升级至 3.0.26：RDP 远程桌面跳过显卡驱动后处理检查并异步执行、修复 WGC 截图回退竞态、退出程序时仅注销自身启动的 Windows 子会话、过长标签文字改为省略号截断并支持悬停显示完整名称。
- 函数级移植声骸 YOLO 识别 DirectML 配置与 OpenVINO 回退、技能冷却暗色数字 OCR 回退、培养目标缺行/已满足跳过、每日任务重登处于副本时先退出、芬莱克副本刷取跳过大世界传送、3.8 GalGame 进入旅程最多重试 3 次等修复（完整保留面积法协奏检测、角色代码热切换与增强托盘通知）。
- 重写 README.md，将项目明确为独立项目，补充对 coco-ww 的致谢并保留对原上游项目的致谢。

## v3.9.16 (2026-12-10)
- 补回角色头像素材（58 张默认头像、12 张皮肤/女漂泊者、3 张卡面），自动打本页头像与游戏内角色列表识别恢复正常。
- 「自动打本」选人面板的「现成的队」新增「本地配队」行；选中时会一并钉住这份本地轴，避免被工坊里分更高的轴替换。
- 发布流程：推送 v* 标签会自动构建并发布便携 7z 到 GitHub Releases，别人不用装 Python 也能直接用。

## v3.9.15 (2026-12-10)
- 自动打本优先使用已有的本地代码：本地存档 +10，正在生效的自定义队再 +20；工坊轴只有强一整档时才会替换。
- 工坊轴下载失败时，该层回退到同队其他本地轴或内置代码，并在日志里说明替换情况，不再直接跳过整层。

## v3.9.14 (2026-12-10)
- 自动打本接入角色代码工坊缓存（yamadafz/ok-ww-char-code 与 okww-toolbox 离线镜像）作为第二个来源，轴目录从 39 条增加到 118 条。
- 已镜像到本地的轴无需联网即可安装，界面上标注「本地镜像」。

## v3.9.13 (2026-12-10)
- 移植 coco-ww 的自动配队与自动深渊，新增「自动打本」页，覆盖深塔、海墟与矩阵。
- 含角色库（命座/链数）、推荐配队、手动指定、按玩法选项与一键开始；队伍代码热切换，不用重启程序。
- 队伍代码可来自工坊、本地自定义队或内置代码。

## v3.9.12 (2026-12-10)
- 内置跑轴记录（coco-ww v2.0.0）：感知 HUD 的切人时机诊断、A/B 跑轴对比、影院式回放（倍速、慢放、事件跳转、每轮条）与可调录制画质。
- 旧版（0.4 之前）记录仍可读取。

## v3.9.11 (2026-12-07)
- 同步上游 v3.8.18 → v3.8.21，内置 ok-script 升级到 3.0.19。
- 修复重新锁定敌人未等待生效、技能冷却 OCR 跨槽位错位、月卡阈值、活动进度超过 100、死亡后重进、标题界面账号面板等问题。
- 保留 fork 的面积法协奏检测与角色代码热切换；上游的角度法重写不合并。

## v3.9.10 (2026-11-28)
- 补全托盘通知设置组的 12 条文案（5 个语种），中文界面不再显示英文。

## v3.9.9 (2026-11-28)
- 修复 .gitignore 吞掉 16 个内置 ok-script 文件的问题。v3.9.6~v3.9.8 的全新安装无法启动，v3.9.6 加入的 WebRTC 云游戏采集实际未生效。

## v3.9.8 (2026-11-28)
- 拉海洛方块支持云游戏：通过 CDP 操作，不再需要 PC 窗口，也不要求游戏在前台。

## v3.9.7 (2026-11-28)
- 新增托盘通知：任务开始、完成、中断时弹出气泡，可在「托盘通知」里按事件单独开关。
- 修复邀约出行死循环：好感度已满但按钮仍留在屏幕上时，按「已锁定」处理并跳过，不再反复点击。

## v3.9.6 (2026-11-28)
- 内置 ok-script 升级到 3.0.15b2，启用 WebRTC 云游戏采集：浏览器最小化也能正常识别。

## v3.9.5 (2026-11-28)
- 同步上游 v3.8.13 → v3.8.18：角色与任务修复、12 个声骸盒模板、子会话与浏览器采集设置。

## v3.9.4 (2026-11-23)
- 同步上游 v3.8.5 → v3.8.13：新增修行与 GalGame 任务，修复每日、声骸与拉海洛方块相关问题。

## v3.9.3 (2026-11-20)
- 合并上游 v3.8.5：新增拉海洛方块任务，地图图标重叠时尝试多个路径点，补齐六语种日志与文案。

## v3.9.2 (2026-11-18)
- 恢复角色代码界面的中文文案（113 条）并重新编译语言包。

## v3.9.1 (2026-11-18)
- 移除未发布的 ok-script==3.0.6 固定版本，修复 pip 安装失败导致启动器回滚到 v3.8.3 的问题。

## v3.8.26 (2026-12-11)
- 更新 ok-script 至 3.0.26。关闭 ok-ww 时只会注销由 ok-ww 自己启动的 Windows 子会话，不再结束与 OK-Manager 共用的子会话及其中运行的游戏。放不下的标签页文字（如英文界面的任务筛选标签）改为以省略号截断，鼠标悬停显示完整名称，不再被切掉。
- README 和文档：推荐使用 OK-Manager 下载和管理 ok-ww，并展示当前界面的动态演示。

## v3.8.25 (2026-12-10)
- 更新 ok-script 至 3.0.24。在 RDP 远程桌面会话中跳过显卡驱动后处理检查并改为异步执行，同时修复切换窗口类时 WGC 截图回退的竞态问题。
- 每日任务：重新登录后若角色仍处于副本内，先退出副本再打开日常界面，避免从副本内启动日常任务失败。
- 技能冷却时间 OCR：当冷却数字较暗无法识别时自动回退到暗色文字阈值重新识别，并修复暗色回退时跨槽位误识别的问题。

## v3.8.24 (2026-12-09)
- 3.8 GalGame：点击进入旅程后等待确认离开活动首页，未离开时最多重试 3 次，避免单次点击未生效时反复重进奖励页并误报返回活动首页。
- 4C 声骸刷取：在副本内刷取芬莱克时跳过大世界最近首领传送分支，正常走副本连续重开流程。
- 培养目标（刷共鸣者材料）：当技能升级材料行已满足目标而未显示在列表中，或已满足数量时跳过，不再因缺少该行或未识别周本次数而中断。
- 声骸 YOLO 识别：关闭 `use_openvino` 且未安装 `onnxruntime` 时自动回退到 OpenVINO 并记录警告，同时修正 `OnnxYolo8Detect` 的 DirectML 会话配置与 float32 预处理。

## v3.8.21 (2026-12-07)
- 更新 ok-script 至 3.0.19。导出的日志现在限制在最近 1 天且不超过 20 MB，并将日志输出移出调用线程。
- 修复重新锁定敌人时未等待锁定生效即用旧帧判定的问题，避免反复锁定/解除锁定以及触发月卡检查递归。
- 修复技能冷却时间 OCR 文本跨共鸣技能、声骸和共鸣解放槽位边界时发生错位归属的问题。

## v3.8.20 (2026-12-04)
- 更新 ok-script 至 3.0.18。Windows 子会话支持免密登录、改用 Pynput 输入，并将游戏窗口保持在最前。
- 改善任务说明弹窗的布局、长文本滚动以及随主题适配的富文本与链接显示。

## v3.8.19 (2026-12-01)
- 大世界刷声骸时，队伍复活后会继续刷取。自动对话会跳过复活提示，让刷取任务处理复活。
- 日常一条龙可以识别超过 100 的活跃度。选择「培养目标」时，如果应用语言不是简体中文，会改刷无音区。
- 多账号配置可以从游戏标题界面打开账号面板。
- 修复游戏邮件界面被误识别为月卡弹窗的问题。
- 更新 ok-script 至 3.0.17。修复悬浮窗偶尔不显示的问题，防止嵌套启动 Windows 子会话，并在整个运行期间保持 `--resize` 指定的窗口大小。

## v3.8.18 (2026-11-27)
- 每日任务：新增可选设置「使用声骸箱子获取日常声骸」（默认关闭），在日常活跃度仍未满 100 时从背包使用 1 个声骸箱子并领取日常奖励（支持简体中文、繁体中文和英文游戏界面）。
- 自动战斗：修复莉莉梦乡状态交棒卡顿、脱战切回睡眠中莉莉的问题，支持双形态重击及重按恢复，并修复切人途中协奏误判与陈旧战斗检测边界问题。
- 「3.8 拉海洛方块·逆转」：对 4 托盘关卡的落子搜索增加状态裁剪与 3 秒时间上限，避免计算落子时长时间卡死。

## v3.8.17 (2026-11-27)
- 子会话：修复游戏画面遮挡弹窗和提示的问题，重连更稳定，窗口在后台时游戏会静音（ok-script 3.0.15b2）。

## v3.8.16 (2026-11-26)
- 新增选项：在 Windows 子会话中运行 PC 版游戏，任务运行时不会再占用你自己的鼠标和键盘（ok-script 3.0.15b1，测试版）。
- 安装程序和便携压缩包体积更小。

## v3.8.15 (2026-11-25)
- 修复繁体中文界面下 OCR 重复报错的问题，并恢复识别文字转简体的功能。
- 计划任务在游戏登录超时后会退出，复活恢复时也会给信标传送留出更多时间。
- 刷副本时，如果重新挑战后未出现下一轮的开始提示，可以从索拉指南重新进入副本。
- 自动战斗能更准确地读取协奏能量，减少技能未能释放时的等待和辅助角色之间的切换。修复了穗穗释放共鸣技能后多切换一次的问题。
- 自动战斗选择切换角色时会考虑莉莉的睡眠持续时间，OCR 识别快捷键时也会保留自定义鼠标按键。

## v3.8.14 (2026-11-24)

- 网页云游戏：改为直接读取游戏视频流画面，不再截取浏览器窗口，浏览器最小化时也能正常截图（ok-script 3.0.13）。
- 网页云游戏：浏览器启动失败后再次启动无需重启 ok-ww（ok-script 3.0.12）。
- 任务出错停止时，即使错误发生在等待之后也会保存截图，并保存到 `screenshots/error/`，文件名形如 `error_DailyTask_CannotFindException`（ok-script 3.0.11）。
- 「3.8 拉海洛方块·逆转」：落点预览不匹配时不再每次都保存截图，仍会重试并记录警告。

## v3.8.13 (2026-11-23)

- 「3.8 拉海洛方块·逆转」：关卡消除的方块比预测多时（爆破方块、故障方块）不再中断。
- 「3.8 拉海洛方块·逆转」：会关闭新关卡中盖住棋盘的机制说明，并能识别有四个方块槽的棋盘。
- 「3.8 拉海洛方块·逆转」：棋盘上边框上下偏移几像素时也能正确识别。

## v3.8.12 (2026-11-22)

- 日常任务重新排在任务列表第一位。
- 命令行说明改为使用任务类名启动任务（如 `-t DailyTask -e`），不再使用列表序号，并列出常用任务的类名。

## v3.8.11 (2026-11-22)

- 发布下方 v3.8.10 的更新内容（v3.8.10 未正式发布），无其他用户可见变化。

## v3.8.10 (2026-11-22)

- 新增手动任务「刷共鸣者材料」，按索拉指南的培养目标刷取：先清理声骸套装梦魇聚落（不消耗结晶波片），优先刷共鸣者突破材料和技能升级材料（遵守技能升级材料每周 3 次领取限制），再用剩余结晶波片刷声骸套装无音区。仅支持简体中文游戏界面和 16:9。
- 「📅 每日任务」的「刷什么」新增「培养目标」选项，按「刷共鸣者材料」任务的设置刷取。
- 日志页新增「导出日志」按钮（ok-script 3.0.10）。

## v3.8.9 (2026-11-20)

- 修复「3.8 GalGame」任务在更多首次引导处卡住的问题，包括「点击【档案存储】」引导、「疲劳」多页说明弹窗，以及切换日程页签时触发的特别委托引导。

## v3.8.8 (2026-11-20)

- 修复「3.8 GalGame」任务在首次日程休息引导（「执行【休息】类行为后，会【减少】疲劳」）处卡住的问题，并在「档案管理」界面遮挡活动奖励入口时先将其关闭再重试。

## v3.8.7 (2026-11-20)

- 修复「3.8 GalGame」任务在菜单切换动画期间无法打开或返回活动奖励页的问题。
- 调整每日任务顺序：梦魇巢穴改为在消耗波片后运行；若已领取无音区奖励，会先领取每日奖励再刷梦魇巢穴。
- 改进无音区刷取：战斗尚未结束导致无法领奖时继续在同一场地战斗，并通过文字识别定位「重新挑战」按钮（识别不到时回退至默认坐标）。

## v3.8.6 (2026-11-20)

- 在日常活动中新增简体中文专用任务「3.8 GalGame」。请从「第二索拉：未名之梦」活动页启动，任务会推进学期并领取可用的活动奖励。

## v3.8.5 (2026-11-20)

- 在日常活动顶部新增 Windows PC 端简体中文专用任务「3.8 拉海洛方块·逆转」。请先打开活动关卡列表，并保持游戏窗口在前台。任务会尝试挑战已解锁且未通关的难度，并在每次通关后返回列表。
- 支持双托盘和三托盘棋盘，包括带固定灰色角块的 4500 分关卡。每次放下方块前都会核对落点预览。
- 修复传送点图标重叠时复活传送中断的问题。最近的传送点无法使用时，任务会尝试附近的其他传送点。

## v3.8.5-beta.2 (2026-11-18)

- 维护版本：更新了 GitHub 发布说明生成方式，无其他面向用户的变更。

## v3.8.4 (2026-11-18)

- 恢复 1080p 网页云游戏支持，优先使用 Edge，并修正 HDR 显示器上的截图颜色。
- 改进云游戏战斗中的目标和血条识别，支持长动作条及压缩后的低血量血条。
- 新增云游戏断线弹窗恢复处理（错误 1020 和 4012）。

## v3.8.3 (2026-11-15)

- 新增可选的 Pynput 输入方式，默认仍使用 PostMessage。

## v3.8.2 (2026-11-15)

- 文字识别升级至 PP-OCRv6 small 模型。

## v3.8.1 (2026-11-14)

- 风险提示：使用本工具可能导致账号被封禁。如果你不清楚自己在做什么，请不要使用。
- 修复通过命令行（`-t`/`-e`）启动的任务在游戏启动后不执行的问题。
- 下拉菜单和任务列表筛选更流畅。

## v3.8.0-beta.1 (2026-11-12)

- 新增Lily的自动战斗。
- 新增绯雪新皮肤识别。
- 重新挑战深塔时自动关闭可能出现的角色介绍。
- 按所选界面语言显示更新说明，缺少翻译时显示英语。
- 新增独立PyAppify更新管理器。

## v3.7.20 (2026-11-11)

- 新增便携版程序压缩包。
- 更新仓库仅保留最新30个版本。
- 新增统一多账号界面中的分别配置选项。
- 修复赞妮的自动战斗的问题。
- 修复编队界面开始挑战的问题。
- 便携版发布不再包含安装程序或代码签名。

## v3.7.20-beta.8 (2026-11-11)

- 便携版发布不再包含安装程序或代码签名。

## v3.7.20-beta.7 (2026-11-11)

- 国服便携版压缩包支持通过MirrorChyan分发。

## v3.7.20-beta.6 (2026-11-11)

- 新增统一多账号界面中的分别配置选项。
- 修复赞妮的自动战斗的问题。
- 修复编队界面开始挑战的问题。

## v3.7.20-beta.5 (2026-11-10)

- 更新仓库仅保留最新30个版本。

## v3.7.20-beta.4 (2026-11-10)

- 维护版本，未记录额外的用户可见变更。

## v3.7.20-beta.3 (2026-11-10)

- 维护版本，未记录额外的用户可见变更。

## v3.7.20-beta.2 (2026-11-10)

- 新增便携版程序压缩包。

## v3.7.20-beta.1 (2026-11-06)

- 维护版本，未记录额外的用户可见变更。

## v3.7.19 (2026-11-05)

- 维护版本，未记录额外的用户可见变更。

## v3.7.18 (2026-11-04)

- 仅在游戏退出后检查程序更新。

## v3.7.17 (2026-11-04)

- 移除旧版多账号配置页。
- 移除赞助链接。

## v3.7.16 (2026-11-04)

- 移除界面中的下载与社群链接。
- 更新源码安装说明。

## v3.7.15 (2026-11-04)

- 移除旧版角色代码页。

## v3.7.14 (2026-11-04)

- 优化角色自动战斗。
- 优化角色识别。
- 修复自动拾取时避免心钥交互的问题。
- 更新下载链接。
- 新增带有任务分组与主题游戏图标的Qt界面。
- 更新跳过剧情图标。

## v3.7.14-beta.7 (2026-11-03)

- 更新跳过剧情图标。

## v3.7.14-beta.6 (2026-11-03)

- 维护版本，未记录额外的用户可见变更。

## v3.7.14-beta.5 (2026-11-03)

- 维护版本，未记录额外的用户可见变更。

## v3.7.14-beta.4 (2026-11-03)

- 维护版本，未记录额外的用户可见变更。

## v3.7.14-beta.3 (2026-11-03)

- 新增带有任务分组与主题游戏图标的Qt界面。

## v3.7.14-beta.2 (2026-11-01)

- 更新下载链接。

## v3.7.14-beta.1 (2026-11-01)

- 优化角色自动战斗。
- 优化角色识别。
- 修复自动拾取时避免心钥交互的问题。

## v3.7.13 (2026-10-30)

- 新增无音消除前置完成后自动挑战终局冲分。
- 修复开始提示消失后的深塔战斗检测的问题。

## v3.7.13-beta.1 (2026-10-29)

- 修复开始提示消失后的深塔战斗检测的问题。

## v3.7.12 (2026-10-28)

- 新增无音消除自动化。
- 修复宽屏穗穗界面识别的问题。
- 修复重启一次性战斗任务前重置状态的问题。
- 修复自动拾取时避免心钥交互的问题。
- 新增导入后查看队伍说明。
- 新增识别并导出当前队伍。
- 优化洛可可的自动战斗。

## v3.7.12-beta.2 (2026-10-28)

- 修复重启一次性战斗任务前重置状态的问题。
- 修复自动拾取时避免心钥交互的问题。
- 新增导入后查看队伍说明。
- 新增识别并导出当前队伍。
- 优化洛可可的自动战斗。

## v3.7.12-beta.1 (2026-10-27)

- 新增无音消除自动化。
- 修复宽屏穗穗界面识别的问题。

## v3.7.11 (2026-10-25)

- 新增自动识别游戏资源质量。
- 修复双治疗队伍中主输出角色上场的问题。
- 新增每个账号分别配置任务。
- 新增凌阳、秋水、灯灯、秧秧的自动战斗。
- 修复带色跳过图标与宽屏任务确认的问题。

## v3.7.11-beta.3 (2026-10-25)

- 修复带色跳过图标与宽屏任务确认的问题。

## v3.7.11-beta.2 (2026-10-24)

- 新增每个账号分别配置任务。
- 新增凌阳、秋水、灯灯、秧秧的自动战斗。

## v3.7.11-beta.1 (2026-10-23)

- 维护版本，未记录额外的用户可见变更。

## v3.7.10 (2026-10-23)

- 维护版本，未记录额外的用户可见变更。

## v3.7.9 (2026-10-23)

- 修复工坊访问错误与失效下载链接的问题。

## v3.7.8 (2026-10-23)

- 更新自定义队伍工坊。

## v3.7.7 (2026-10-22)

- 新增锁瞑的自动战斗。

## v3.7.6 (2026-10-21)

- 新增HDR与Auto HDR截图方式。
- 优化根据卦象栏结束卜灵强化重击。
- 修复禁用或重启后重置自动战斗状态的问题。
- 更新角色与任务名称翻译。
- 优化治疗角色站场时间与切人优先级。
- 新增滚动查看较长的队伍说明。

## v3.7.5 (2026-10-08)

- 优化移动拾取声骸前校正镜头朝向。
- 修复双辅助队伍中爱弥斯无变奏上场的问题。
- 修复莫宁飞行状态被误判为击飞的问题。
- 优化战斗索敌、冷却检查与切人。
- 优化心的自动战斗。

## v3.7.4 (2026-10-05)

- 修复4费首领声骸刷取的问题。
- 新增雷主自动战斗。
- 修复日常后刷取声骸的每小时统计的问题。

## v3.7.3 (2026-10-03)

- 更新批量强化声骸。
- 修复角色死亡后恢复刷取的问题。
- 新增直接传送到特异梦魇首领。
- 修复梦魇聚落刷取的问题。

## v3.7.2 (2026-10-03)

- 维护版本，未记录额外的用户可见变更。

## v3.7.1 (2026-10-01)

- 更新配置的游戏启动参数。
- 更新无音区刷取。
- 新增心的自动战斗。

## v3.7.0 (2026-10-01)

- 更新游戏3.7兼容性。
- 修复多账号登录与切换的问题。
- 修复夏空的自动战斗的问题。
- 新增导入与内置队伍代码切换。
- 修复对话确认按钮识别的问题。
- 新增工坊队伍浏览、搜索与导入。
- 修复所有账号完成日常后的结果状态的问题。

## v3.6.9-beta.1 (2026-09-25)

- 修复对话确认按钮识别的问题。
- 新增工坊队伍浏览、搜索与导入。
- 修复所有账号完成日常后的结果状态的问题。

## v3.6.8 (2026-09-11)

- 新增景燃的自动战斗。
- 更新赞妮、菲比、漂泊者的自动战斗。

## v3.6.7 (2026-09-06)

- 优化露西、丽贝卡、莫宁的自动战斗。
- 修复索拉指南打开与导航的问题。
- 优化防止抢占鼠标。
- 新增凌阳的自动战斗。
- 新增角色识别。
- 优化自动登录。

## v3.6.7-beta.2 (2026-09-05)

- 新增凌阳的自动战斗。
- 新增角色识别。

## v3.6.7-beta.1 (2026-08-29)

- 优化露西、丽贝卡、莫宁的自动战斗。
- 修复索拉指南打开与导航的问题。
- 优化防止抢占鼠标。

## v3.6.6 (2026-08-27)

- 修复工坊队伍链接处理的问题。

## v3.6.6-beta.1 (2026-08-25)

- 修复工坊队伍链接处理的问题。

## v3.6.5 (2026-08-24)

- 修复索拉指南打开与导航的问题。
- 优化清霄、赞妮、菲比、漂泊者的自动战斗。

## v3.6.4 (2026-08-21)

- 维护版本，未记录额外的用户可见变更。

## v3.6.3 (2026-08-21)

- 维护版本，未记录额外的用户可见变更。

## v3.6.2 (2026-08-20)

- 维护版本，未记录额外的用户可见变更。

## v3.6.1 (2026-08-20)

- 维护版本，未记录额外的用户可见变更。

## v3.6.0 (2026-08-20)

- 更新游戏3.6兼容性。
- 新增清霄的自动战斗。
- 优化自定义队伍管理。
- 新增删除自定义队伍。
- 修复自定义队伍文件夹无法读取的问题。
- 修复风主形态初始化的问题。
- 更新批量合成声骸。
- 优化编队界面开始挑战。

## v3.5.32 (2026-08-18)

- 新增自定义队伍工坊。
- 新增未拾取声骸时重试梦魇聚落。
- 更新下载链接。
- 优化自定义队伍管理。
- 修复缺少DLL导致的启动失败的问题。

## v3.5.32-beta.2 (2026-08-18)

- 优化自定义队伍管理。

## v3.5.32-beta.1 (2026-08-18)

- 新增自定义队伍工坊。
- 新增未拾取声骸时重试梦魇聚落。
- 更新下载链接。

## v3.5.31 (2026-08-17)

- 更新启动器。
- 修复程序启动的问题。

## v3.5.30 (2026-08-17)

- 优化程序界面。

## v3.5.29 (2026-08-17)

- 不再通过旧版启动器检查更新。

## v3.5.28 (2026-08-17)

- 新增90级周本首领选择。
- 优化赞妮、菲比、漂泊者的自动战斗。
- 新增多分辨率声骸强化。
- 新增21:9宽屏声骸合成。
- 修复爱弥斯等待治疗角色变奏时卡住的问题。
- 新增默认启用自定义任务。
- 更新下载链接。
- 更新源码安装说明。
- 优化赞妮、菲比的自动战斗。
- 优化便携版下载体积。
- 新增启动器中的官网链接。

## v3.5.28-beta.9 (2026-08-16)

- 新增启动器中的官网链接。

## v3.5.28-beta.8 (2026-08-16)

- 优化便携版下载体积。

## v3.5.28-beta.7 (2026-08-16)

- 维护版本，未记录额外的用户可见变更。

## v3.5.28-beta.6 (2026-08-16)

- 维护版本，未记录额外的用户可见变更。

## v3.5.28-beta.5 (2026-08-10)

- 优化赞妮、菲比的自动战斗。

## v3.5.28-beta.4 (2026-08-09)

- 新增默认启用自定义任务。
- 更新下载链接。
- 更新源码安装说明。

## v3.5.28-beta.3 (2026-08-08)

- 修复爱弥斯等待治疗角色变奏时卡住的问题。

## v3.5.28-beta.2 (2026-08-08)

- 维护版本，未记录额外的用户可见变更。

## v3.5.28-beta.1 (2026-08-08)

- 新增90级周本首领选择。
- 优化赞妮、菲比、漂泊者的自动战斗。
- 新增多分辨率声骸强化。
- 新增21:9宽屏声骸合成。

## v3.5.27 (2026-08-06)

- 新增宽屏乐园自动化。
- 优化爱弥斯、达妮娅、千咲的自动战斗。
- 优化爱弥斯、达妮娅、穗穗的自动战斗。
- 新增战斗前切换治疗角色。

## v3.5.27-beta.5 (2026-08-05)

- 维护版本，未记录额外的用户可见变更。

## v3.5.27-beta.4 (2026-08-05)

- 维护版本，未记录额外的用户可见变更。

## v3.5.27-beta.3 (2026-08-05)

- 新增宽屏乐园自动化。
- 优化爱弥斯、达妮娅、千咲的自动战斗。
- 优化爱弥斯、达妮娅、穗穗的自动战斗。
- 新增战斗前切换治疗角色。

## v3.5.26-beta.1 (2026-08-04)

- 新增宽屏乐园自动化。
- 优化爱弥斯、达妮娅、千咲的自动战斗。

## v3.5.25 (2026-08-03)

- 优化穗穗的自动战斗。
- 新增21:9宽屏适配。
- 优化21:9宽屏适配。
- 新增21:9宽屏登录。
- 修复长按切人导致爱弥斯重击循环的问题。
- 优化秧秧新形态自动战斗。
- 优化程序界面。

## v3.5.25-beta.11 (2026-08-02)

- 优化秧秧新形态自动战斗。

## v3.5.25-beta.10 (2026-08-02)

- 修复长按切人导致爱弥斯重击循环的问题。

## v3.5.25-beta.9 (2026-08-02)

- 维护版本，未记录额外的用户可见变更。

## v3.5.25-beta.8 (2026-08-02)

- 新增21:9宽屏登录。

## v3.5.25-beta.7 (2026-08-01)

- 维护版本，未记录额外的用户可见变更。

## v3.5.25-beta.6 (2026-08-01)

- 优化21:9宽屏适配。

## v3.5.25-beta.5 (2026-07-31)

- 维护版本，未记录额外的用户可见变更。

## v3.5.25-beta.4 (2026-07-31)

- 优化穗穗的自动战斗。
- 新增21:9宽屏适配。

## v3.5.24-beta.3 (2026-07-31)

- 维护版本，未记录额外的用户可见变更。

## v3.5.24-beta.2 (2026-07-31)

- 新增21:9宽屏适配。

## v3.5.24-beta.1 (2026-07-30)

- 优化穗穗的自动战斗。

## v3.5.23 (2026-07-30)

- 优化穗穗的自动战斗。
- 优化秧秧新形态自动战斗。

## v3.5.22 (2026-07-30)

- 修复无音区刷取的问题。

## v3.5.21 (2026-07-30)

- 修复秧秧新形态自动战斗的问题。
- 新增穗穗的自动战斗。
- 优化穗穗的自动战斗。
- 优化梦魇巢穴刷取。

## v3.5.20 (2026-07-29)

- 维护版本，未记录额外的用户可见变更。

## v3.5.19 (2026-07-27)

- 修复弹窗阻止进入挑战的问题。
- 新增日常任务配置错误提示。
- 修复每周乐园任务的问题。
- 移除旧版自动肉鸽任务。

## v3.5.19-beta.1 (2026-07-26)

- 修复弹窗阻止进入挑战的问题。
- 新增日常任务配置错误提示。

## v3.5.18 (2026-07-26)

- 更新启动器。
- 优化日常任务执行。

## v3.5.17 (2026-07-25)

- 维护版本，未记录额外的用户可见变更。

## v3.5.16 (2026-07-25)

- 新增首次运行程序时启动游戏。

## v3.5.15 (2026-07-25)

- 新增日常完成后继续刷4费首领。
- 日常任务先刷梦魇巢穴，再消耗体力。
- 修复梦魇巢穴刷取的问题。

## v3.5.15-beta.2 (2026-07-24)

- 日常任务先刷梦魇巢穴，再消耗体力。

## v3.5.15-beta.1 (2026-07-24)

- 新增日常完成后继续刷4费首领。

## v3.5.14 (2026-07-24)

- 新增超过1000个弃置声骸时自动合成。

## v3.5.13 (2026-07-24)

- 修复启动器中的程序图标的问题。

## v3.5.12 (2026-07-23)

- 新增启动器中的程序图标。

## v3.5.11 (2026-07-23)

- 优化达到日常声骸目标后退出梦魇副本。
- 修复菲比、赞妮的自动战斗的问题。
- 更新角色形态与变体名称。
- 修复剧情与任务跳过的问题。
- 修复体力不足240时运行日常的问题。
- 优化程序界面。
- 修复角色形态与变体名称的问题。
- 优化每周乐园任务。

## v3.5.11-beta.3 (2026-07-22)

- 优化达到日常声骸目标后退出梦魇副本。
- 修复菲比、赞妮的自动战斗的问题。
- 更新角色形态与变体名称。
- 修复剧情与任务跳过的问题。
- 修复体力不足240时运行日常的问题。
- 优化程序界面。

## v3.5.10-beta.2 (2026-07-22)

- 修复剧情与任务跳过的问题。
- 修复体力不足240时运行日常的问题。

## v3.5.10-beta.1 (2026-07-20)

- 优化达到日常声骸目标后退出梦魇副本。
- 修复菲比、赞妮的自动战斗的问题。
- 更新角色形态与变体名称。

## v3.5.9 (2026-07-18)

- 优化赞妮、菲比、守岸人的自动战斗。

## v3.5.8 (2026-07-17)

- 优化直接传送到指定4费首领。
- 优化梦魇巢穴刷取。

## v3.5.7 (2026-07-14)

- 修复梦魇巢穴刷取的问题。

## v3.5.6 (2026-07-14)

- 更新梦魇巢穴刷取。
- 更新梦魇聚落刷取。

## v3.5.5 (2026-07-12)

- 优化编队界面开始挑战。

## v3.5.4 (2026-07-12)

- 新增游戏3.5新增角色皮肤识别。

## v3.5.3 (2026-07-12)

- 新增签名的Windows程序。

## v3.5.2 (2026-07-11)

- 优化索拉指南打开与导航。
- 优化编队界面开始挑战。
- 修复角色识别的问题。

## v3.5.1 (2026-07-11)

- 更新梦魇巢穴刷取。
- 更新角色与任务名称翻译。
- 优化自动登录。

## v3.5.0 (2026-07-10)

- 新增秧秧新形态自动战斗。
- 更新无音区刷取。
- 修复使用备用体力的问题。
- 优化乐园挑战失败后返回。
- 优化角色切换。

## v3.4.18-beta.1 (2026-07-07)

- 优化乐园挑战失败后返回。
- 优化角色切换。

## v3.4.17 (2026-07-01)

- 优化绯雪、洛瑟菈、维里奈、露西、丽贝卡的自动战斗。
- 修复赞妮、菲比的自动战斗的问题。
- 修复每周乐园任务的问题。

## v3.4.16 (2026-06-30)

- 优化日常任务导航。
- 优化每周乐园任务。

## v3.4.15 (2026-06-28)

- 修复多账号登录与切换的问题。
- 优化绯雪、洛瑟菈的自动战斗。

## v3.4.14 (2026-06-26)

- 修复丽贝卡的自动战斗的问题。
- 优化维里奈的自动战斗。

## v3.4.13 (2026-06-25)

- 修复爬墙时错误进入战斗的问题。
- 优化每周乐园任务。

## v3.4.12 (2026-06-25)

- 修复琳奈的自动战斗的问题。
- 优化绯雪、洛瑟菈的自动战斗。
- 修复乐园奖励选择的问题。

## v3.4.11 (2026-06-24)

- 优化每周乐园任务。
- 优化复活传送前打开地图。
- 优化琳奈、卜灵的自动战斗。
- 更新角色与任务名称翻译。

## v3.4.10 (2026-06-22)

- 新增丽贝卡的自动战斗。
- 优化露西、洛瑟菈的自动战斗。
- 修复角色工具快捷键设置的问题。

## v3.4.10-beta.1 (2026-06-21)

- 新增丽贝卡的自动战斗。
- 优化露西、洛瑟菈的自动战斗。

## v3.4.9 (2026-06-21)

- 修复战斗状态检测的问题。
- 更新角色与任务名称翻译。

## v3.4.8 (2026-06-19)

- 优化洛瑟菈的自动战斗。
- 优化角色切换。
- 优化洛瑟菈、绯雪的自动战斗。
- 新增自定义索拉指南快捷键。
- 修复梦魇巢穴刷取的问题。
- 修复每周乐园任务的问题。
- 修复复活传送前打开地图的问题。
- 新增露西的自动战斗。
- 优化角色自动战斗。
- 修复角色识别的问题。

## v3.4.8-beta.4 (2026-06-18)

- 修复每周乐园任务的问题。
- 修复复活传送前打开地图的问题。

## v3.4.8-beta.3 (2026-06-18)

- 新增自定义索拉指南快捷键。
- 修复梦魇巢穴刷取的问题。

## v3.4.8-beta.2 (2026-06-18)

- 优化角色切换。
- 优化洛瑟菈、绯雪的自动战斗。

## v3.4.8-beta.1 (2026-06-18)

- 优化洛瑟菈的自动战斗。

## v3.4.7 (2026-06-16)

- 修复无音区刷取的问题。
- 修复日常任务执行的问题。
- 新增洛瑟菈的自动战斗。
- 修复角色死亡后恢复刷取的问题。
- 修复索拉指南打开与导航的问题。
- 新增每周乐园任务。
- 更新游戏内飞讯跳过。
- 新增记住角色代码模式选择。
- 优化爱弥斯、绯雪的自动战斗。
- 优化弗洛洛、守岸人的自动战斗。
- 新增洛瑟菈的自动战斗。
- 优化维里奈、卡提希娅、琳奈的自动战斗。
- 新增日常完成后继续消耗剩余体力。

## v3.4.7-beta.9 (2026-06-16)

- 新增日常完成后继续消耗剩余体力。

## v3.4.7-beta.8 (2026-06-16)

- 新增洛瑟菈的自动战斗。
- 优化维里奈、卡提希娅、琳奈的自动战斗。

## v3.4.7-beta.7 (2026-06-15)

- 新增每周乐园任务。
- 优化弗洛洛、守岸人的自动战斗。

## v3.4.7-beta.6 (2026-06-15)

- 更新游戏内飞讯跳过。
- 新增记住角色代码模式选择。
- 优化爱弥斯、绯雪的自动战斗。

## v3.4.7-beta.5 (2026-06-14)

- 优化每周乐园任务。

## v3.4.7-beta.4 (2026-06-14)

- 新增每周乐园任务。

## v3.4.7-beta.3 (2026-06-14)

- 修复索拉指南打开与导航的问题。

## v3.4.7-beta.2 (2026-06-14)

- 新增洛瑟菈的自动战斗。
- 修复角色死亡后恢复刷取的问题。

## v3.4.7-beta.1 (2026-06-12)

- 修复无音区刷取的问题。
- 修复日常任务执行的问题。

## v3.4.6 (2026-06-11)

- 程序启动后自动关闭启动器。

## v3.4.5-beta.2 (2026-06-11)

- 程序启动后自动关闭启动器。

## v3.4.5-beta.1 (2026-06-11)

- 程序启动后自动关闭启动器。

## v3.4.4 (2026-06-10)

- 维护版本，未记录额外的用户可见变更。

## v3.4.3 (2026-06-10)

- 修复日常任务执行的问题。

## v3.4.2 (2026-06-09)

- 修复日常活跃奖励领取的问题。

## v3.4.1 (2026-06-09)

- 修复日常任务执行的问题。
- 修复副本传送的问题。
- 更新索拉指南打开与导航。

## v3.4.0 (2026-06-09)

- 更新游戏3.4兼容性。
- 更新索拉指南打开与导航。
- 修复国际服登录窗口的问题。

## v3.3.81-beta.1 (2026-06-06)

- 修复国际服登录窗口的问题。

## v3.3.80 (2026-06-06)

- 维护版本，未记录额外的用户可见变更。

## v3.3.79 (2026-06-06)

- 维护版本，未记录额外的用户可见变更。

## v3.3.78 (2026-06-06)

- 维护版本，未记录额外的用户可见变更。

## v3.3.77 (2026-06-06)

- 维护版本，未记录额外的用户可见变更。

## v3.3.76 (2026-06-06)

- 维护版本，未记录额外的用户可见变更。

## v3.3.75 (2026-06-06)

- 修复国际服登录窗口的问题。
- 修复日常任务执行的问题。
- 更新启动器。
- 优化自定义角色代码编辑页。
- 优化角色与任务名称翻译。
- 修复双倍奖励活动期间的传送的问题。
- 修复缺少PATH环境变量时的启动的问题。

## v3.3.75-beta.6 (2026-06-05)

- 修复缺少PATH环境变量时的启动的问题。

## v3.3.75-beta.5 (2026-06-05)

- 维护版本，未记录额外的用户可见变更。

## v3.3.75-beta.4 (2026-06-05)

- 优化自定义角色代码编辑页。
- 优化角色与任务名称翻译。
- 修复双倍奖励活动期间的传送的问题。

## v3.3.75-beta.3 (2026-06-05)

- 更新启动器。

## v3.3.75-beta.2 (2026-06-05)

- 修复日常任务执行的问题。

## v3.3.75-beta.1 (2026-06-05)

- 修复国际服登录窗口的问题。

## v3.3.74 (2026-06-05)

- 更新签名的Windows程序。

## v3.3.73 (2026-06-04)

- 新增签名的Windows程序。

## v3.3.72 (2026-06-03)

- 维护版本，未记录额外的用户可见变更。

## v3.3.71 (2026-06-03)

- 新增自定义角色代码编辑页。

## v3.3.70 (2026-06-03)

- 维护版本，未记录额外的用户可见变更。

## v3.3.69 (2026-06-01)

- 优化千咲的自动战斗。
- 优化程序界面。

## v3.3.68 (2026-06-01)

- 修复半自动肉鸽任务的问题。

## v3.3.67 (2026-06-01)

- 修复自动登录的问题。
- 优化日常任务执行。

## v3.3.66 (2026-05-31)

- 修复月卡奖励处理的问题。
- 修复自动登录的问题。

## v3.3.65 (2026-05-30)

- 修复绯雪的自动战斗的问题。
- 优化4费首领声骸刷取。

## v3.3.64 (2026-05-30)

- 维护版本，未记录额外的用户可见变更。

## v3.3.63 (2026-05-30)

- 更新启动器。

## v3.3.62 (2026-05-30)

- 维护版本，未记录额外的用户可见变更。

## v3.3.61 (2026-05-30)

- 新增更新日志显示。

## v3.3.60 (2026-05-30)

- 修复日常任务导航的问题。
- 优化尤诺的自动战斗。
- 修复日常完成后退出的问题。

## v3.3.59 (2026-05-28)

- 优化琳奈的自动战斗。

## v3.3.58 (2026-05-28)

- 修复弗洛洛的自动战斗的问题。

## v3.3.57 (2026-05-28)

- 修复角色切换的问题。
- 优化战斗索敌、冷却检查与切人。

## v3.3.56 (2026-05-26)

- 维护版本，未记录额外的用户可见变更。

## v3.3.55 (2026-05-26)

- 维护版本，未记录额外的用户可见变更。

## v3.3.54 (2026-05-26)

- 优化弗洛洛的自动战斗。

## v3.3.53 (2026-05-26)

- 修复程序启动的问题。

## v3.3.52 (2026-05-26)

- 新增在设置中隐藏游戏UID。

## v3.3.51 (2026-05-25)

- 更新英伟达显卡设置提示。
- 修复梦魇巢穴刷取的问题。

## v3.3.50 (2026-05-24)

- 更新英伟达显卡设置提示。
- 优化角色自动战斗。

## v3.3.49 (2026-05-24)

- 优化角色自动战斗。
- 修复无铭探索者刷取的问题。

## v3.3.48 (2026-05-24)

- 新增直接传送到指定4费首领。
- 新增日常任务分组选项。
- 优化副本传送。
- 优化爱弥斯的自动战斗。
- 优化爱弥斯、达妮娅、千咲的自动战斗。

## v3.3.47-beta.1 (2026-05-23)

- 新增直接传送到指定4费首领。
- 新增日常任务分组选项。
- 优化副本传送。
- 优化爱弥斯的自动战斗。

## v3.3.46 (2026-05-22)

- 修复角色自动战斗的问题。

## v3.3.45 (2026-05-22)

- 优化角色自动战斗。
- 新增角色死亡后恢复刷取。

## v3.3.44 (2026-05-22)

- 修复角色自动战斗的问题。

## v3.3.43 (2026-05-21)

- 修复角色自动战斗的问题。

## v3.3.42 (2026-05-21)

- 更新角色切换。

## v3.3.41 (2026-05-21)

- 新增达妮娅的自动战斗。

## v3.3.40 (2026-05-21)

- 维护版本，未记录额外的用户可见变更。

## v3.3.39 (2026-05-21)

- 修复暂停后继续任务与导出日志的问题。

## v3.3.38 (2026-05-20)

- 优化多账号日常任务。
- 优化批量强化声骸。

## v3.3.37 (2026-05-20)

- 新增多账号登录与切换。
- 优化界面导航与显卡滤镜提示。

## v3.3.36 (2026-05-18)

- 优化多账号日常任务。

## v3.3.35 (2026-05-18)

- 维护版本，未记录额外的用户可见变更。

## v3.3.34 (2026-05-18)

- 修复批量强化声骸的问题。

## v3.3.33 (2026-05-17)

- 修复防止抢占鼠标的问题。

## v3.3.32 (2026-05-17)

- 修复多账号登录与切换的问题。

## v3.3.31 (2026-05-17)

- 修复识别模板缺失的问题。

## v3.3.30 (2026-05-17)

- 优化多账号日常任务。

## v3.3.29 (2026-05-17)

- 修复多账号日常任务的问题。
- 更新游戏内飞讯跳过。

## v3.3.28 (2026-05-16)

- 修复多账号日常任务的问题。

## v3.3.27 (2026-05-15)

- 优化索拉指南打开与导航。

## v3.3.26 (2026-05-14)

- 修复使用备用体力的问题。
- 更新双倍奖励活动期间的传送。

## v3.3.25 (2026-05-13)

- 修复角色死亡后恢复刷取的问题。
- 优化菲比、洛可可的自动战斗。

## v3.3.23 (2026-05-09)

- 修复无铭探索者刷取的问题。

## v3.3.22 (2026-05-09)

- 修复使用备用体力的问题。

## v3.3.21 (2026-05-08)

- 新增声骸强化成功后暂停。
- 新增首领战斗后切换治疗角色。

## v3.3.20 (2026-05-08)

- 维护版本，未记录额外的用户可见变更。

## v3.3.19 (2026-05-08)

- 优化卡提希娅的自动战斗。

## v3.3.18 (2026-05-07)

- 优化多账号日常任务。
- 优化莫宁、绯雪、西格莉卡的自动战斗。
- 更新下载链接。

## v3.3.17 (2026-05-06)

- 修复梦魇巢穴刷取的问题。

## v3.3.16 (2026-05-06)

- 修复日常任务执行的问题。
- 修复副本传送的问题。

## v3.3.15 (2026-05-06)

- 新增莫宁新皮肤识别。

## v3.3.14 (2026-05-04)

- 修复角色重击的问题。

## v3.3.13 (2026-05-04)

- 优化绯雪的自动战斗。

## v3.3.12 (2026-05-04)

- 新增绯雪的自动战斗。
- 新增GPU文字识别的显卡驱动检查。

## v3.3.11 (2026-05-03)

- 修复战斗后切人拾取声骸的问题。

## v3.3.10 (2026-05-03)

- 更新梦魇巢穴刷取。

## v3.3.9 (2026-05-03)

- 更新批量强化声骸。

## v3.3.8 (2026-05-03)

- 修复文字识别的问题。

## v3.3.7 (2026-05-03)

- 更新剧情与任务跳过。
- 修复月卡奖励处理的问题。

## v3.3.6 (2026-05-02)

- 维护版本，未记录额外的用户可见变更。

## v3.3.5 (2026-05-02)

- 修复批量合成声骸的问题。

## v3.3.4 (2026-05-02)

- 修复多账号登录与切换的问题。

## v3.3.3 (2026-04-30)

- 修复角色重击的问题。

## v3.3.2 (2026-04-30)

- 维护版本，未记录额外的用户可见变更。

## v3.3.1 (2026-04-30)

- 更新游戏3.3兼容性。

## v3.2.12 (2026-04-25)

- 更新下载链接。

## v3.2.11 (2026-04-23)

- 优化NPU文字识别。

## v3.2.10 (2026-04-21)

- 优化西格莉卡的自动战斗。

## v3.2.9 (2026-04-21)

- 修复多账号登录与切换的问题。

## v3.2.8 (2026-04-14)

- 优化游戏内飞讯跳过。
- 更新韩语界面翻译。

## v3.2.7 (2026-04-12)

- 新增NPU驱动更新提示。

## v3.2.6 (2026-04-12)

- 维护版本，未记录额外的用户可见变更。

## v3.2.5 (2026-04-09)

- 新增游戏内飞讯跳过。

## v3.2.4 (2026-04-08)

- 修复剧情与任务跳过的问题。

## v3.2.3 (2026-04-08)

- 优化批量合成声骸。
- 新增繁体中文声骸合成。

## v3.2.2 (2026-04-07)

- 修复触发任务开关的问题。

## v3.2.1 (2026-04-06)

- 维护版本，未记录额外的用户可见变更。

## v3.2.0 (2026-04-06)

- 优化角色识别。

## v3.1.94 (2026-04-04)

- 移除云游戏支持。
- 修复副本传送的问题。
- 优化爱弥斯、琳奈、莫宁的自动战斗。

## v3.1.93 (2026-04-01)

- 优化多账号登录与切换。
- 优化陆·赫斯的自动战斗。

## v3.1.92 (2026-03-30)

- 修复西格莉卡的自动战斗的问题。

## v3.1.91 (2026-03-30)

- 优化游戏更新后的重启等待。
- 优化莫宁的自动战斗。

## v3.1.90 (2026-03-26)

- 新增日常完成后退出。
- 新增每个账号分别配置任务。
- 优化自动登录。

## v3.1.89 (2026-03-24)

- 维护版本，未记录额外的用户可见变更。

## v3.1.88 (2026-03-24)

- 修复自动登录的问题。
- 新增多账号登录与切换。

## v3.1.87 (2026-03-24)

- 修复战斗状态检测的问题。
- 优化无音区奖励领取。
- 优化战斗索敌、冷却检查与切人。

## v3.1.86 (2026-03-23)

- 修复角色自动战斗的问题。

## v3.1.85 (2026-03-23)

- 新增B站客户端登录。

## v3.1.84 (2026-03-22)

- 新增国服登录窗口操作。

## v3.1.83 (2026-03-21)

- 修复梦魇巢穴刷取的问题。

## v3.1.82 (2026-03-20)

- 维护版本，未记录额外的用户可见变更。

## v3.1.81 (2026-03-20)

- 修复无音区刷取的问题。

## v3.1.80 (2026-03-20)

- 新增西格莉卡的自动战斗。

## v3.1.79 (2026-03-20)

- 修复无音区刷取的问题。
- 新增计划任务运行。
- 修复日常活跃奖励领取的问题。

## v3.1.78 (2026-03-18)

- 更新下载链接。

## v3.1.77 (2026-03-18)

- 优化奥古斯塔的自动战斗。

## v3.1.76 (2026-03-18)

- 新增无铭探索者刷取。
- 优化自动登录。
- 优化副本传送。

## v3.1.75 (2026-03-17)

- 修复声骸属性识别与筛选的问题。

## v3.1.74 (2026-03-17)

- 修复声骸属性识别与筛选的问题。

## v3.1.73 (2026-03-17)

- 优化批量强化声骸。
- 修复无音区奖励领取的问题。
- 修复月卡奖励处理的问题。

## v3.1.72 (2026-03-16)

- 修复战斗后切人拾取声骸的问题。
- 优化剧情与任务跳过。

## v3.1.71 (2026-03-14)

- 修复梦魇巢穴刷取的问题。

## v3.1.70 (2026-03-13)

- 维护版本，未记录额外的用户可见变更。

## v3.1.69 (2026-03-13)

- 优化爱弥斯、琳奈的自动战斗。

## v3.1.68 (2026-03-13)

- 优化爱弥斯、琳奈的自动战斗。

## v3.1.67 (2026-03-13)

- 更新月卡奖励处理。

## v3.1.66 (2026-03-13)

- 更新月卡奖励处理。
- 修复游戏窗口变化时的截图报错的问题。

## v3.1.65 (2026-03-11)

- 优化NPU文字识别。
- 修复批量强化声骸的问题。

## v3.1.63 (2026-03-10)

- 优化NPU文字识别。

## v3.1.62 (2026-03-09)

- 维护版本，未记录额外的用户可见变更。

## v3.1.61 (2026-03-09)

- 新增计划任务运行。
- 更新角色与任务名称翻译。
- 优化维里奈的自动战斗。

## v3.1.59 (2026-03-09)

- 新增计划任务运行。

## v3.1.58 (2026-03-09)

- 修复自动选择Intel Ultra NPU的问题。
- 优化千咲的自动战斗。

## v3.1.57 (2026-03-07)

- 修复NPU文字识别的问题。
- 新增千咲的自动战斗。

## v3.1.56 (2026-03-06)

- 维护版本，未记录额外的用户可见变更。

## v3.1.55 (2026-03-06)

- 优化自动选择Intel Ultra NPU。

## v3.1.54 (2026-03-05)

- 新增自动选择Intel Ultra NPU。

## v3.1.53 (2026-03-03)

- 声骸强化任务仅在中文界面显示。

## v3.1.52 (2026-03-03)

- 优化索拉指南打开与导航。

## v3.1.51 (2026-03-02)

- 维护版本，未记录额外的用户可见变更。

## v3.1.50 (2026-03-02)

- 修复奥古斯塔的自动战斗的问题。

## v3.1.49 (2026-03-02)

- 优化战斗索敌、冷却检查与切人。
- 优化爱弥斯的自动战斗。

## v3.1.48 (2026-03-02)

- 维护版本，未记录额外的用户可见变更。

## v3.1.47 (2026-03-02)

- 修复战斗索敌、冷却检查与切人的问题。
- 修复无音区刷取的问题。

## v3.1.46 (2026-03-01)

- 优化战斗中的控物检查。
- 修复守岸人、维里奈的自动战斗的问题。

## v3.1.45 (2026-02-28)

- 优化守岸人、维里奈的自动战斗。

## v3.1.44 (2026-02-28)

- 新增声骸强化前开启同步调谐的提示。

## v3.1.43 (2026-02-28)

- 修复日常任务执行的问题。
- 修复4费首领声骸刷取的问题。

## v3.1.42 (2026-02-28)

- 优化日常任务执行。
- 优化自动登录。
- 优化漂泊者的自动战斗。

## v3.1.41 (2026-02-27)

- 优化琳奈的自动战斗。

## v3.1.40 (2026-02-27)

- 维护版本，未记录额外的用户可见变更。

## v3.1.39 (2026-02-27)

- 修复日常任务卡在唤取界面的问题。

## v3.1.38 (2026-02-27)

- 修复战斗结束后继续普攻的问题。

## v3.1.37 (2026-02-27)

- 修复云游戏支持的问题。

## v3.1.36 (2026-02-26)

- 优化声骸属性识别与筛选。

## v3.1.35 (2026-02-26)

- 优化声骸双爆属性检查。

## v3.1.34 (2026-02-26)

- 修复强化声骸后停留在背包的问题。

## v3.1.33 (2026-02-26)

- 新增在设置中切换截图方式。

## v3.1.32 (2026-02-26)

- 维护版本，未记录额外的用户可见变更。

## v3.1.31 (2026-02-26)

- 新增陆·赫斯的自动战斗。

## v3.1.30 (2026-02-26)

- 新增调试版程序。

## v3.1.29 (2026-02-25)

- 优化截图。

## v3.1.28 (2026-02-25)

- 修复战斗结束后继续普攻的问题。

## v3.1.27 (2026-02-25)

- 优化角色识别。

## v3.1.26 (2026-02-25)

- 修复启动超时的问题。

## v3.1.25 (2026-02-24)

- 修复无音频设备时开启后台静音的启动流程的问题。

## v3.1.24 (2026-02-24)

- 修复启动超时的问题。
- 优化剧情与任务跳过。

## v3.1.23 (2026-02-24)

- 修复角色识别的问题。

## v3.1.22 (2026-02-24)

- 优化声骸双爆属性检查。

## v3.1.21 (2026-02-24)

- 优化批量合成声骸。
- 更新声骸属性识别与筛选。
- 修复战斗结束后继续普攻的问题。
- 修复批量强化声骸的问题。

## v3.1.20 (2026-02-23)

- 修复战斗结束后继续普攻的问题。

## v3.1.19 (2026-02-19)

- 更新莫宁的自动战斗。
- 修复日常任务执行的问题。

## v3.1.18 (2026-02-18)

- 新增云游戏HDR截图。

## v3.1.17 (2026-02-18)

- 修复云游戏支持的问题。
- 优化体力识别与消耗。

## v3.1.16 (2026-02-18)

- 新增批量修改声骸主属性。

## v3.1.15 (2026-02-18)

- 修复强化时保留已锁定声骸的问题。

## v3.1.14 (2026-02-18)

- 修复强化时保留已锁定声骸的问题。

## v3.1.13 (2026-02-18)

- 修复4费首领声骸刷取的问题。

## v3.1.12 (2026-02-17)

- 修复批量强化声骸的问题。
- 优化日常任务导航。

## v3.1.11 (2026-02-16)

- 维护版本，未记录额外的用户可见变更。

## v3.1.10 (2026-02-16)

- 优化治疗角色站场时间与切人优先级。
- 优化爱弥斯的自动战斗。

## v3.1.9 (2026-02-16)

- 优化爱弥斯的自动战斗。
- 优化治疗角色站场时间与切人优先级。
- 优化4费首领声骸刷取。

## v3.1.8 (2026-02-15)

- 修复批量合成声骸的问题。
- 修复爱弥斯的自动战斗的问题。

## v3.1.7 (2026-02-15)

- 修复批量强化声骸的问题。

## v3.1.6 (2026-02-15)

- 优化爱弥斯的自动战斗。

## v3.1.5 (2026-02-14)

- 优化爱弥斯的自动战斗。
- 更新莫宁的自动战斗。

## v3.1.4 (2026-02-13)

- 优化爱弥斯的自动战斗。

## v3.1.3 (2026-02-13)

- 优化爱弥斯的自动战斗。

## v3.1.2 (2026-02-13)

- 优化爱弥斯、莫宁的自动战斗。

## v3.1.1 (2026-02-12)

- 优化批量强化声骸。

## v3.1.0 (2026-02-12)

- 新增批量强化声骸。

## v3.0.35 (2026-02-12)

- 移除自动切换工具轮盘。
- 优化防止抢占鼠标。
- 修复战斗后切人拾取声骸的问题。

## v3.0.34 (2026-02-11)

- 优化战斗状态检测。

## v3.0.33 (2026-02-11)

- 优化程序启动。
- 优化战斗后切人拾取声骸。
- 优化梦魇巢穴刷取。

## v3.0.32 (2026-02-11)

- 修复战斗状态检测的问题。

## v3.0.31 (2026-02-11)

- 新增浅色主题。
- 修复启动器窗口正常显示的问题。

## v3.0.30 (2026-02-11)

- 修复云游戏支持的问题。

## v3.0.29 (2026-02-09)

- 优化爱弥斯的自动战斗。

## v3.0.28 (2026-02-08)

- 优化梦魇巢穴刷取。

## v3.0.27 (2026-02-07)

- 更新无音区刷取。
- 优化琳奈、莫宁的自动战斗。
- 优化梦魇巢穴刷取。
- 优化战斗状态检测。

## v3.0.26 (2026-02-06)

- 新增爱弥斯的自动战斗。
- 优化千咲的自动战斗。
- 新增自动调整为16:9窗口。

## v3.0.25 (2026-01-30)

- 移除旧版Windows的云游戏支持。

## v3.0.24 (2026-01-30)

- 移除自动调整为16:9窗口。

## v3.0.23 (2026-01-29)

- 维护版本，未记录额外的用户可见变更。

## v3.0.22 (2026-01-29)

- 优化云游戏支持。
- 修复启动器窗口正常显示的问题。

## v3.0.21 (2026-01-21)

- 优化游戏更新后的重启等待。

## v3.0.20 (2026-01-20)

- 修复战斗中停止任务的问题。

## v3.0.19 (2026-01-20)

- 优化战斗状态检测。
- 优化战斗中的交互按键处理。
- 优化梦魇巢穴刷取。
- 优化散华、赞妮的自动战斗。
- 优化共鸣解放释放时机。

## v3.0.18 (2026-01-16)

- 优化战斗后切人拾取声骸。

## v3.0.17 (2026-01-16)

- 优化莫宁的自动战斗。

## v3.0.16 (2026-01-15)

- 新增莫宁的自动战斗。

## v3.0.15 (2026-01-13)

- 优化战斗后切人拾取声骸。

## v3.0.14 (2026-01-11)

- 更新云游戏使用说明。

## v3.0.13 (2026-01-10)

- 新增海维夏首领刷取。
- 优化体力识别与消耗。

## v3.0.12 (2026-01-09)

- 优化露帕的自动战斗。

## v3.0.11 (2026-01-08)

- 优化多显示器窗口处理。
- 优化游戏更新后自动重启游戏。

## v3.0.10 (2026-01-07)

- 新增游戏更新后自动重启游戏。

## v3.0.9 (2026-01-07)

- 维护版本，未记录额外的用户可见变更。

## v3.0.8 (2026-01-01)

- 优化战斗中的交互按键处理。
- 优化日常任务执行。

## v3.0.7 (2025-12-29)

- 优化战斗中的交互按键处理。
- 新增凝素领域15次挑战。

## v3.0.6 (2025-12-29)

- 更新日常消耗体力前先刷梦魇巢穴。

## v3.0.5 (2025-12-28)

- 修复梦魇巢穴刷取的问题。

## v3.0.4 (2025-12-28)

- 修复梦魇巢穴刷取的问题。

## v3.0.3 (2025-12-28)

- 修复梦魇巢穴刷取的问题。

## v3.0.2 (2025-12-27)

- 维护版本，未记录额外的用户可见变更。

## v3.0.1 (2025-12-27)

- 优化梦魇巢穴刷取。
- 优化梦魇聚落刷取。

## v3.0.0 (2025-12-27)

- 更新梦魇巢穴和聚落归入日常分组。
- 优化梦魇巢穴刷取。
- 优化梦魇聚落刷取。
