<div align="center">
  <h1 align="center">
    <img src="icons/icon.png" width="160" alt="ok-ww logo"/>
    <br/>
    ok-ww
  </h1>

  <p>
    <strong>融合双上游生态 · 浅色双配色 UI 重构 · 全站功能集成的《鸣潮》自动化工作台</strong>
    <br/>
    An independently maintained Wuthering Waves automation workbench combining dual-upstream deltas, Liquid Glass UI, endgame auto-clear, character code hot-swap, gacha analytics, floating map overlay, and toolbox backups.
  </p>

  <p><i>通过 Windows 接口模拟用户操作，无内存读取、无游戏文件修改</i></p>

  <p>
    <img src="https://img.shields.io/badge/platform-Windows-0F6CE8?style=flat-square" alt="Windows"/>
    <img src="https://img.shields.io/badge/python-3.12-0E7490?style=flat-square" alt="Python 3.12"/>
    <img src="https://img.shields.io/badge/ok--script-3.0.37-6347E8?style=flat-square" alt="ok-script 3.0.37"/>
    <a href="https://github.com/ENRIN233/ok-wuthering-waves/releases/latest"><img src="https://img.shields.io/github/v/release/ENRIN233/ok-wuthering-waves?style=flat-square&label=release&color=0F6CE8" alt="Latest Release"/></a>
  </p>
</div>

<p align="center">
  <img src="docs/images/hero_themes.png" width="96%" alt="ok-ww 三套主题实机渲染：冰瓷青灰、鸣潮岚青、深色曜石"/>
</p>

---

## 🌟 与原上游分支的核心差异

本项目（`ENRIN233/ok-wuthering-waves`）长期以 **增量 delta 人工审核移植** 同步双上游，同时独立维护一整套增强功能与重构后的界面：

| 维度 | `ok-oldking/ok-wuthering-waves`（原上游） | `wk321425/coco-ww`（生态上游） | **ok-ww（本项目）** |
| :--- | :--- | :--- | :--- |
| **同步基线** | 单线演进（`v4.0.3` / `ok-script 3.0.37`） | 聚焦打本与跑轴（`v4.0.16`） | **双上游融合**：`okww v4.0.3`（含 `#2002`/`#2006`）+ `coco-ww v4.0.16` + 自有补丁 |
| **自动打本 (`EndgameTab`)** | 无内置排班工作台 | 6 列控件表格 | **方案 A 玻璃驾驶舱 + 无框清单 + 类内懒加载**（含「算力支援」与拖拽换序） |
| **角色代码 & 工坊** | 原版角色代码入口 | 独立 `MacroKit` 路线 | **恢复完整角色代码热切换**（`TEAM_CODE_OVERRIDE_BUILTIN` + 预设/筛选/diff + 分栏工坊 + ACL 修复） |
| **抽卡分析 (`GachaPanel`)** | 无内置 | — | **内置抽卡记录与出金预期**（链接读取/导入导出/补录、大小保底与分布色标） |
| **悬浮大地图 (`MapPanel`)** | 无内置 | 基础叠加 | **全声骸套装路线规划 + 游戏内光标/路线工坊 + 快捷键总控** |
| **跑轴复盘 (`AxisRecorder`)** | 无内置 | 基础复盘面板 | **三栏工作台**（侧栏记录筛选、HUD 诊断检视器、倍速回放与反馈打包） |
| **工具箱 (`ToolboxTab`)** | 无内置 | — | **三合一运维中心**：工坊离线缓存 / 队伍整包备份一键恢复 / 目录权限修复 |
| **UI 配色与材质** | 默认 Fluent 浅/深 | 基础表单样式 | **浅色双配色预设**（`冰瓷青灰` / `鸣潮岚青`）+ `468px` 等宽灵动岛 + 真实高斯模糊与单线圆角 |
| **打包与测试通道** | 官方发布 | 单独分支 | 保留 **`plugin=True`**、**`TacetEliminationTask`**、托盘通知、测试版开关与 GitHub Actions 便携包 |

> 所有上游增量均通过 `verify_sync.py` 黑名单与边界哨兵检验后合入，不盲目整树覆盖。

---

## 🧩 核心功能与界面展示

### 1. 自动打本（EndgameTab · 方案 A 玻璃驾驶舱）

一站式覆盖 **深境再临（深塔）**、**终焉矩阵（矩阵）** 与 **冥歌海墟（海墟）**，顶部统一驾驶舱配合可折叠「用人」抽屉与零 `setCellWidget` 无框四列清单，界面紧凑且切换轻快：

* **特殊回路「算力支援」**（同步 `coco-ww v4.0.16`）：自动识别最终增伤 `45%` 支援，全自动开打前弹出推荐确认窗（`MatrixAidDialog`），按配队表模式支持独立选择（`AidPickDialog`）与 `增幅` 列 3 头像缩略条。
* **智能估分与稳健重试**：剔除打崩局估分、6 链角色保底校准、优先保住现成队、进阶/轮椅轴分开计数、照表打奇点扩张、重打每步 `3×` 重试并写卡点日志、结算页防误触左下「重新挑战」。
* **实拍认人与拖拽换序**：内置 **46 张角色实拍卡面**与 `CARD_BACK` 合成、`1080p → 2K` 疲劳数字放大识别；矩阵配队行支持六点把手整行拖拽换序（全自动分析下自动禁用），并保留本地自定义配队优先加权。

<p align="center">
  <img src="docs/images/endgame_plan_a.png" width="94%" alt="自动打本 EndgameTab 方案 A 玻璃驾驶舱实机截图"/>
  <br/>
  <sub><em>实机截图：「自动打本」方案 A 驾驶舱（深塔 / 矩阵 / 海墟一体切换、可折叠「用人」抽屉、两级精简设置）</em></sub>
</p>

### 2. 角色代码热切换与工坊

完整保留并恢复了用户高频使用的 **角色代码热切换** 工作流，不重启游戏即可切换、编辑、导入和回滚队伍代码：

* **队伍分类与检索**：支持按「全部 / 导入 / 漂移」快速筛选，按队伍或角色名搜索，支持一键将全部队伍切换为导入代码或重置为内置代码。
* **编辑器增强与工坊联动**：提供预设菜单、队伍信息、`Ask AI` 提示入口、代码查找（`Ctrl+F`）、一键复制与视口级差异高亮（diff）；内置 **工坊（Workshop）** 宽屏右侧分栏预览，支持仅看当前队伍、排序与「已存在」徽章。
* **Windows 目录兼容修复**：保留 `make_work_folder` 与 `_remove_work_folder`（修复只读存档目录换代码报 `WinError 5`）及 `TEAM_CODE_OVERRIDE_BUILTIN`。

<p align="center">
  <img src="docs/images/feature_character_code.png" width="94%" alt="角色代码热切换页面实机截图"/>
  <br/>
  <sub><em>实机截图：「角色代码」工作区（支持筛选、预设、热切换、工坊直达、代码编辑与内置对比恢复）</em></sub>
</p>

### 3. 抽卡记录与出金分析（GachaPanel）

位于「其他 → 抽卡记录」，完整保留经典清晰的统计排版与数据工具链：

* **多来源读取与备份**：支持一键「读取」、粘贴抽卡链接、本地 JSON/CSV 导入导出及手动「补录」。
* **清晰的概率与保底统计**：左侧累计抽数圆环总览，右侧分列展示小保底状态、限定角色/武器/全部平均出金抽数。
* **五星记录与抽卡预期**：内置「五星记录 / 抽卡预期」双视图切换，按 **`1–40`（欧）/ `41–65`（常）/ `66+`（非）** 三色标示每金位置，方便一眼复盘运势与规划抽数。

<p align="center">
  <img src="docs/images/feature_gacha.png" width="94%" alt="抽卡记录与出金分析页面实机截图"/>
  <br/>
  <sub><em>实机截图：「抽卡记录」面板（累计抽数圆环、保底与平均抽数卡片、五星记录 / 抽卡预期视图）</em></sub>
</p>

### 4. 悬浮大地图与全套装路线工坊（MapPanel）

位于「其他 → 悬浮大地图」，为大世界锄地与声骸刷取提供游戏内叠加导航：

* **实时路由与叠加控制**：自动串联编号点位并计算最近重排路径，支持切换游戏内光标（测试中）、保留标记（突破 100 点上限）、自由调节地图缩放倍率与透明度。
* **30+ 声骸套装一键切线**：涵盖全套声骸属性图标，支持单选/多选套装路线、导入/导出路线包及打开 **路线工坊**。
* **纯快捷键无打扰操作**：内建 `Ctrl+Alt+H`（显隐）、`Ctrl+Alt+E`（标点）、`Ctrl+Alt+G`（路线）、`Alt+J`（就地记录）、`Ctrl+Alt+↑↓`（缩放）、`Ctrl+Alt+←→`（透明度）等完整热键一览。

<p align="center">
  <img src="docs/images/feature_map.png" width="94%" alt="悬浮大地图与声骸套装路线工坊实机截图"/>
  <br/>
  <sub><em>实机截图：「悬浮大地图」（实时路线图、全套声骸路线切换、路线工坊与快捷键一览）</em></sub>
</p>

### 5. 工具箱：工坊离线缓存 · 队伍备份 · 目录权限

把高频维护动作集中在「工具箱」三合一页签内，搭配右上角状态指示灯，一眼掌握环境健康度：

* **工坊离线缓存**：优先读取本地索引与已缓存压缩包（直链优先、GitHub API 兜底），弱网/离线环境也能流畅导入配队。
* **队伍整包备份**：异步刷新存档快照、查看历史备份，并支持恢复前自动生成 `pre-restore-` 安全备份，避免误覆盖。
* **目录权限检查与修复**：自动检测 Windows ACL 拒绝访问的自定义队伍目录（`WinError 5`）并提供排查引导。

<p align="center">
  <img src="docs/images/feature_toolbox.png" width="94%" alt="工具箱页面实机截图"/>
  <br/>
  <sub><em>实机截图：「工具箱」（工坊离线缓存 / 队伍备份 / 目录权限三合一运维面板）</em></sub>
</p>

### 6. 更多实用能力

* **内置跑轴记录与复盘（Axis Recorder）**：HUD 感知的切人时机诊断、A/B 对比、倍速/慢放回放、`LapStrip` 状态条与反馈包一键导出，方便调轴排错。
* **2K 原生适配与多分辨率**：流畅运行于 `4K` / **`2560×1440`（2K）** / `1080p` / `1280×720` 等 16:9 分辨率及部分 21:9 超宽屏，支持自动调整分辨率菜单一键切至 2K。
* **后台运行与云游戏**：支持 **WGC / WGC_HDR / BitBlt_RenderFull / Windows 子会话（`ChildSession`）** 后台运行不占键鼠，支持通过 WebRTC / CDP 驱动云游戏与自动静音。
* **日常、声骸与通知**：覆盖日常任务、特定无音区（`TacetEliminationTask`）、副本/大世界声骸刷取、培养目标（区分窗口标题语言与未加载提示）、限时活动、多账号配置与系统托盘通知。
* **测试版更新通道**：支持在启动器或软件内开启「检查测试版本」及时体验新功能预览构建。

---

## 🎨 UI 配色重构与轻盈交互

* **告别“大片平白”**：重写 `LIGHT_TOKENS`，拉开「框架 `sidebar` → 画布 `window` → 凹槽 `inset` → 浮卡 `surface`」四级明度阶梯（从 `~3–4%` 提至 `12–16%`），提供 **冰瓷青灰（默认）** 与 **鸣潮岚青** 两套浅色配色即时切换（深色曜石模式保持独立）。
* **清晰克制的玻璃质感**：顶部 **`468px` 等宽一体 `RunBar` + `ConnectionPopover`**，采用真实 `0.5× + 4×` 降采样高斯模糊与单线物理像素圆角，彻底修复点击选项收缩、右侧裁切与全站下拉框仅显示 1 项的问题。
* **轻快不抢资源的过渡体验**：支持 `60↔165 Hz` 自适应平滑弹性展开/回缩与页面渐入渐出；可在设置中切至「简约轻量」无动画模式，且后台运行自动战斗宏时自动跳过动效零竞争。

<p align="center">
  <img src="docs/images/light_palettes.png" width="94%" alt="浅色主体 UI 配色设计方案对比图"/>
  <br/>
  <sub><em>配色设计对比图（现已内置「冰瓷青灰」与「鸣潮岚青」双预设；「晨雾暖砂」与「霁紫星云」为参考方案）</em></sub>
</p>

<p align="center">
  <img src="docs/images/settings_light_palette.png" width="88%" alt="设置页浅色配色即时切换与材质选项截图"/>
  <br/>
  <sub><em>实机截图：设置页提供应用主题、浅色配色双预设、窗口材质（云母/亚克力/无）、界面动效与语言即时切换</em></sub>
</p>

---

## 📥 获取与运行

### 方式一：便携版（推荐）

前往本仓库的 [Releases](https://github.com/ENRIN233/ok-wuthering-waves/releases/latest) 页面下载便携压缩包，解压后即可直接运行，无需单独配置 Python 环境。

### 方式二：从源码运行

仓库已内置核心运行时框架目录 `ok/`，安装 `requirements.txt` 中的依赖后即可启动：

```powershell
# 启动图形界面
python main.py

# 命令行自动化示例：启动后自动执行第 1 个任务并在完成后退出
python main.py -t 1 -e
```

* `-t` / `--task`：启动后自动执行任务列表中的第 N 个任务（`1` 代表第一个）。
* `-e` / `--exit`：任务执行完毕后自动退出程序。

---

## 📌 项目定位与免责声明

本项目是一个独立维护与演进的开源自动化项目，在原上游项目与 `coco-ww` 生态能力的基础上持续整合与独立迭代，提供开箱即用的便携打包发布与源码运行能力。

本软件开源、免费，仅供个人学习 Python 编程、计算机视觉与 UI 自动化技术交流使用，**请勿用于任何商业或营利性目的**。因使用本软件而产生的任何问题，均由使用者自行承担。

请注意，根据库洛官方的《鸣潮》公平运营声明：
> 严禁利用任何第三方工具破坏游戏体验。
> 我们将严厉打击使用外挂、加速器、作弊软件、宏脚本等违规工具的行为，这些行为包括但不限于自动挂机、技能加速、无敌模式、瞬移、修改游戏数据等操作。
> 一经查证，我们将视违规情况和次数，采取包括但不限于扣除违规收益、冻结或永久封禁游戏账号等措施。

**使用本软件即表示您已阅读、理解并同意以上声明，并自愿承担一切潜在风险。**

---

## 🔧 疑难解答 (Troubleshooting)

1. **杀毒软件**：请将软件所在目录添加到杀毒软件（包括 Windows Defender）的**信任区或白名单**中，避免组件被误删或拦截。
2. **显示设置**：
   * 一般可开启游戏内滤镜，支持开启 Windows HDR，但**必须关闭 Auto HDR（自动 HDR）**。
   * 建议关闭显卡滤镜（如 RTX HDR、RTX 动态亮丽、AMD 锐化等），使用游戏默认亮度，并关闭帧率等屏幕叠加层（MSI Afterburner、Fraps 等）。
3. **自定义按键**：若修改了游戏内默认按键，请务必在软件设置中同步配置。
4. **游戏性能**：请确保游戏尽量稳定在 **60 FPS** 运行；帧率不稳定时建议适当降低画质或分辨率。
5. **游戏断线**：在设置中开启“启动后关闭启动器”，确保官方启动器未同时在后台运行。
6. **OpenVINO 报错**：若使用带 NPU 的 Intel CPU 并遇到 `0x000005` 等异常，请更新至最新 Intel NPU 驱动。
7. **关闭自动奔跑**：请在游戏设置中关闭自动奔跑。
8. **为所有角色装备主声骸**：队伍中的每个角色都必须装备主声骸（画面右下角显示声骸技能图标），否则自动战斗可能无法正常识别并卡在锁定循环。

---

## ❤️ 致谢 (Acknowledgments)

本项目得以成形与持续演进，离不开以下开源项目与作者的卓越贡献，在此一并致以诚挚感谢：

* **特别致谢 [`coco-ww`](https://github.com/wk321425/coco-ww) 项目**：感谢 `coco-ww`（现已同步至 `v4.0.16`）在自动配队与自动打本（深境再临 / 冥歌海墟 / 终焉矩阵「算力支援」与实拍卡面识别）以及新一代跑轴记录器（Axis Recorder）方面的设计与实现，本项目已整合其核心能力并在此基础上持续适配演进。
* **致谢原上游项目**：感谢 [ok-oldking/ok-wuthering-waves](https://github.com/ok-oldking/ok-wuthering-waves) 与 [ok-script](https://ok-script.com) 框架提供的底层图像识别、窗口捕获、任务调度引擎与《鸣潮》基础自动化体系。
* **其他开源依赖与项目致谢**：
  * [lazydog28/mc_auto_boss](https://github.com/lazydog28/mc_auto_boss)
  * [ok-oldking/OnnxOCR](https://github.com/ok-oldking/OnnxOCR)
  * [zhiyiYo/PyQt-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)
  * [Toufool/AutoSplit](https://github.com/Toufool/AutoSplit)
