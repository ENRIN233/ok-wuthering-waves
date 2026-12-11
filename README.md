<div align="center">
  <h1 align="center">
    <img src="icons/icon.png" width="200" alt="ok-ww logo"/>
    <br/>
    ok-ww
  </h1>

  <p>
    一个独立维护的《鸣潮》图像识别自动化工具，支持后台运行与多模式高难自动配队打本。
    <br />
    An independently maintained image-recognition automation tool for Wuthering Waves, featuring background mode, endgame auto-clear, axis recording, and hot-swappable team code.
  </p>

  <p><i>通过 Windows 接口模拟用户进行操作，无内存读取、无文件修改</i></p>
</div>

<div align="center">

![平台](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.12-blue)

</div>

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

## ✨ 主要功能

* **高分辨率与超宽屏支持**：流畅运行于 4K 及以下所有 16:9 分辨率（最低 1280x720），部分功能兼容 21:9 等超宽屏。
* **后台与云游戏支持**：支持游戏窗口最小化或被遮挡时后台运行（WGC / Windows 子会话），并支持通过 WebRTC / CDP 驱动云游戏；支持运行时自动静音。
* **日常与养成自动化**：覆盖日常任务、特定无音区（`TacetEliminationTask`）、副本/大世界声骸刷取、培养目标以及各类限时活动（如拉海洛方块、GalGame 等）。
* **自动打本与配队（Endgame）**：内置「自动打本」页面，覆盖深境再临（深塔）、冥歌海墟（海墟）与终焉矩阵（矩阵）；支持角色库链数配置、本地自定义配队优先、工坊缓存与离线镜像接入、推荐配队与一键自动挑战。
* **内置跑轴记录（Axis Recorder）**：提供 HUD 感知的切人时机诊断、A/B 跑轴对比、影院式回放（倍速、慢放、事件跳转、每轮状态条）与可调录制画质。
* **角色代码热切换与增强托盘通知**：内置「角色代码」与「工具箱」页面，支持队伍代码不重启热切换与面积法协奏检测，并支持任务开始、完成、中断事件的系统托盘通知。

---

## 📥 获取与运行

### 方式一：便携版（推荐）

前往本仓库的 [Releases](https://github.com/ENRIN233/ok-wuthering-waves/releases/latest) 页面下载便携压缩包，解压后即可直接运行，无需单独配置 Python 环境。

### 方式二：从源码运行

仓库已内置核心运行时框架目录 `ok/`，安装 `requirements.txt` 中的依赖后即可直接启动：

```powershell
# 启动图形界面
python main.py

# 命令行自动化示例：启动后自动执行第 1 个任务并在完成后退出
python main.py -t 1 -e
```

* `-t` / `--task`：启动后自动执行任务列表中的第 N 个任务（`1` 代表第一个）。
* `-e` / `--exit`：任务执行完毕后自动退出程序。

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

## 💻 开发者与 AI 技能

在支持项目技能的编码代理中打开本仓库，即可调用以下内置技能协助开发与调轴（使用队伍评估或改进技能前，请先选好队伍并进入「深境再临」或「终焉矩阵」）：

| 技能 | 简介 |
| --- | --- |
| [evaluate-team](.agents/skills/evaluate-team/SKILL.md) | 通过多次战斗评估当前队伍的自动战斗循环并提出建议。 |
| [improve-team](.agents/skills/improve-team/SKILL.md) | 根据队伍评估结果提出并验证角色自动战斗改进。 |
| [ok-script-develop](.agents/skills/ok-script-develop/SKILL.md) | 使用 ok-script 开发和验证游戏自动化功能。 |
| [ok-script-tasks](.agents/skills/ok-script-tasks/SKILL.md) | 创建、修改或审查自动化任务。 |
| [ok-ww-characters](.agents/skills/ok-ww-characters/SKILL.md) | 开发、审查和测试角色自动战斗逻辑。 |
| [ok-script-i18n](.agents/skills/ok-script-i18n/SKILL.md) | 添加、同步和编译任务界面翻译。 |
| [pr-review](.agents/skills/pr-review/SKILL.md) | 审查或合并本项目的 GitHub PR。 |
| [deploy](.agents/skills/deploy/SKILL.md) | 提交已完成的修改，创建版本标签并发布。 |
| [use-local-venv](.agents/skills/use-local-venv/SKILL.md) | 运行 Python 命令时优先使用仓库的本地虚拟环境。 |

---

## ❤️ 致谢 (Acknowledgments)

本项目得以成形与持续演进，离不开以下开源项目与作者的卓越贡献，在此一并致以诚挚感谢：

* **特别致谢 `coco-ww` 项目**：感谢 `coco-ww`（v2.0.0）在自动配队与自动打本（深境再临 / 冥歌海墟 / 终焉矩阵）以及新一代跑轴记录器（Axis Recorder）方面的设计与实现，本项目已整合其核心能力并在此基础上持续适配演进。
* **致谢原上游项目**：感谢 [ok-oldking/ok-wuthering-waves](https://github.com/ok-oldking/ok-wuthering-waves) 与 [ok-script](https://ok-script.com) 框架提供的底层图像识别、窗口捕获、任务调度引擎与《鸣潮》基础自动化体系。
* **其他开源依赖与项目致谢**：
  * [lazydog28/mc_auto_boss](https://github.com/lazydog28/mc_auto_boss)
  * [ok-oldking/OnnxOCR](https://github.com/ok-oldking/OnnxOCR)
  * [zhiyiYo/PyQt-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)
  * [Toufool/AutoSplit](https://github.com/Toufool/AutoSplit)
