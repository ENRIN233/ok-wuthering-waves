# Changelog

版本歷史從v3.0.0開始。

> v3.9.x 為本專案的獨立版本線，接在上游 v3.8.21 之後。

## 4.0.7-beta.2 (2027-01-02)
- 全倉 `2K`（`2560x1440`）縮放辨識深度排查修復與近期實機日誌缺陷修復（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：修復 `GardenTask` 每週樂園 OCR 框 `to_y`（`0.956→0.925`）避開裝飾亂碼（`2K`/`1080p` 3 張實機圖全過）；修復 `BaseWWTask.py:1132` 誤傳 `returning_to_main=True` 的 `TypeError`，並將 `guide_targets`/`NightmareNestTask`/`DailyTask`/`MergeEchoTask` 改用 `_find_best_feature` 消除 `too many 2` 刷屏；依解析度縮放 `Changli`/`Lupa`/`Carlotta`/`Zhezhi`/`Phoebe`/`Ciaccona` FFT `min_amp` 與 `min_width`（`48/48` 通過）、修正 `Phoebe.confession_ready` `hcenter=True` 與 `Zani` `257→255`；補齊 `CombatCheck.check_f_break` 全解析度後備、`FeatureSet` 縮放後尺寸邊界保護，縮放 `boss_health_box`/傳送點去重/`isolate_gua_strokes`/`click_boss_octagon`/F2 容差，`wastes_run._region` 改用 `round()`、`MatrixTask.read_level` 複用 `fatigue_readers(k)[0]`；新增 `get_monitor_rect_for_hwnd()` 支援多螢幕與 `Auto` 無邊框 `2K` 視窗調整並校驗客戶區尺寸。

## 4.0.7-beta.1 (2026-12-31)
- 修復雲遊戲視窗內「隱藏系統游標」被官方 `.custom-cursor * !important` 樣式覆蓋失效的問題（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/cloud_input.py` 將 `HIDE_CURSOR_JS`（`version: 2`）升級為 `:root:not(#__okww_no_cursor)` 並覆蓋 `::before`/`::after`（權重 `(1,1,0)` 壓過 `.custom-cursor *` `(0,1,0)`），支援舊版無縫升級與即時恢復；`_evaluate()` 改為遍歷 `page.frames` 並跳過尚無 `execution context` 的子框架以避免 `30s` 等待。

## v4.0.6 (2026-12-31)
- 正式版熱修：修復雲遊戲視窗拉起後立即自動關閉的問題（觸發 GitHub Actions CI 建置可攜包）：於純 CDP `ok/device/browser_cdp.py` 的 `Page` 類補齊 `on(event, handler)`（含去重保護），並在 `Page._on_lifecycle()` 主框架 `'load'` 事件中安全派發回呼（單回呼異常隔離），根治 `browser.py:354` 呼叫 `self.page.on('load', self._on_page_load)` 拋出 `'Page' object has no attribute 'on'` 引發的拉起即關、重試迴圈與關閉觸發 `ExitWatchdog` 問題，完整恢復 `pointer_lock_epoch` 重載復位；同時將 `docs/images/`（`8` 張中文實機圖，`481fd24`）一併納入 `v4.0.6` 發布標籤。

## v4.0.5 (2026-12-31)
- 正式版發布：彙總 `4.0.4-beta.1`–`4.0.4-beta.2`、`4.0.5-beta.1`–`4.0.5-beta.7` 及新版圖文 `README.md`（觸發 GitHub Actions CI 建置可攜包）：整合雙上游增量（`coco-ww v4.0.15 → v4.0.16` 算力支援/46 張實拍卡面/1080p 疲勞放大/拖曳換序/`WinError 5` 修復與 `okww #2002/#2006`）；重構 Liquid Glass 質感、`0.5× + 4×` 高斯模糊（復開 `2.50ms`）、單線圓角、淺色雙配色預設（`冰瓷青灰` / `鳴潮嵐青`，深色不變）、`468px` 等寬 `RunBar`＋零收縮/零裁切 `ConnectionPopover` 及全站 `ComboBox` 高度修復；上線 `165 Hz` 抽紙式彈性縮放與無停頓 `C¹` 連續回縮（`ENTER 314.2ms / 160.9 FPS`、`EXIT 148.2ms / 159.6 FPS`、`delta=0.0000`）；收斂四批次 Apple Design 審查、`EndgameTab` 方案 A 玻璃駕駛艙懶殼（冷啟動快 **`68×`**）、`AxisRecorderTab` 窄寬最佳化三欄工作台、工坊分欄預覽、工具箱目錄權限/安全還原與「抽卡紀錄」原樣式回退；同步重寫 `README.md` 並新增 `8` 張中文實機截圖至 `docs/images/`。

## 4.0.5-beta.7 (2026-12-31)
- 全鏈路連貫銜接的 `Popover` / `ConnectionPopover` 喚出與回縮動畫曲線最佳化，消除末尾停頓與硬切消失（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`popover.py` 退出改用過目標點彈簧（`damping=1.0, response=0.30s → target=-0.22`、`p<=0.015` 收口、`dy=-32px`）與 `C¹` `smoothstep` 淡出至 `0.000`（`220→148.2ms`、`25` 幀、**`159.6 FPS`**）；進入調優為 `damping=0.74, response=0.24s, epsilon=0.004, velocity_epsilon=0.08`（**`419.1→314.2ms`**、`45` 幀、**`160.9 FPS`**、峰值 `1.031`）並以 `0.52→1.00` `smoothstep` 防重影顯影；補齊中途反轉零跳變（`delta=0.0000`），`run_bar.py` 綁定 `Popover.closing` 使箭頭於回縮首幀同步旋轉。

## 4.0.5-beta.6 (2026-12-31)
- 修復浮層高斯模糊發實與圓角雙線描邊，並上線滿血 `165 Hz` 抽紙式彈性縮放彈出動畫（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`glass.py`/`connection.py`/`inputs.py` 將過白參數調回 `blur_sigma=8.0, wash_alpha=0.60/0.58, sat_boost=1.24`（`ComboBox` 同步）並排除陰影/動畫層，升級 `0.5×` 半解析度抓圖＋`4×` 降採樣模糊（冷開 `35.91→11.48ms`、復開 **`30.41→2.50ms`**）；移除 `paint_glass_rim()` 閉合內環改為單線 `snap_hairline` 描邊（`4×` 放大確認零雙線）；`popover.py` 新增 `_PopoverRevealOverlay` 抽紙彈性縮放（`damping=0.76, response=0.28s`，約 `2.5%` 回落、可無縫反向中斷、第 `0` 幀含磨砂底圖），並緊縮重繪包圍盒（面積 `-79.5%`），本機實測 **`168.6 FPS`（中位 `5.93ms`、總起跳 `10.39ms`）**。

## 4.0.5-beta.5 (2026-12-31)
- 方案 1 等寬 `468px` Liquid Glass 靈動島與連線面板、徹底修復點擊收縮 `-200px` 與右側裁切、潔淨乳白瓷霧，以及淺色雙配色預設可選（`冰瓷青灰` / `鳴潮嵐青`）（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`theme.py`/`config.py`/`MainWindow.py`/`settings_page.py` 新增 `LIGHT_PALETTES` 拉開四級明度階梯（`porcelain` 預設 `#DFE5EF/#EDF1F7/#E4E9F2/#FFFFFF` + `#0F6CE8`；`wuthering` `#D9E2E6/#E9EFF2/#DFE7EC/#FFFFFF` + `#0E7490`，深色不變），設定頁新增即時切換並持久化 `light_palette`；`glass.py` 調整磨砂為 `blur_sigma=14.0, sat_boost=1.06, wash_alpha=0.89` 消除背後色斑，強化淺色珠光內唇邊、外緣對比與三層柔影；`run_bar.py` 升為 `HEIGHT=42` 常駐待機艙等寬 `468px` 膠囊（`edge_dx=(0,0)`）；`connection.py` 以 `_option_sig` 原地更新與 `viewport` 寬度鎖根治點擊收縮與捲軸裁切，升級為微沉凹槽＋浮起白卡＋`3px` 主題色豎條與 `18px` 圓角。

## 4.0.5-beta.4 (2026-12-31)
- 靜態 Liquid Glass 靈動島、緊湊磨砂 `ConnectionPopover`（修復右側裁切）與高斯模糊 `ComboBox`（修復僅顯示 1 項 + 動效升級）（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：新增 `ok/ui/qt/kit/glass.py` 共用零 `QGraphics*Effect`、零桌面截圖的 `2×` 降採樣高斯模糊與靜態雙高光唇邊工具；`RunBar` 升級為方案 A 靜態液態玻璃並去除 `WGC`/`PostMessage` 灰框（未連線精簡為 `● 鳴潮 · 未連線 ⌄`）；`ConnectionPopover` 鎖定 `scroll_content.setFixedWidth(inner_w)` 徹底解決右側裁切，改為單一分組內嵌清單與雙欄互動卡片、去除重複 `.exe` 副行與 4 格等寬工具列；`ComboBox` 重算彈出高度（`2/3/5` 項皆無捲軸）並加入背景高斯模糊、錨定展開凝結顯影與液態滑移懸停膠囊。

## 4.0.5-beta.3 (2026-12-31)
- 同步雙上游增量（`coco-ww v4.0.15 → v4.0.16` 及 `okww` `v4.0.3` 後 2 個修復提交 `#2002` / `#2006`）並適配方案 A「自動打本」架構（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：新增自動矩陣特殊迴路「算力支援」（開打前 `MatrixAidDialog` 與配隊表 `AidPickDialog` + 3 頭像縮略條）、估分剔除打崩局與 6 鏈緋洛穗下限 `25,000`、先保住現成隊、椰果/輪椅軸分開計數、照表打奇點擴張、重打每步 3 次重試與結算頁左下「重新挑戰」防誤觸、深塔/矩陣/海墟開跑切前台（保留 `build_overrides_with_fallback`、`read_boosts_once` 與本地加權）；新增 46 張實拍卡面、`CARD_BACK` 合成、1080p 疲勞放大與早停提速；`TableRowDrag` 適配無框清單六點把手拖曳換序；`TeamVariants._remove_work_folder` 修復唯讀存檔目錄 `WinError 5`；`BaseWWTask.walk_to_treasure` 改拋 `WaitFailedException`、`DailyTask` 區分培養目標提示並增量合併 5 語系 i18n；跳過黑名單 `CustomCharLoader.py`、`config.py`、`HomeTab.py` 與 `tests/*`。

## 4.0.5-beta.2 (2026-12-31)
- 最佳化小比例下「跑軸復盤」可讀性，並將「抽卡紀錄」UI 樣式回退至重構前（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/plugins/axis_recorder/RecorderTab.py` 將 `SIDEBAR_AUTO_COLLAPSE_W` 調高至 `1280` 並於展開態鎖定最小寬 `220px`（收起歸 `0`）防止壓成碎條；將 `0.00s` 移至「讀屏」標題列右側使 `此刻 | 診斷 18 | 原圖` 零截斷（`NowPanel` 最小寬 `260px`）；`FramePanel` `<820px` 精簡按鈕、`<720px` 幀號換行；`LapStrip` 高度增至 `28px` 避讓橙條並加寬播放頭左側留白；`src/gui/GachaPanel.py`、`GachaForecast.py`、`GachaManual.py` 樣式回退至 `4.0.4-beta.2`（`4df621d`），僅保留無視覺差異的 `theme.changed` 防洩漏、武器圖示快取與 `250ms` 防抖。

## 4.0.5-beta.1 (2026-12-31)
- 四批次 Apple Design 全站 UI 審查與重構測試版，涵蓋 `79` 個檔案（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：完成第 1 批 P0 修復與洩漏/熱路徑清零（`OtherTab` 參數、全站 `theme.changed` 閉包洩漏、武器圖示快取、抽卡預期 `250ms` 防抖、`Base.small()` LRU 快取、路線圖層快取、`EndgameTab` `int` 增幅/AA 對比/異常膠囊/死碼清理、`character_code` 預設選單解阻與工坊防抖自繪、`BackupTab` `#deniedWarnCard` 與 Delegate 膠囊、`RecorderTab` `←/→`/對比/主題同步/動態播放頭/快照抽屜/摘要膠囊、以及 `MirrorChyan`/`PluginTab`/`TemplateTab`/`ModifyListDialog`/`StartLoadingDialog`/`LogPage`/`ScheduleTaskTab`/`MarkUpWindow`/`ConnectionPopover` 修復）；第 2 批升級 `ok/ui/qt/kit/` 設計底座（雙端 AA `accent_text`/`primary_bg`、Windows 無障礙訊號、`theme.install()` 延遲與去重、6 檔同心圓角與移除 `500` 字重、`more`/`save`/`archive` 圖示、`snap_hairline` 與四角補丁、`60↔165Hz` 熱更新與裝飾降頻、`Toast` 隊列淡隱、`ComboBox` 陰影短距滑入、統一 `info` 語意與 4 個新共用元件）；第 3 批重塑主框架單標題/`RunBar`/`TasksPage`/`SettingsPage`/`AboutTab`/`PluginTab`/`DiagnosisPage`/`MultiAccount`/`GuideTargetPicker`/抽卡/大地圖/`KeyBar`/`MapOverlay`/`win32_gdi.py`/角色程式碼頁；第 4 批落地 `EndgameTab` 類內懶殼（冷啟動 `__init__` **`593.30ms → 8.69ms`**，快 `68×`）＋鍵盤/右鍵/執行中高亮、`AxisRecorderTab` 三欄 Pro 工作台、工坊 `>=880px` 右側預覽分欄、工具箱獨立「目錄權限」頁與帶自動安全備份的一鍵還原。

## 4.0.4-beta.2 (2026-12-30)
- 「自動打本」方案 A 版面重構 + 工具列選項垂直置中測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/gui/EndgameTab.py` 將 `TabStrip('pill')` 內嵌至頂部玻璃駕駛艙，收斂唯一「開始/停止」與按需下載按鈕，新增「用人」摺疊抽屜（收起 `gap=0`，首展 `pane_w=1254 / pane_h=715`）；以 `PlanRowDelegate` 與 `OptionPopover` 取代 6 欄 `setCellWidget()` 表格為無框 4 欄兩行清單（`cellWidget=0`、`FLASHES=0`、`860px` 零橫向捲軸）；新增 `_CenteredFlowLayout` 讓 `進階/椰果軸`、`按定位湊`、`穩態協議` 與 `重新整理索引` 與 `按配隊表` 垂直置中（偏差 `≤ 1px`）；移除底部重複開始按鈕並將低頻/除錯項收進 `高級與調試選項`（矩陣總高 `-564px`、海墟 `-306px`）；保留 `260ms smoothstep` SIMD 交叉漸變（`mean=0.0000`、`24/24` 切換零漂移），`_settle_scroll_layout()` 中位降至 **`2.98ms`**。

## 4.0.4-beta.1 (2026-12-30)
- `v4.0.3` 交叉稽核修復測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/gui/EndgameTab.py` 將 `CopiedRow` 與 `plain` `BUFF_COLUMN` 改回 `table.removeCellWidget()` 解決 Qt `updateEditorGeometries()` 復活隱藏控制項（`flashes=0`）；綁定 `horizontalScrollBar().rangeChanged` 自動重算表高、`header_h` 取 `max(height, sizeHint.height())`，並於 `_settle_scroll_layout()` 先執行 `updateGeometries()` 再自底向上 flush 子佈局 `LayoutRequest`，消除窄視窗裁切與 `row_host`/`wastes_box` 膨脹及 `matrix` `dy=56/66px` 跳變（`1200`/`1000`/`860` 共 `18` 次切換皆 `Δy=0, Δh=0, Δview_h=0, CLIPPED=False`），並補齊 `_set_status()`/`_set_busy()` 快照髒標；`src/plugins/axis_recorder/RecorderTab.py` 新增 `_cold_gen` 代次 token 修正 `340ms` 內快切離合競態（`forced=1`）並略過同局重複載入/漸變；`src/mapoverlay/look.py` 在 `HAS_OPTFLOW=False` 時略過 `picture()` 與角點計算；`src/plugins/character_code/tab.py` 監聽 `editor.viewport()` `Resize` 與 `theme.changed` 補刷差異高亮（`34 → 45`）。

## v4.0.3 (2026-12-30)
- 正式版發布：彙總 `4.0.3-beta.1`–`4.0.3-beta.9` 並合入「自動打本」配隊表格漸變零跳變修復（觸發 GitHub Actions CI 建置可攜包）：整合雙上游增量同步（`okww v4.0.3`、`ok-script 3.0.37`、`coco-ww v4.0.15`：自動主線、頭像/目標選擇、標準融合、雲端重啟、S3 矩陣與防誤點「重新挑戰」、懸浮大地圖與路線工坊）及本地秘境離境/`is_con_full` 節流修復；修復 `ok-opencv-minimal` 光流閃退與預發布版本比較（含切換「檢查測試版本」自動重整）；全面升級陰影快取、不透明 SIMD `Dialog`/工坊漸變（快 `4.7×`+）、全域 `260ms`/`320ms` 自適應交叉漸變（修復 Windows `1.5×` DPR 放大錯位）、`165 Hz` `FrameClock`；角色程式碼頁恢復左欄 `150ms` 平移膠囊、右欄 `220ms` 漸變與視口級 diff（`3,000` 行僅 `4.64ms`）；自動打本加入快照快取/閒置預熱、`setRowHidden()` 復用、消除閃窗、`hero_summary` 留白修正、三頁漸變與 `_fit_plan_table_height()`/`_settle_scroll_layout()` 消除 `458px → 300px` 跳變（`Δy=0, Δh=0`）；跑軸復盤補齊冷啟動與切局漸變。

## 4.0.3-beta.9 (2026-12-30)
- 修復「自動打本」頂部摘要行裁切，並為三頁切換與「跑軸復盤」冷啟動/切局加入漸入漸出測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/gui/EndgameTab.py` 增加 `hero_summary` 垂直留白與最小高度（`1.5×` DPR 底部留白 `2px → 7px`）；`ok/ui/qt/kit/motion.py` 新增共用 `_RegionCrossfadeOverlay`（防自遮擋、半入取整對齊）；`EndgameTab` 深塔↔矩陣↔海墟 加入 `260ms` 區域漸變（偶數 `top_y` 對齊物理像素，`mean=0.1244`、`flashes=0`）；`src/plugins/axis_recorder/RecorderTab.py` 首次 `refresh(force=True)` 延後至 `340ms` 並以 `260ms` 淡入，切局接入 `220ms` 漸變。

## 4.0.3-beta.8 (2026-12-30)
- 修復「自動打本」切換閃現大量小視窗，新增重頁面 `320ms` 自適應漸變與 `165 Hz` 幀率上限測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/gui/EndgameTab.py` 改為先 `table.setCellWidget()` 再對既有隱藏子控制項呼叫 `.show()`（消除無父控制項頂層閃窗，`TOP_LEVEL_FLASH_COUNT=0`）；`ok/ui/qt/kit/motion.py` 新增 `PAGE_HEAVY_FADE_DURATION = 320` ms（重頁面 `320ms`、輕量頁 `260ms`）；`ok/ui/qt/kit/spring.py` 將 `_FrameClock` 上限從 `120 Hz`（`8ms`）提至 `165 Hz`（`6ms`）。

## 4.0.3-beta.7 (2026-12-30)
- 角色程式碼左平移/右漸變與視口 diff、自動打本快照快取/閒置預熱/行隱藏最佳化測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/plugins/character_code/tab.py` 恢復 `team_list` 底層 `150ms RectSpring` 平移膠囊、右欄 `editor_frame` 掛載 `220ms smoothstep` SIMD 交叉漸變、新增 diff 快取與延後（`280ms`）並改為**僅視口可見行**高亮（`3,000` 行僅 `4.64ms`）；`motion.py`/`MainWindow.py`/`EndgameTab.py` 新增 opt-in 快照 LRU 快取與閒置預熱（首切 `154.0ms → 45.1ms`、復切 `14.9ms`），`plan_table` 改用 `setRowHidden()` 保留控制項（`matrix → tower` `162.94ms → 28.18ms`、`wastes` 復切 `23.18ms`），摺疊態略過 `41` 行 `excluded_table` 建置並將 `_deferred_replan` 延至 `320ms`。

## 4.0.3-beta.6 (2026-12-30)
- 修復 Windows 高分屏（`1.5×` DPR）切換頁面/彈窗漸變「先變大再縮回」問題測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`ok/ui/qt/kit/motion.py` 的 `_CrossfadeBlender.prepare()` 改為在 `_src_img`/`_dst_img`/`_out_img` 保留實際控制項 `eff_dpr`，並移除 `motion.py` 與 `ok/ui/qt/kit/dialogs.py` 的 `painter.resetTransform()`，避免 Windows HiDPI `QBackingStore` 重複套用 DPR 造成漸變幀放大 `1.5×`；已於真實 `windows` QPA（`DPR=1.5`）驗證嚴格 1:1 對齊（`max=0`，約 `4.44ms/幀`）。

## 4.0.3-beta.5 (2026-12-30)
- 全域漸入漸出換頁動效與 SIMD 加速不透明 `Dialog` 工坊/彈窗交叉漸變測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`ok/ui/qt/kit/motion.py` 將 `AnimatedStackedWidget` 全部可過渡頁面（主側欄及 `TasksPage`/`OtherTab`/`RecorderTab`/`ToolboxTab`）統一改為對稱零彈性 `260ms smoothstep` 交叉漸變，並新增 `_CrossfadeBlender`（`cv2.addWeighted` 繞開 Qt 6 在 `1.5×` DPR 下的 `setOpacity()` 斷崖，`1200×800@1.5×` `13.67ms → 3.52ms/幀`、`1920×1080@1.5×` `30.60ms → 7.63ms/幀`，支援 `start_from()` 反向續接與無 `cv2` 回退，保留 `12px` 圓角裁切與頁內微互動）；`ok/ui/qt/kit/dialogs.py` 將所有 `Dialog`（含角色程式碼/路線工坊）改為不透明雙幀預合成交叉漸變（`220ms`/`170ms`，消除底層重繪與 1px 步進，`1200×800@1.0×` `5.60ms → 0.43ms/幀`、`1.5×` `15.80ms → 3.52ms/幀`）；`ok/ui/qt/kit/surface.py` 的 `paint_ambient_shadow()` 預設 `smooth=False`（高 DPI 陰影快 `4.3×`）。

## 4.0.3-beta.4 (2026-12-30)
- 工坊/彈窗/氣泡動效提速 `4.7×` 與角色程式碼頁漸入漸出精細調整測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`surface.py` 與 `popover.py` 為 `paint_ambient_shadow()` 新增 `opacity` 參數並固定快取鍵為滿值 `alpha`（陰影快取從 `0/16` 提升至 `15/1` 命中）；`dialogs.py` 與 `tab.py` 改用單次 `QPixmap` 快照與 `setMask` 繪製彈窗開合動畫並對工坊表格包裹 `setUpdatesEnabled(False)`（50 行工坊 16 幀由 `307.85ms` 降至 `65.23ms`）；`motion.py` 將漸變收斂為僅**進入**角色程式碼頁時使用對稱 `260ms smoothstep` 曲線，離開切回其他頁面保留原滑動動效。

## 4.0.3-beta.3 (2026-12-30)
- 測試版更新偵測邏輯修復測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`pyappify/versions.py` 的 `is_greater_version()` 改為優先使用 `version_tag_key()`（支援 `alpha < beta < rc < release` 與序號），修復 `4.0.3-beta.2` 與 `4.0.3-beta.1` 比較失敗誤報「已是最新」問題；`ok/ui/qt/about/UpdateCard.py` 與 `ok/ui/qt/util/pyappify_startup.py` 優先使用 `ok.util.version.compare_versions()`，並於切換「檢查測試版本」開關時自動重新整理清單。

## 4.0.3-beta.2 (2026-12-30)
- 懸浮大地圖精簡版 OpenCV 閃退修復與角色程式碼頁無彈性交叉漸變測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`src/mapoverlay/look.py` 新增 `HAS_OPTFLOW` 偵測，避免 `ok-opencv-minimal 5.1.0` 缺少 `OPTFLOW_USE_INITIAL_FLOW`/`calcOpticalFlowPyrLK` 造成啟動即崩（懸浮地圖本體、8 條預裝路線與工坊恢復正常，預設關閉的畫面游標降級為僅指左右）；`ok/ui/qt/kit/motion.py` 與 `src/plugins/character_code/tab.py` 將角色程式碼頁切換改為 `200ms` `ease-out cubic` 不透明雙層 `QPixmap` 交叉漸變（無彈性、零閃黑、無 `QGraphicsOpacityEffect`、可中斷），其餘頁面保留原滑入動效。

## 4.0.3-beta.1 (2026-12-30)
- 雙上游全量增量同步（`okww v4.0.2 → v4.0.3`、`ok-script 3.0.35 → 3.0.37`、`coco-ww v4.0.11 → v4.0.15`）+ 本地 P1/P2/P3 日誌修復測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：整合 `ok-script 3.0.37`（WGC 重開與 SDR 跳過 HDR、ADB 解耦、顯式結束碼、子會話已連線重試、`pointer_lock_mode` 與 `editor_factory`/`on_form_ready()`，保留 `ESC 80ms` 與 Apple-design UI）；整合 `okww v4.0.3`（`GardenTask`/`CultivationTask`/`DailyTask`/`BaseWWTask`/`TacetTask` `[1,4,5,5,7]`/`ChangeEchoTask`/`EnhanceEchoTask` 修復，新增 `MainQuestTask`、`boss_picker`/`TargetEditor`、`guide_targets`/`GuideTargetPicker`、`standard_fusion`、`cloud_restart`、`Mouse Lock Mode` 及 5 語系 `i18n` 增量）；整合 `coco-ww v4.0.15`（自動矩陣 S3 圓頭像與金箭頭強化、`TowerTask`/`WastesTask` 場地防誤點「重新挑戰」、4C 副本重開、懸浮大地圖與路線工坊/測試中游標、`_drop_wheel_filter()`）；並保留本地秘境離境守衛、`is_con_full` `5.0s` 節流、`matrix_cards.py` 海維夏詞條與錯字修正。

## v4.0.2 (2026-12-30)
- 正式版發布：彙總 `4.0.2-beta.1` 並整合角色程式碼工坊崩潰修復、陣亡隊友切換備援與內建莫寧補協奏最佳化（觸發 GitHub Actions CI 建置可攜包）：`src/gui/CharacterCodeTab.py` 補回缺失的 `import threading`，修復 `_open_workshop()`（避免工坊按鈕永久停用）與 `_import_workshop_code()` 的 `NameError`；`src/task/BaseCombatTask.py` 新增 `_is_char_portrait_dead()`（取 `box_char_{i+1}` 內圈，`mean_chroma < 4.0 and p90 < 6.0`），切換目標逾 `2.0s` 且連續 `2` 幀純灰時自動改切其他存活隊友（僅剩自己時就地繼續戰鬥）並為 `wait_switch()` 補齊 `10s` 逾時保護；`src/char/Mornye.py` 於空中 `2s` 補協奏迴圈優先釋放 `R` 並避開擊飛後補放聲骸；另整合 `4.0.2-beta.1` 之雲端 `ESC` `80ms`、終端 `X` 關閉備援、去 `Alt` 開指南、`wait_book()` 門檻 `0.5`、消除 `too many 2` 洗版與 `TacetTask` 重試。

## 4.0.2-beta.1 (2026-12-30)
- 雲端遊戲 `ESC` / `F2` / 無音區分頁點擊可靠性與 `too many` 洗版修復測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：重寫 `BrowserInteraction.back()` 為 `down_time=0.08`（避免 WebRTC 幀邊界吞掉 `ESC`）；`BaseWWTask.py` 新增終端選單右上角 `X` 關閉兜底（`(0.942, 0.058)`，上限 `2` 次）解決 `claim_mail()` 後 `ESC` 關不掉逾時問題、`_diagnose_main_hud()` 雲端改輸出 `mode=browser browser_hwnd=<hwnd>`、`use_stamina()` 修正剩餘體力日誌；`openF2Book()` 雲端改用 `80ms` 按鍵與回應等待並在未開啟時改走 `_open_book_from_terminal()`（去除 `Alt+Click` 滯留問題）、PC 端對齊時序與 `(0.7745, 0.0471)`、`wait_book()` 門檻提至 `0.5`；新增 `_find_best_feature()` 消除多別名 `too many 2` 洗版；`TacetTask.py` 體力首檢 `2.5s` 失敗即重按 `gray_book_boss`（備援座標改為 `(0.04, 0.297)`）。

## v4.0.1 (2026-12-29)
- 正式版發布：彙總 `4.0.1-beta.1`～`4.0.1-beta.3` 並整合 **31 個程式碼檔案**的三批行為程式碼全面排查修復（觸發 GitHub Actions CI 建置可攜包）：核心底座（`task.py`/`TaskExecutor.py`/`BaseWWTask.py`/`BaseCombatTask.py`/`CombatCheck.py`/`AxisWatch.py`）改為先釋放按鍵再 `reset_scene(check_enabled=False)`、以 `FinishedException()` 取代 `sys.exit(0)`、修復暫停符號反寫與超時邊界、為移動/開選單補全 `try...finally`（修正 `do_walk_to_box` 誤抬 `Dodge Key`）、加固月卡/秘境/`ensure_main()`/熊聲骸雙 `esc` 門控與 `AxisWatch` 守護執行緒；日常/刷本/聲骸（12 檔）為 `try_click_skip`/`GardenTask`/`TacetTask`/`EnhanceEchoTask`/`MergeEchoTask`/`FiveToOneTask`/`FarmEchoTask`/`FarmMapTask` 加上限與守衛、修復 `ChangeEchoTask` `TypeError`、`RedeemCodeTask`、`TacetTask`/`DomainTask` 體力判斷並移除 `DailyTask` 過期猴子補丁；自動打本/多帳號/觸發器/角色（13 檔）補齊 `TaskDisabledException` 透傳與 `load_chars()`、修復 `MatrixTask`/`WastesTask`/`MultiAccountDailyTask`/`MouseResetTask`（背景降頻 `4Hz`）及 `BaseChar`/`Zani`/`Carlotta`/`Changli`/`Augusta`/`Phoebe`/`ShoreKeeper` 卡鍵與無上限迴圈；並整合 `ensure_main()` 防無限 `ESC` 守衛與診斷、15 秒外掛提示可選「不再提示」及 GitHub 按網域路由快取與網頁版 Releases 自動回退。

## 4.0.1-beta.3 (2026-12-29)
- GitHub 外掛網頁版 Releases 自動回退與按網域獨立路由快取測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：將全域 `_prefer_direct` 改為 `_prefer_direct_by_host`，避免 `api.github.com` 與 `github.com` 路由互擾；當 API 同時遭遇代理 `403` 限流與直連逾時時，自動改走 `releases/latest`（`allow_redirects=False`）→ `releases/expanded_assets/<tag>`（含預發布 `/releases` HTML 回退與不分大小寫比對）繞開 API 限流；收緊 API/網頁逾時至 `(6, 12)`/`(6, 15)`、支援單次 `10054` 重試並略過多餘 `403` 重試（實網驗證 `Ryshcyn/ok-cube-duel` `1.2.5` 下載通過）。

## 4.0.1-beta.2 (2026-12-29)
- 外掛安裝體驗與 GitHub 下載連通性修復測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：15 秒外掛風險提示新增預設未勾選的多語言「不再提示」（僅於首次倒數並確認後持久化 `skip_import_warning` 至 `configs/ui_config.json`），統一 ZIP/GitHub/更新/`.okscript` 呼叫 `ImportWarningDialog.confirm_import()`；`ok/core/plugins.py` 新增 `User-Agent: ok-ww` 與 `_request_with_fallback()`，於 `ConnectionError`（含 `10054`）、`Timeout`、`SSLError`、`ChunkedEncodingError` 或 `HTTP 403/429/5xx` 時自動在系統代理與直連間切換重試並快取可用通道，並於 `PluginTab._job_finished()` 補齊失敗日誌。

## 4.0.1-beta.1 (2026-12-29)
- 修復 `ensure_main()` 無限連按 `ESC` 死循環與補齊 HUD 診斷測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：新增 `esc_setting` 暫停選單誤開守衛（`threshold=0.75`、`variance=0.006`，從 3D 大世界誤開時立即關回並重檢，連續 2 次仍未識別隊伍 HUD 則乾淨關回並中止，不再於 `LOGIN_TIMEOUT=600s` 下盲按最多 300 次；選單內啟動不誤判）；新增 `64×36` 縮圖 `A ↔ B` 往返守衛（第 4 次按鍵前中止）、連續 `4` 次靜止畫面暫停、硬上限 `12` 次（雲端 `BackBrake` 不誤計，登入/月卡/重連/點擊繼續自動歸零）；並新增 `_diagnose_main_hud()` 輸出解析度、視窗幾何、`char_1/2/3_text`/`esc_setting`/`world_earth_icon` 的最高分與 `(dx, dy)` 偏移及單次 `ensure_main_hud_miss` 診斷截圖。

## v3.9.49 (2026-12-28)
- 正式版發布：彙總 `3.9.49-beta.1`、`3.9.49-beta.2` 並修復表格欄寬坍縮與淺色模式缺少上沿描邊（觸發 GitHub Actions CI 建置可攜包）：`style_item_view()` 替換 `_TableHeader` 時完整保留每欄 `resizeMode`/`sectionSize`/隱藏狀態與表頭屬性（修復 `EndgameTab` 與 `AxisRecorderTab` 表格擠壓），並調整 `PICK_COMBO_CHARS = 16` 使預設 `1200×800` 視窗零橫向捲動；淺色模式將 `card_specular`/`spec_line` 改為 `tokens["border"]`、`button_specular`/`float_specular` 改為 `tokens["border_strong"]`，修復按鈕/卡片/彈窗上沿描邊消失（深色模式保留微光邊）；並整合 PC 無邊框 2K 自動適配、退出 `eventFilter` 遞迴修復、零閃黑快照切頁（`0.80–0.86 ms/幀`）、單全域懶掛載 `_TouchScrollEventHub` 與 `LazyPage` 閒置預熱。

## 3.9.49-beta.2 (2026-12-28)
- 零閃黑切頁流暢度與深度 UI 效能最佳化測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：`AnimatedStackedWidget` 改用透明安全單張 `QPixmap` 快照平移並以 `setMask` 遮蔽子樹重繪（含左上 `12px` 圓角裁切與 `resizeEvent` 守衛），`1.5×` DPI 單幀提速 `5.3×–8.4×`（`0.80–0.86 ms/幀`，21 組主題/材質/頁面驗證 `diff=0.00%`、`flash=(0/0)`）；`touch_scroll.py` 收斂為單一懶掛載 `_TouchScrollEventHub`，僅拖曳/捲動時掛載、閒置自動卸載，桌面滑鼠全域 `eventFilter` 開銷降為 `0`；`MainWindow.py` 消除 `LazyPage` 兩次滑動並加入閒置預熱；`window.py` 依 `event.region() ∩ _mica_region()` 裁切背景、`navigation.py` 快取圖示、`EndgameTab.py` 延後失效重排並差異更新表格。

## 3.9.49-beta.1 (2026-12-28)
- PC 端無邊框 2K（`2560×1440`）自動適配與退出 `eventFilter` 遞迴錯誤修復測試版（不建置發行包，請在啟動器開啟「檢查測試版本」取得）：新增 `get_window_frame_size()`（`AdjustWindowRectExForDpi` 無閃預估邊框）、`hide_title_bar()`（儲存原樣式並設 `WS_POPUP`，含 `_to_signed_long()` 避免溢位）與 `show_title_bar()` 無損還原；升級 `HwndWindow.try_resize_to(..., borderless_sizes=None)`，顯式指定 `2560x1440`（或 `--resize`）僅因視窗邊框超螢幕時自動切換為置中無邊框縮放（失敗自動回退視窗化，預設 `Auto` 不受影響），同步更新繁簡說明與 `.mo`（`70/70`）；並修復 `touch_scroll.py` 與 `mouse_buttons.py` 未在 `destroyed`/`aboutToQuit` 卸載全域事件過濾器導致退出時刷出數千行 `RuntimeError: Error calling Python override of QObject::eventFilter()` 的問題。

## v3.9.48 (2026-12-27)
- 正式版發布：彙總 `3.9.47-beta.1` ~ `3.9.48-beta.6` 全部改進，新增 **2560×1440（2K）解析度支援與自動調整選項**，並完成新增「其他 → 抽卡記錄」頁面 Apple-design 動效與佈局精修（觸發 GitHub Actions CI 建置可攜包）：雲端遊戲新增 `2560x1440`、基本設定新增聯動子選項 `Auto Resize Resolution`（含繁簡翻譯與視窗化 2K 提示）、跑軸錄製新增 `2K 2560×1440`；修復 `BaseCombatTask.py` 跨解析度協奏面積 `con_full_size` 錯配（保留面積法 `count_rings`）；精修 `OtherTab`/`GachaPanel`/`GachaForecast`/`GachaManual`（動態圖示名、`AnimatedStackedWidget`、彈簧進度條與觸覺 `PoolButton`、單行標題列、WCAG AA 強調色文字、曲線漸層填充、260px 補錄捲動區與 `tnum` 等寬數字）；並整合雙上游同步（`okww v4.0.2`、`ok-script 3.0.35`、`coco-ww` 預覽修復與抽卡記錄，維持排除 `measure_con_arc` 與金色主題覆寫）與完整 Apple-design 重構。

## 3.9.48-beta.6 (2026-12-27)
- 雙上游同步測試版（`okww v4.0.1 -> v4.0.2`、`ok-script 3.0.34 -> 3.0.35`、`coco-ww v2.0.10 -> main` 預覽；不建置發行包，請在啟動器開啟「檢查測試版本」取得）：同步 `AutoLoginTask`（60s 月卡檢查）、`CultivationTask`（OpenCC 繁簡歸一、提前開放確認、雙行聲骸與翻頁 `3->6`）、`DomainTask`（未達寶箱退本重試）、`EchoBoxMixin`（英文 `Valuables`）、函數級 `BaseWWTask`/`DailyTask`/`MultiAccountDailyTask`（1440p 寶箱全尺寸匹配、先約電台結算彈窗、七日簽到逐份領取，保留自有修補）與 `MultiAccountConfigDialog`（寬度 `1040`），維持排除 `BaseCombatTask.py` `#1971` `measure_con_arc` 黑名單；差量移植 `ok-script 3.0.35`（`runtime.quit()`、子工作階段 DPI 與服務帳戶過濾、`ContentLayer.hasHeightForWidth()`）；合入 `coco-ww` 懸浮按鍵框背景顯示與層級修復、新增「其他 → 抽卡記錄」頁（`src/gacha/*`、`OtherTab`/`Gacha*`，適配 `plugins.axis_recorder.gamelog`、本地 `text_on()` 與 `shiboken6.isValid()` 守衛，跳過金色主題覆寫）、`EndgameTab` 位置格警告圖示、`RecorderTab` 晶片間距，並補齊 2 條遺漏的工坊繁簡翻譯（70/70）。

## 3.9.48-beta.5 (2026-12-27)
- 4 批 Apple-design 全面評估最佳化、WCAG AA 對比度校準、鍵盤無障礙與非同步/響應佈局測試版（42 個程式碼檔案；不建置發行包，請在啟動器開啟「檢查測試版本」取得）：修復 `CollapsiblePane` 中途反轉、`Toast` 彈簧回彈與滑出關閉、`StatusDot`/`ProgressRing` 背景停錶、`Switch` 像素動量投射、`motion_changed` 解耦、`MainWindow` 多螢幕負座標、`child_session_tab` 引導展開與音訊輪詢、`RecorderTab` 148px 錯位/快捷鍵守衛/抽屜對稱收合、`EndgameTab` 表格主題重繪/角標對比度/`FlowLayout` 換行、`CharacterCodeTab` 移除 `hideEvent` 彈窗/補 14 處 `deleteLater()`/工坊非同步下載、`backup.py` 安全預設路徑與刪帳號/刪預設確認；全量校準 WCAG AA 對比度（≥4.5:1），補齊 `Button`/`OptionCard`/`TabStrip`/`NumberBox` 焦點環與方向鍵、`Popover` 自動翻轉、`Dialog` 危險預設取消、`smooth_scroll` 尊重 `reduced_motion`、`MessageWindow` 自適應、`RunBar` 同心 `30px`、`LogPage` 雙行工具列、`EditTaskTab`/`MarkUpWindow` `QSplitter`、`TemplateTab` 無匹配空態與 `shiboken6.isValid()` 守衛。

## 3.9.48-beta.4 (2026-12-26)
- 彈窗重疊、用人面板黑閃與遊戲視窗彈窗高度回歸修復測試版（5 個程式碼檔案；不建置發行包，請在啟動器開啟「檢查測試版本」取得）：修復 `AxisPicker`/`TeamPicker` 頁腳與清單重疊（補齊 `hide() + setParent(None)`、新建立即 `.show()`、`Popover._activate_subtree()` 遞迴 `ensurePolished()` 及彈性清單高度，30 組測試零重疊）；`CollapsiblePane` 改用透明 `QPixmap` + `render(DrawChildren)` 徹底消除 `#1e1e1e` 黑閃；還原 `ConnectionPopover` 無 `QScrollArea` 完整高度（`520×624`）；加固 `OptionGroup.set_options()` 與預覽列動態更新。

## 3.9.48-beta.3 (2026-12-26)
- 字體回退與 4 批 UI 動效/響應/卡頓修復測試版（33 個程式碼檔案；不建置發行包，請在啟動器開啟「檢查測試版本」取得）：還原原版 `FONT_FAMILY` 與 `600/700` 字重（保留新 `Switch` 與小地圖修復）；`StatusDot`/`ProgressRing`/`smooth_scroll` 併入共享 `frame_clock` 並支援活動螢幕更新率；`ComboBox` 改彈簧、彈窗補對稱退場與 `Tab` 焦點陷阱、`SettingRow` 響應式寬、`PythonHighlighter` 支援淺/深色、`OverlayWidget` 隱藏停錶、`MarkUpWindow` 色塊改 `paintEvent` 且最小 `960×600` 支援 `Esc`；工具箱 `mirror`/`backup` 移至背景執行緒（移除 `processEvents()`）；補齊 6 處 `tabular=True` 與 10 處 `install_smooth_scroll`；`child_session_tab`/`UpdateCard`/`EndgameTab` 接入 `CollapsiblePane`、`RecorderTab` 分割條彈簧、`ConnectionPopover` 可滾動、`tasks_page`/`diagnosis_page` 改 `QSplitter`、`TemplateTab` 加 `40ms` 防抖；修復彈窗/氣泡第 0 幀關閉卡死、`SettingRow` 隱藏鎖寬與 `self.table` 筆誤。

## 3.9.48-beta.2 (2026-12-26)
- 字體清晰度、`Switch` 開關視覺與小地圖崩潰修復測試版（6 個檔案；不建置發行包，請在啟動器開啟「檢查測試版本」取得）：本機偵測到 `Noto Sans SC` 時置頂並以 `500 Medium` 取代過粗的雅黑 `700` 粗體（無此字體自動回退 `Microsoft YaHei UI` + `600`），同步更新 `qss.py`、`EndgameTab.py`、`RecorderTab.py` 與 `character_code/tab.py`；重繪 `switch.py` 為柔和半透內凹漸層槽 + `0.75px` 微光邊 + `18px` 圓鈕與雙層柔影；修復 `RecorderTab.py` 縮回 `zoom <= 1.0` 淡出小地圖時的 `NoneType.adjusted` 崩潰並將觸發移出 `paintEvent()`。

## 3.9.48-beta.1 (2026-12-26)
- Apple-design 流體動效、玻璃材質與單頂欄殼層重構測試版（26 個檔案；不建置發行包，請在啟動器／關於頁開啟「檢查測試版本」取得）：新增 `spring.py`（解析解阻尼彈簧、單一閒置停表 `FrameClock` 與戰鬥後台零開銷避讓）及 `surface.py`（頂部高光邊、9-Patch 柔影快取與滾動漸顯頂線）；升級 `theme.py`/`qss.py`/`labels.py`/`config.py`（曜石玻璃／凝脂白瓷 5 層縱深、光學字距、等寬數字與 `fluid`/`reduced` 動效設定）；全面觸覺化 `motion.py`/`smooth_scroll.py`/`buttons.py`/`switch.py`/`dialogs.py`/`popover.py`/`feedback.py`/`tabs.py`（移除 `QGraphicsOpacityEffect`、支援 Switch 拖曳與 Toast 上滑關閉）；重構通頂側欄 + 單行 `52px` 頂欄 + 靈動運行島與 `160ms` 主題融變；精修 `tasks_page.py`、`settings_page.py`、`log_page.py`、`EndgameTab.py`、`RecorderTab.py`、`MultiAccountConfigTab.py` 與 `character_code/tab.py`；同步修復 `FrameClock` 重入丟幀、`StatusDot` 最小化跳過重繪、側欄品牌雙行排版與 `RunBar` 寬度裁切（20 彈簧 `0.0506 ms/幀`，陰影快取 `49/50` 命中）。

## 3.9.47-beta.1 (2026-12-24)
- UI 效能與動效流暢度最佳化測試版（不建置發行包，請在啟動器／關於頁開啟「檢查測試版本」取得）：復用 `EndgameTab` 配隊表下拉控制項並修復 `ChainPopover` 樣式覆蓋（6 行重排 `77.1ms -> 0.7ms`）、三彈窗改於初始化與換主題套用 QSS、僅刷新可見且有變化的狀態文字；`RecorderTab` 加入 `max_ends` 二分篩選、快取裁剪路徑與字型、`LapStrip` `9px` 局部重繪、`NowPanel` HTML 判等去重與 `export_usage()` 降頻至 `20s`；`MultiAccountConfigTab` 動態輪詢（`1000ms/2000ms`）與表格髒檢查；`table.py` 局部懸停重繪與表頭路徑快取；`smooth_scroll.py` 啟用 `PreciseTimer` 與螢幕更新率自適應；`inputs.py` 統一 `OutQuart` 與 popup 守衛；`OverlayWidget.py` 閒置跳過冗餘重繪。

## v3.9.46 (2026-12-24)
- 修復啟動後反覆按 `ESC`、先約電臺領獎被「點擊空白處繼續」遮罩卡住跳過，以及無音區清完怪後空 A 與收尾多等 `10s` 的問題：新增 `dismiss_tap_to_continue()` 與首幀 `0.5s` 緩衝及連續 `ESC` 告警（`BaseWWTask.py`、`DailyTask.py`）；PC 端 `has_health_bar()` 補橫條寬高比過濾（`>= 2.5`）並收緊 Boss 血條最小寬度、加上 `10s` 節流座標日誌（`CombatCheck.py`）；`TacetTask.target_enemy_time_out` 調優至 `5s`。

## v3.9.45 (2026-12-24)
- 選擇性同步 `coco-ww v2.0.9 -> v2.0.10`（跳過「匯出日誌」與 5 個 `ok/ui/qt/` 改動）：補上清宵、穗穗、秧秧·玄翎放聲骸，合入預設關閉的「懸浮按鍵框」（`src/keybar/*`，適配 `src.plugins.axis_recorder` 與 `LiveLog.close()`，無閃黑／零待機開銷）。
- 一併合入自動打本實機修正（修復 `walk_to_marker()` `A↔D` 繞圈振盪並統一深塔/矩陣尋路、雙彈窗節流重置、矩陣編隊短等待、4K 先二值化覆蓋 `purple_target_distance_icon` 與 `e_forte`），並將 `config.py` `links.github` 改指本專案倉庫。

## v3.9.44 (2026-12-23)
- 進一步提升自動打本編隊選角速度：`_rank()` 改用兩階段等價快篩（無遮罩 `TM_CCORR` 粗篩＋前 8 名原版帶遮罩精排，59/59 全角色零漏檢）、`WastesTask.other_team` 改為按需延遲讀取並將點隊伍行等待縮至 `0.7s`、`set_formation()` 改為 `0.25s` 讀一次未變再補等 `0.35s` 複讀。

## v3.9.43 (2026-12-23)
- 修復海墟／深塔／矩陣開戰標記（`abyss_tower_start_marker`）在 1080p/1440p/900p/720p 下因先縮放再二值化導致辨識失敗、無法向前走到標記處並按 `F` 開打的問題（`src/task/process_feature.py` 改為先在 4K 原圖二值化再以 `INTER_AREA` 縮放，`1080p` 分數 `0.702 -> 0.825`；`src/task/BaseCombatTask.py` 閾值調優至 `0.70`）。

## v3.9.42 (2026-12-23)
- 提升自動打本編隊選角速度（`read_preview()` 先以中間尺寸 `144` 快掃、`set_formation()` 複用點擊後結果並縮短等待至 `0.5s`）。
- 節流 `find_start_marker()` 內 OCR 彈窗檢測、`walk_to_marker()` 跳過逐幀 OCR，並移除 `WastesTask.wait_arena_or_result()` 提前觸發 `load_chars()` 的 `in_combat()` 呼叫，補齊進場與尋路日誌。

## v3.9.41 (2026-12-23)
- 自動打本「自動排」現在優先使用本地自訂軸（生效中的本地軸最優先，其次本地存檔軸，再依輪椅 > 普通 > 進階順序）。
- 補齊 `Lily`、`Qingxiao`、`Suoming` 繁簡中文翻譯並統一 `Suoming` 字形。

## v3.9.40 (2026-12-23)
- 修正自動打本兩處本地軸被隱藏／蓋掉的問題：未勾選「允許進階軸」時保留本地已有的進階軸（供「本地配隊」與下拉手選），以及版本去重時本地生效版優先於未下載的工坊新版並在手選列表同時保留兩者。
- 補齊安娜中文翻譯（`EXTRA_ZH_NAMES` 及 `i18n/zh_CN`、`i18n/zh_TW` `.po`/`.mo`）。

## v3.9.39 (2026-12-23)
- 合併主上游 `okww v3.8.37 -> v4.0.1` 增量（保留 `GalGameTask` 與 `RahaiBlocksTask`，跳過 `src/user_data_transfer.py`）：雲遊戲隱藏游標與中鍵原地重設視角、登入等待更新並接續重啟、日常「領取版本獎勵」與先約電臺獎勵彈窗確認、無銘探索者重新挑戰驗證、愛彌斯雙人隊留場輸出。
- 差量移植 `ok-script 3.0.29 -> 3.0.34` 非 UI 修正（`CoIncrementMTAUsage` 修正 WGC 重啟閃退、WebRTC 無 WGC 支援、`--disable-blink-features` 合併與 `task_exit_code` 傳遞）。
- 合併 `coco-ww v2.0.6 -> v2.0.9` 增量（排除 `MacroKit`、`CustomCharLoader`、`CharacterCodeTab`、`BossBook` 與快捷方式）：新增雙模態角色安娜與自動打本登記、修正切人灰頭像誤辨識、更新緋雪/穗穗/洛瑟菈手法、深塔/海墟/矩陣防卡死與辨識修正、以及 `src/plugins/axis_recorder/` 競態與當機修正。
- 依 msgid 追加 5 語系 6 條新詞條並重新編譯 `.mo`。

## v3.9.38 (2026-12-21)
- 雲端遊戲執行與擷取修復：`browser.py`（`ws-failed` 漸進退避 `5s→10s→30s` 與狀態日誌節流）、`BaseCombatTask.py`（雲端多連通塊保留最大面積並節流警告）、`BaseWWTask.py`（雲端領獎逾時 `45s` 與體力 OCR 異常低值複讀）、`TrayNotifier.py`（任務開始氣泡去重）。
- 同步主上游 `okww v3.8.35 -> v3.8.37`：雲端瀏覽器視窗自動貼合一次（`src/cloud_window.py`）、聲骸主屬性區分「暴擊」與「暴擊傷害」、培養材料獎勵詳情不可讀時核對庫存、`DailyTask.py` 合併優先 `F4` 與瀏覽器標題/等級核對及「暫未開播」快速跳過。
- 同步生態上游 `coco-ww v2.0.3 -> v2.0.6`（跳過 `MacroKit`、`dialogs.py` 與未發版 `v2.0.7`）：內建 OpenCC 繁轉簡字表（`ok/third_party/opencc_t2s.py`）、自動打本矩陣/深塔/海墟全面升級（詞條與讀怪、總分停手、預期重打與椰果軸保底、開場切 1 號位、結算停手、信物與返回海墟重打），並保留本專案 UI 與離線後備修補。

## v3.9.37 (2026-12-20)
- 修復每日任務先約電台開啟邏輯（`src/task/DailyTask.py`）：優先按 `F4`，未離開大世界再回退 `Alt+點擊`（`try/finally` 確保釋放 `Alt`），並整合上游 `v3.8.35` 頁面辨識與跳過提示。
- 修復雲端鳴潮 WebRTC 壓縮下協奏環誤判為 0（`src/task/BaseCombatTask.py`）：僅於 `is_browser()` 時啟用 `CLOUD_CON_COLOR_RELAX = 15` 與 `5x5` 閉運算，PC 端維持不變。
- 同步主上游 `okww v3.8.31 -> v3.8.35` 增量修復與 `ok-script 3.0.29` 非 UI 修正（未動任何 `ok/ui/` 檔案）：啟用雲端遊戲開關、繁中 OCR 簡化登入辨識、復活導航防護、夢魘巢穴重試上限、培養材料列定位、聲骸強化備選詞條、4C 聲骸重連與重挑驗證、雲端頁面解析度檢查、PC 防重複啟動與日誌容錯。

## v3.9.36 (2026-12-18)
- 修復 `Dialog` 在 `open()` / `_fit()` 時將子類顯式加寬的面板重新壓回預設 `440px` 的問題：`ok/ui/qt/kit/dialogs.py` 現會在適配前同步子類設定的 `panel.setFixedWidth(...)`，一併恢復工坊、匯出、匯入與隊伍資訊彈窗的完整寬度。
- 擴大角色代碼「團隊工坊」匯入視窗尺寸（`src/plugins/character_code/tab.py`）：`PolishedWorkshopDialog` 調整為寬 `1140px`、隨視窗自適應高至 `700px`，並調整操作欄寬（`108px`）與按鈕尺寸，在預設 `1200x800` 視窗模式下即可完整顯示到最後一格「匯入」按鈕。

## v3.9.35 (2026-12-17)
- 修復連線面板的「遊戲視窗 / 截圖方式 / 選擇互動方式」下拉全空問題：`ok/util/win32_window.py` 在 `EnumWindows` 遇到視窗列舉瞬間銷毀（`GetClassName`/`GetWindowText` 拋 pywintypes 1400）時略過該視窗，不再讓整個裝置掃描中斷、`device_dict` 變空。

## v3.9.34 (2026-12-17)
- **同步 okww v3.8.31 功能修復（略過打包/網盤改動）**：雲鳴潮相容模式（可選 1080p/900p/720p 瀏覽器解析度，返回主畫面時節流 ESC）與雲輸入節流。
- **切換帳號更穩**：點切號匹配前先確認連線提示、ESC 選單開不出來會重試、關閉月卡與「點擊空白處繼續」獎勵彈窗、登出前先確認。
- 補齊 6 語系 i18n；本專案獨立的打包體系、pyappify、依賴鎖定、發布說明與 self-use 標記均保持不變。

## v3.9.33 (2026-12-15)
- **同步 coco-ww v2.0.2 → v2.0.3（自動打本「全自動分析(測試)」）**：推薦配隊新增各玩法獨立打法下拉；全自動分析不看手選，深塔先讀每層深境干擾挑隊，矩陣用出分模型讀怪／排先後並支援打差了重打或換隊、按傷害構成選增幅迴路，海墟由程式挑隊與信物；新增 `src/endgame/{damage_profile,matrix_cards,matrix_model}.py` 與矩陣重打次數設定。
- **跑軸復盤對上游戲日誌**：新增 `src/plugins/axis_recorder/gamelog.py`，每局收尾後讀取鳴潮 `Client.log` 挑出招、沒放出來、大招演出、協奏、換人與 BOSS 狀態存為 `<局>.game.json`；復盤頁增加「遊戲」泳道、「此刻 · 遊戲裡」與選單手動對上日誌，並保留舊記錄格式相容。
- **工坊與配隊介面聯動**：角色代碼頁開啟工坊時順便快取工坊索引供自動打本使用；配隊表懸停顯示結構化隊伍卡片，介面適配本專案自有 UI 重構，保留本地隊優先加權、`yamadafz` 離線鏡像源及原有依賴鎖定。

## v3.9.32 (2026-12-14)
- **無閃黑高速切頁動效（`ok/ui/qt/kit/motion.py`）**：移除 `AnimatedStackedWidget` 的整頁 `QGraphicsOpacityEffect` 與逐幀 `setGeometry()`，改為純 `page.move()` 平移與 `OutQuart` 緩動（`160 ms` / `16 px`），徹底消除透明緩衝導致的閃黑與子控制項重複排版。
- **全域自適應平滑滾輪（`ok/ui/qt/kit/smooth_scroll.py`）**：新增 `SmoothScrollFilter` / `install_smooth_scroll`（基於 `QElapsedTimer` 的二次緩出插值，保留觸控板像素滾動與嵌套邊界透傳），覆蓋 `Tab`、導覽欄、任務頁、設定頁、全域設定頁、關於頁、外掛頁與排程頁。
- **微互動與版面最佳化**：將導覽、開關、對話框、浮層與 Toast 動效統一調整為 `OutQuart`；於 `SettingRow`（`ok/ui/qt/kit/cards.py`）加入同寬 `Resize` `heightForWidth()` 去重。

## v3.9.31 (2026-12-14)
- 將 `v3.9.29`/`v3.9.30` 中的實驗性 UI 改動完整回退至 `v3.9.28` 渲染基線（移除 `_TransitionOverlay` 快照合成、移除 `TaskDetail` 表單 `takeWidget()` 快取、恢復 `PluginTab` 原生載入與彈窗/浮層原生動效），徹底消除介面切換閃黑與桌面閃窗問題。
- 在 `v3.9.28` 基線上僅保留零渲染風險的效能最佳化：
  - 為 `ThemeManager` 加入顏色/強調色/Token/樣式表/調色盤快取與單次刷新 `set_all()`，並於 `ok/ui/qt/kit/icons.py` 加入 SVG/著色圖示快取。
  - 為 `Button`、`RunBar`、`ConnectionPill`、`TaskRow`、`TaskDetail` 加入狀態與樣式去重並於隱藏或最小化時略過輪詢。
  - 預轉換 `NavItem` 圖示漸層影像，微調切頁時長與位移至 `180 ms` / `16 px`，並將 `AxisRecorderTab` 初次載入與計時器延後至 `showEvent`/`hideEvent`。

## v3.9.30 (2026-12-14)
- 修復 `AnimatedStackedWidget` 切頁動畫閃黑問題（`ok/ui/qt/kit/motion.py`）：改用 `WA_OpaquePaintEvent`，並於合成前後頁快照前先偵測並填滿上層 `Card` 或視窗的不透明背景色。
- 修復 `TasksPage` 切換任務時桌面短暫彈出獨立視窗的問題（`ok/ui/qt/tasks/tasks_page.py`）：分離與快取的 `ConfigForm` 始終維持父元件歸屬，嚴格先透過 `setWidget()` 掛載再 `show()`，釋放前先隱藏。
- 修復外掛頁側邊欄懶載入後的漢化遺失問題（`ok/ui/qt/MainWindow.py`）：使用 `QCoreApplication.translate("PluginTab", "Plugins")` 正確對應內建翻譯資源。

## v3.9.29 (2026-12-14)
- **介面流暢度與動效效能全面最佳化**：
  - 將 `AnimatedStackedWidget` 切頁動畫重構為離屏雙圖層快照合成繪製（`OutQuart` 180 ms，單幀繪製提速約 7.6x），預轉換 `NavItem` 圖示漸層影像，並將導覽、對話框、浮層與 Toast 緩動統一為 `OutQuart`。
  - 為 `ThemeManager` 加入顏色、強調色、Token、樣式表與調色盤快取及單次合併刷新 `set_all()`；於 `ok/ui/qt/kit/icons.py` 加入 SVG/著色圖示 `@lru_cache` 快取。
  - 為 `Button`、`RunBar`、`ConnectionPill`、`TaskRow`、`TaskDetail` 加入狀態去重並於視窗最小化或隱藏時略過定時刷新；`TaskDetail` 依任務快取 `ConfigForm`（切換任務提速約 15x）；`PluginTab` 改為 `LazyPage` 懶載入；`AxisRecorderTab` 延後初次讀盤與計時器至顯示時啟動、隱藏時停止。
- **靜默執行時期防護（`src/runtime_guard.py`，預設啟用，無介面變更）**：
  - 整合日誌去識別化、`PROCESS_QUERY_LIMITED_INFORMATION` 受限程序查詢、OpenVINO GA4 遙測靜默、`DeleteDC` 0.5 秒防卡死保護及 `BlockInput` 空操作。

## v3.9.28 (2026-12-14)
- 徹底修復不使用啟動器直接啟動 ok-ww 時無法檢查更新且版本號顯示 `dev` 的問題：
  - 移除 `.gitignore` 中遺留的 `pyappify` 忽略規則（並將 `update/` 收斂為 `/update/`），確保啟動器同步 `repo` 至 `working` 時能正常更新 `working/pyappify/` 與 `ok/update/`。
  - 修復 `pyappify/__init__.py`：只要非啟動器啟動（`PYAPPIFY_VERSION` 為空），即使硬碟上存在 `ok-ww.exe` 也透過 `detect_app_checkout()` 讀取真實版本標籤，使直接啟動時的標題列、關於頁版本號與增量更新日誌均正常顯示並可檢查遠端更新。

## v3.9.27 (2026-12-14)
- 修復「檢查更新」報 PyAppify does not support checking for updates for pyappify_version: None：偵測到啟動器檔案但程序非啟動器啟動時，回退到 standalone 讀取版本。

## v3.9.26 (2026-12-14)
- 全面最佳化頁面啟動、編輯回應、背景輪詢與記憶體佔用：
  - 「自動打本」預設收合時延後建構 61 張選角卡片與頭像解碼（點擊展開時按需建立），閒置時定時器自動降頻至 `2000ms`；`axis_catalog.local_entries()` 新增檔案 `(size, mtime_ns)` 增量快取。
  - 「角色程式碼」編輯器差異高亮加入 150ms 防抖，快速輸入不再每次按鍵觸發全檔比對。
  - 「日誌」頁 `LogBuffer` 預快取小寫文字加速 5 萬行搜尋，頁面隱藏時延後主題重新高亮，重建篩選時減少無效重繪。
  - 「工具箱 -> 隊伍備份」新增 SHA256 檔案統計快取並改由背景執行緒進行複製與校驗，備份過程不再凍結介面。
  - 「跑軸記錄」`media.py` 將原圖環形緩衝上限由 320MB 調整為 192MB、結束後保留時間縮短為 30s。

## v3.9.25 (2026-12-14)
- 修復「角色程式碼」頁切換隊伍時右側角色名、`TabStrip` 成員切換條與預設數量不同步及重影問題，並將角色頭像全面切換為 `assets/char_heads/` 完整 `128×128` 頭像素材（不再使用殘缺的戰鬥 HUD 識別框裁切圖）。
- 「自動打本」頁面「用人」選角區塊預設改為收合狀態，點擊後再展開完整清單。
- 補齊「兌換碼」任務（`RedeemCodeTask`）說明文案、執行狀態與日誌輸出的中文翻譯。

## v3.9.24 (2026-12-14)
- 重構「工具箱」與「多帳號設定」介面：工具箱接入固定頁首 `TabStrip('pill')` + `AnimatedStackedWidget` 切換，工坊快取新增 KPI 指標卡、`SettingGroup`/`Switch` 開關與進度條，隊伍備份升級為 Kit `Table` + 狀態膠囊並自動摺疊正常的權限卡片；多帳號卡片新增序號徽章、語意狀態膠囊與上移/下移排序，彈窗模式隱藏重複標頭並修正對話框寬度遭壓縮的問題。
- 全面升級「關於」「日誌」「遊戲熱鍵」「任務」「排程任務」「診斷」及浮層互動細節：「關於/更新」重構為兩段式品牌名片與可捲動更新日誌框；「日誌」改用分段層級篩選、即時 WARN/ERROR 統計膠囊並將「跳到最新」移至底欄；「遊戲熱鍵」依功能拆為三組鍵帽輸入；任務多選設定升級為圓角可選 Chip；「排程任務」彈窗替換原生 `QTimeEdit`/`QCheckBox`；「診斷」頁新增縮圖清單分層繪製與滾輪縮放看圖；「跑軸複盤」打包回饋改用 Kit `Dialog`，自動打本深塔複寫改用膠囊開關，並為 Kit 彈窗/氣泡/Toast 補上輕量漸入過渡。

## v3.9.23 (2026-12-14)
- 重構「角色程式碼」頁與工坊/匯入等彈窗 UI：左側隊伍欄接入 Kit Card、即時搜尋篩選與收斂選單（「匯出」「上傳」「刪除」收進更多選單）；右側升級為圓角角色頭像（支援角色頭像備援）、3 角色 `TabStrip` 分段切換條、語意化程式碼狀態膠囊與嵌合圓角編輯器；同步去除工坊彈窗表格多餘格線並對齊彈窗欄位排版。

## v3.9.22 (2026-12-14)
- 重構「自動打本」介面佈局與控制項：新增頂部模式駕駛艙（置頂開始/停止主按鈕與即時狀態），將「用人」改造成可摺疊輕量化圖鑑卡（單實例共鳴鏈選單、摺疊後顯示已選頭像預覽條），配隊表精簡合併冗餘欄位並改用平順內嵌控制項、海墟層級切換膠囊及原生 `SettingGroup` / `Switch` 執行設定。
- 精修「跑軸複盤」影院視圖與時間線：時間線與分圈條全面對齊程式紫灰雙主題色彩令牌，新增圓角事件塊、捲動漸層邊緣與播放頭游標；畫面與控制條分層懸浮，「此刻」面板結構化為圓角微卡片，底部抽屜升級為 `TabStrip` + `AnimatedStackedWidget`。

## v3.9.21 (2026-12-14)
- 還原工具箱頁籤卡片/按鈕描邊：移除會級聯到子控制項、覆蓋框線的內聯樣式表。

## v3.9.20 (2026-12-14)
- 修復工具箱頁籤（工坊快取 / 隊伍備份）深色背景問題：改用程式內建 TabStrip 與透明容器，不再用 QTabWidget。

## v3.9.19 (2026-12-14)
- 修復兌換碼設定頁：移除過寬的輸入框固定寬度，描述文字不再在非全螢幕視窗被擠成直排。
- 工坊離線快取與隊伍備份合併為「工具箱」頁籤（子標籤切換）；自動打本移到「執行」板塊；角色設定併入「設定」頁，不再單獨開頁。
- 強化 Windows 托盤通知：補充診斷日誌、繞過框架二次系統通知開關並加托盤圖示兜底，新增 test_notification() 便於測試。

## v3.9.18 (2026-12-14)
- 新增「自訂兌換碼」任務：在任務設定中填入自己的兌換碼（以空格分隔），每個帳號各兌換一次並可選擇領取郵件獎勵。
- 內建 ok-script 升級至 3.0.27b2：雲端遊戲擷取改用開發者協定（不再依賴 Playwright），OpenCV/OpenVINO 改用精簡版；保留 Edge 優先。
- 同步拉海積木獎勵彈窗重試修復、coco-ww 自動打本配隊改進（標準隊優先、高命座主C優先、矩陣疲勞感知配隊）。
- 保留全部自有功能（本地代碼優先、工坊離線鏡像、角色頭像、增強托盤通知、非角度法協奏邏輯）；coco-ww 匯出隊伍卡片介面暫緩。

## v3.9.17 (2026-12-12)
- 同步上游 v3.8.21 → v3.8.26 的核心修復，並將內建 ok-script 從 3.0.19 升級至 3.0.26：RDP 遠端桌面略過顯示卡驅動程式後處理檢查並非同步執行、修復 WGC 擷取回退競態、關閉程式時僅登出自身啟動的 Windows 子工作階段、過長分頁文字改以省略號截斷並支援滑鼠停留顯示完整名稱。
- 函式級移植聲骸 YOLO 辨識 DirectML 設定與 OpenVINO 回退、技能冷卻暗色數字 OCR 回退、培養目標缺列/已滿足略過、每日任務重登位於副本內先退出、芬萊克副本刷取略過大世界傳送、3.8 GalGame 進入旅程最多重試 3 次等修復（完整保留面積法協奏偵測、角色代碼熱切換與增強托盤通知）。
- 更新 README.md，將本專案明確定位為獨立專案，補充對 coco-ww 的致謝並保留對原上游專案的致謝。

## v3.9.16 (2026-12-10)
- 補回角色頭像素材（58 張預設頭像、12 張外觀/女漂泊者、3 張卡面），自動打本頁頭像與遊戲內角色列表辨識恢復正常。
- 「自動打本」選人面板的「現成的隊」新增「本地配隊」列；選取時會一併固定這份本地軸，避免被工坊裡分數更高的軸替換。
- 發佈流程：推送 v* 標籤會自動建置並發佈可攜 7z 到 GitHub Releases，別人不用安裝 Python 也能直接使用。

## v3.9.15 (2026-12-10)
- 自動打本優先使用既有的本地程式碼：本地存檔 +10，正在生效的自訂隊再 +20；工坊軸只有強一整級時才會替換。
- 工坊軸下載失敗時，該層退回同隊其他本地軸或內建程式碼，並在日誌中說明替換情況，不再直接跳過整層。

## v3.9.14 (2026-12-10)
- 自動打本接入角色程式碼工坊快取（yamadafz/ok-ww-char-code 與 okww-toolbox 離線鏡像）作為第二個來源，軸目錄從 39 筆增加到 118 筆。
- 已鏡像到本地的軸無需連網即可安裝，介面上標註「本地鏡像」。

## v3.9.13 (2026-12-10)
- 移植 coco-ww 的自動配隊與自動深淵，新增「自動打本」頁，涵蓋深塔、海墟與矩陣。
- 含角色庫（命座/鏈數）、推薦配隊、手動指定、依玩法選項與一鍵開始；隊伍程式碼熱切換，不必重啟程式。
- 隊伍程式碼可來自工坊、本地自訂隊或內建程式碼。

## v3.9.12 (2026-12-10)
- 內建跑軸記錄（coco-ww v2.0.0）：感知 HUD 的切人時機診斷、A/B 跑軸對比、影院式回放（倍速、慢放、事件跳轉、每輪條）與可調錄製畫質。
- 舊版（0.4 之前）記錄仍可讀取。

## v3.9.11 (2026-12-07)
- 同步上游 v3.8.18 → v3.8.21，內建 ok-script 升級到 3.0.19。
- 修正重新鎖定敵人未等待生效、技能冷卻 OCR 跨欄位錯位、月卡門檻、活動進度超過 100、死亡後重進、標題畫面帳號面板等問題。

## v3.9.10 (2026-11-28)
- 補齊托盤通知設定區的 12 條文案（5 個語系），中文介面不再顯示英文。

## v3.9.9 (2026-11-28)
- 修正 .gitignore 吞掉 16 個內建 ok-script 檔案的問題。v3.9.6~v3.9.8 的全新安裝無法啟動，v3.9.6 加入的 WebRTC 雲端遊戲擷取實際未生效。

## v3.9.8 (2026-11-28)
- 拉海洛方塊支援雲端遊戲：透過 CDP 操作，不再需要 PC 視窗，也不要求遊戲在前景。

## v3.9.7 (2026-11-28)
- 新增托盤通知：任務開始、完成、中斷時彈出氣泡，可在「托盤通知」中依事件個別開關。
- 修正邀約出行無限迴圈：好感度已滿但按鈕仍留在畫面上時，視為「已鎖定」並跳過。

## v3.9.6 (2026-11-28)
- 內建 ok-script 升級到 3.0.15b2，啟用 WebRTC 雲端遊戲擷取：瀏覽器最小化也能正常辨識。

## v3.9.5 (2026-11-28)
- 同步上游 v3.8.13 → v3.8.18：角色與任務修正、12 個聲骸盒範本、子工作階段與瀏覽器擷取設定。

## v3.9.4 (2026-11-23)
- 同步上游 v3.8.5 → v3.8.13：新增修行與 GalGame 任務，修正每日、聲骸與拉海洛方塊相關問題。

## v3.9.3 (2026-11-20)
- 合併上游 v3.8.5：新增拉海洛方塊任務，地圖圖示重疊時嘗試多個路徑點，補齊六語系日誌與文案。

## v3.9.2 (2026-11-18)
- 恢復角色程式碼介面的中文文案（113 條）並重新編譯語系檔。

## v3.9.1 (2026-11-18)
- 移除未發佈的 ok-script==3.0.6 固定版本，修正 pip 安裝失敗導致啟動器回復到 v3.8.3 的問題。

## v3.8.26 (2026-12-11)
- 更新 ok-script 至 3.0.26。關閉 ok-ww 時只會登出由 ok-ww 自己啟動的 Windows 子工作階段，不再結束與 OK-Manager 共用的子工作階段及其中執行的遊戲。放不下的分頁標籤文字（如英文介面的任務篩選標籤）改為以省略號截斷，滑鼠停留時顯示完整名稱，不再被切掉。
- README 與文件：推薦使用 OK-Manager 下載和管理 ok-ww，並展示目前介面的動態示範。

## v3.8.25 (2026-12-10)
- 更新 ok-script 至 3.0.24。在 RDP 遠端桌面工作階段中略過顯示卡驅動程式後處理檢查並改為非同步執行，同時修復切換視窗類別時 WGC 擷取回退的競態問題。
- 每日任務：重新登入後若角色仍位於副本內，先離開副本再開啟日常介面，避免從副本內啟動每日任務失敗。
- 技能冷卻時間 OCR：當冷卻數字偏暗無法辨識時自動回退至暗色文字門檻重新辨識，並修復暗色回退時跨欄位誤辨識的問題。

## v3.8.24 (2026-12-09)
- 3.8 GalGame：點擊進入旅程後等待確認離開活動首頁，未離開時最多重試 3 次，避免單次點擊未生效時反覆重進獎勵頁並誤報返回活動首頁。
- 4C 聲骸刷取：在副本內刷取芬萊克時略過大世界最近首領傳送分支，正常執行副本連續重開流程。
- 培養目標（刷共鳴者材料）：當技能升級材料列已滿足目標而未顯示於列表中，或數量已滿足時略過，不再因缺少該列或未辨識週本次數而中斷。
- 聲骸 YOLO 辨識：關閉 `use_openvino` 且未安裝 `onnxruntime` 時自動回退至 OpenVINO 並記錄警告，同時修正 `OnnxYolo8Detect` 的 DirectML 工作階段設定與 float32 前處理。

## v3.8.21 (2026-12-07)
- 更新 ok-script 至 3.0.19。匯出的日誌現在限制在最近 1 天且不超過 20 MB，並將日誌輸出移出呼叫執行緒。
- 修復重新鎖定敵人時未等待鎖定生效就以舊影格判定的問題，避免反覆鎖定/解除鎖定以及觸發月卡檢查遞迴。
- 修復技能冷卻時間 OCR 文字跨越共鳴技能、聲骸與共鳴解放欄位邊界時發生錯位歸屬的問題。

## v3.8.20 (2026-12-04)
- 更新 ok-script 至 3.0.18。Windows 子工作階段支援免密碼登入、改用 Pynput 輸入，並將遊戲視窗保持在最前。
- 改善任務說明彈窗的版面配置、長文字捲動，以及依主題調整的富文字與連結顯示。

## v3.8.19 (2026-12-01)
- 在大世界刷聲骸時，隊伍復活後會繼續刷取。自動對話會略過復活提示，讓刷取任務處理復活。
- 每日一條龍可以辨識超過 100 的活躍度。選擇「培養目標」時，如果應用程式語言不是簡體中文，會改刷無音區。
- 多帳號設定可以從遊戲標題畫面開啟帳號面板。
- 修正遊戲郵件畫面被誤判為月卡彈窗的問題。
- 更新 ok-script 至 3.0.17。修正浮動視窗偶爾不顯示的問題，防止巢狀啟動 Windows 子工作階段，並在整個執行期間維持 `--resize` 指定的視窗大小。

## v3.8.18 (2026-11-27)
- 每日任務：新增可選設定「使用聲骸箱子獲取每日聲骸」（預設關閉），在每日活躍度仍未滿 100 時從背包使用 1 個聲骸箱子並領取每日獎勵（支援簡體中文、繁體中文和英文遊戲介面）。
- 自動戰鬥：修正莉莉夢鄉狀態交棒卡頓、脫戰切回睡眠中莉莉的問題，支援雙形態重擊與重按恢復，並修正切人途中協奏誤判與陳舊戰鬥偵測邊界問題。
- 「3.8 拉海洛方块·逆转」：對 4 托盤關卡的落子搜尋加入狀態裁剪與 3 秒時間上限，避免計算落子時長時間卡死。

## v3.8.17 (2026-11-27)
- 子工作階段：修正遊戲畫面遮擋彈窗和提示的問題，重新連線更穩定，視窗在背景時遊戲會靜音（ok-script 3.0.15b2）。

## v3.8.16 (2026-11-26)
- 新增選項：在 Windows 子工作階段中執行 PC 版遊戲，任務執行時不會再佔用你自己的滑鼠和鍵盤（ok-script 3.0.15b1，測試版）。
- 安裝程式和可攜式壓縮檔體積更小。

## v3.8.15 (2026-11-25)
- 修正繁體中文介面下 OCR 重複報錯的問題，並恢復辨識文字轉簡體的功能。
- 排程任務在遊戲登入逾時後會結束，復活恢復時也會給信標傳送留出更多時間。
- 刷取副本時，如果重新挑戰後未出現下一輪的開始提示，可以從索拉指南重新進入副本。
- 自動戰鬥能更準確地讀取協奏能量，減少技能未能施放時的等待和輔助角色之間的切換。修正了穗穗施放共鳴技能後多切換一次的問題。
- 自動戰鬥選擇切換角色時會考慮莉莉的睡眠持續時間，OCR 辨識快捷鍵時也會保留自訂滑鼠按鍵。

## v3.8.14 (2026-11-24)

- 網頁雲遊戲：改為直接讀取遊戲影片串流畫面，不再擷取瀏覽器視窗，瀏覽器最小化時也能正常截圖（ok-script 3.0.13）。
- 網頁雲遊戲：瀏覽器啟動失敗後再次啟動無需重新啟動 ok-ww（ok-script 3.0.12）。
- 任務出錯停止時，即使錯誤發生在等待之後也會儲存截圖，並儲存到 `screenshots/error/`，檔名形如 `error_DailyTask_CannotFindException`（ok-script 3.0.11）。
- 「3.8 拉海洛方块·逆转」：落點預覽不相符時不再每次都儲存截圖，仍會重試並記錄警告。

## v3.8.13 (2026-11-23)

- 「3.8 拉海洛方块·逆转」：關卡消除的方塊比預測多時（爆破方块、故障方块）不再中斷。
- 「3.8 拉海洛方块·逆转」：會關閉新關卡中蓋住棋盤的機制說明，並能辨識有四個方塊槽的棋盤。
- 「3.8 拉海洛方块·逆转」：棋盤上邊框上下偏移幾個像素時也能正確辨識。

## v3.8.12 (2026-11-22)

- 每日任務重新排在任務清單第一位。
- 命令列說明改為使用任務類別名稱啟動任務（如 `-t DailyTask -e`），不再使用清單序號，並列出常用任務的類別名稱。

## v3.8.11 (2026-11-22)

- 發布下方 v3.8.10 的更新內容（v3.8.10 未正式發布），無其他使用者可見變化。

## v3.8.10 (2026-11-22)

- 新增手動任務「刷共鳴者材料」，按索拉指南的培養目標刷取：先清理聲骸套裝夢魘聚落（不消耗結晶波片），優先刷共鳴者突破材料和技能升級材料（遵守技能升級材料每週 3 次領取限制），再用剩餘結晶波片刷聲骸套裝無音區。僅支援簡體中文遊戲介面和 16:9。
- 「📅 每日任務」的「刷取目標」新增「培養目標」選項，按「刷共鳴者材料」任務的設定刷取。
- 日誌頁新增「匯出日誌」按鈕（ok-script 3.0.10）。

## v3.8.9 (2026-11-20)

- 修正「3.8 GalGame」任務在更多首次引導處卡住的問題，包括「点击【档案存储】」引導、「疲劳」多頁說明彈窗，以及切換日程頁籤時觸發的特別委託引導。

## v3.8.8 (2026-11-20)

- 修正「3.8 GalGame」任務在首次日程休息引導（「执行【休息】类行为后，会【减少】疲劳」）處卡住的問題，並在「档案管理」介面遮擋活動獎勵入口時先將其關閉再重試。

## v3.8.7 (2026-11-20)

- 修正「3.8 GalGame」任務在選單切換動畫期間無法開啟或返回活動獎勵頁的問題。
- 調整每日任務順序：夢魘巢穴改為在消耗波片後執行；若已領取無音區獎勵，會先領取每日獎勵再刷夢魘巢穴。
- 改進無音區刷取：戰鬥尚未結束導致無法領獎時繼續在同一場地戰鬥，並透過文字辨識定位「重新挑戰」按鈕（辨識不到時回退至預設座標）。

## v3.8.6 (2026-11-20)

- 在日常活動中新增簡體中文專用任務「3.8 GalGame」。請從「第二索拉：未名之夢」活動頁啟動，任務會推進學期並領取可用的活動獎勵。

## v3.8.5 (2026-11-20)

- 在日常活動頂部新增 Windows PC 版任務「3.8 拉海洛方块·逆转」，僅支援簡體中文。請先開啟活動關卡清單，並將遊戲視窗保持在前景。任務會嘗試挑戰已解鎖且尚未通關的難度，每次通關後都會返回清單。
- 支援雙托盤和三托盤棋盤，包括有固定灰色角塊的 4500 分關卡。每次放下方塊前都會核對落點預覽。
- 修正傳送點圖示重疊時復活傳送中斷的問題。最近的傳送點無法使用時，任務會嘗試附近的其他傳送點。

## v3.8.5-beta.2 (2026-11-18)

- 維護版本：更新了 GitHub 發布說明產生方式，無其他面向使用者的變更。

## v3.8.4 (2026-11-18)

- 恢復 1080p 網頁雲遊戲支援，優先使用 Edge，並修正 HDR 顯示器上的擷取色彩。
- 改進雲遊戲戰鬥中的目標與血條辨識，支援長動作條及壓縮後的低血量血條。
- 新增雲遊戲斷線彈窗恢復處理（錯誤 1020 和 4012）。

## v3.8.3 (2026-11-15)

- 新增可選的 Pynput 輸入方式，預設仍使用 PostMessage。

## v3.8.2 (2026-11-15)

- 文字辨識升級至 PP-OCRv6 small 模型。

## v3.8.1 (2026-11-14)

- 修復透過命令列（`-t`/`-e`）啟動的任務在遊戲啟動後不執行的問題。
- 下拉選單和任務清單篩選更流暢。

## v3.8.0-beta.1 (2026-11-12)

- 新增Lily的自動戰鬥。
- 新增緋雪新造型辨識。
- 重新挑戰深塔時自動關閉可能出現的角色介紹。
- 依所選介面語言顯示更新說明，缺少翻譯時顯示英語。
- 新增獨立PyAppify更新管理員。

## v3.7.20 (2026-11-11)

- 新增可攜版程式壓縮檔。
- 更新儲存庫僅保留最新30個版本。
- 新增整合多帳號介面中的分別設定選項。
- 修正贊妮的自動戰鬥的問題。
- 修正編隊介面開始挑戰的問題。
- 可攜版發佈不再包含安裝程式或程式碼簽章。

## v3.7.20-beta.8 (2026-11-11)

- 可攜版發佈不再包含安裝程式或程式碼簽章。

## v3.7.20-beta.7 (2026-11-11)

- 國服可攜版壓縮檔支援透過MirrorChyan分發。

## v3.7.20-beta.6 (2026-11-11)

- 新增整合多帳號介面中的分別設定選項。
- 修正贊妮的自動戰鬥的問題。
- 修正編隊介面開始挑戰的問題。

## v3.7.20-beta.5 (2026-11-10)

- 更新儲存庫僅保留最新30個版本。

## v3.7.20-beta.4 (2026-11-10)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.20-beta.3 (2026-11-10)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.20-beta.2 (2026-11-10)

- 新增可攜版程式壓縮檔。

## v3.7.20-beta.1 (2026-11-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.19 (2026-11-05)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.18 (2026-11-04)

- 僅在遊戲結束後檢查程式更新。

## v3.7.17 (2026-11-04)

- 移除舊版多帳號設定頁。
- 移除贊助連結。

## v3.7.16 (2026-11-04)

- 移除介面中的下載與社群連結。
- 更新原始碼安裝說明。

## v3.7.15 (2026-11-04)

- 移除舊版角色程式碼頁。

## v3.7.14 (2026-11-04)

- 最佳化角色自動戰鬥。
- 最佳化角色辨識。
- 修正自動拾取時避免心鑰互動的問題。
- 更新下載連結。
- 新增含任務群組與主題遊戲圖示的Qt介面。
- 更新跳過劇情圖示。

## v3.7.14-beta.7 (2026-11-03)

- 更新跳過劇情圖示。

## v3.7.14-beta.6 (2026-11-03)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.14-beta.5 (2026-11-03)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.14-beta.4 (2026-11-03)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.14-beta.3 (2026-11-03)

- 新增含任務群組與主題遊戲圖示的Qt介面。

## v3.7.14-beta.2 (2026-11-01)

- 更新下載連結。

## v3.7.14-beta.1 (2026-11-01)

- 最佳化角色自動戰鬥。
- 最佳化角色辨識。
- 修正自動拾取時避免心鑰互動的問題。

## v3.7.13 (2026-10-30)

- 新增無音消除前置完成後自動挑戰終局衝分。
- 修正開始提示消失後的深塔戰鬥偵測的問題。

## v3.7.13-beta.1 (2026-10-29)

- 修正開始提示消失後的深塔戰鬥偵測的問題。

## v3.7.12 (2026-10-28)

- 新增無音消除自動化。
- 修正寬螢幕穗穗介面辨識的問題。
- 修正重新啟動單次戰鬥任務前重設狀態的問題。
- 修正自動拾取時避免心鑰互動的問題。
- 新增匯入後檢視隊伍說明。
- 新增辨識並匯出目前隊伍。
- 最佳化洛可可的自動戰鬥。

## v3.7.12-beta.2 (2026-10-28)

- 修正重新啟動單次戰鬥任務前重設狀態的問題。
- 修正自動拾取時避免心鑰互動的問題。
- 新增匯入後檢視隊伍說明。
- 新增辨識並匯出目前隊伍。
- 最佳化洛可可的自動戰鬥。

## v3.7.12-beta.1 (2026-10-27)

- 新增無音消除自動化。
- 修正寬螢幕穗穗介面辨識的問題。

## v3.7.11 (2026-10-25)

- 新增自動辨識遊戲資源品質。
- 修正雙治療隊伍中主輸出角色上場的問題。
- 新增每個帳號分別設定任務。
- 新增凌陽、秋水、燈燈、秧秧的自動戰鬥。
- 修正帶色跳過圖示與寬螢幕任務確認的問題。

## v3.7.11-beta.3 (2026-10-25)

- 修正帶色跳過圖示與寬螢幕任務確認的問題。

## v3.7.11-beta.2 (2026-10-24)

- 新增每個帳號分別設定任務。
- 新增凌陽、秋水、燈燈、秧秧的自動戰鬥。

## v3.7.11-beta.1 (2026-10-23)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.10 (2026-10-23)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.9 (2026-10-23)

- 修正工坊存取錯誤與失效下載連結的問題。

## v3.7.8 (2026-10-23)

- 更新自訂隊伍工坊。

## v3.7.7 (2026-10-22)

- 新增鎖瞑的自動戰鬥。

## v3.7.6 (2026-10-21)

- 新增HDR與Auto HDR擷取方式。
- 最佳化依卦象欄結束卜靈強化重擊。
- 修正停用或重新啟動後重設自動戰鬥狀態的問題。
- 更新角色與任務名稱翻譯。
- 最佳化治療角色站場時間與切人優先順序。
- 新增捲動檢視較長的隊伍說明。

## v3.7.5 (2026-10-08)

- 最佳化移動拾取聲骸前校正鏡頭朝向。
- 修正雙輔助隊伍中愛彌斯無變奏上場的問題。
- 修正莫寧飛行狀態被誤判為擊飛的問題。
- 最佳化戰鬥索敵、冷卻檢查與切人。
- 最佳化心的自動戰鬥。

## v3.7.4 (2026-10-05)

- 修正4費首領聲骸刷取的問題。
- 新增雷主自動戰鬥。
- 修正日常後刷取聲骸的每小時統計的問題。

## v3.7.3 (2026-10-03)

- 更新批次強化聲骸。
- 修正角色死亡後恢復刷取的問題。
- 新增直接傳送到特異夢魘首領。
- 修正夢魘聚落刷取的問題。

## v3.7.2 (2026-10-03)

- 維護版本，未記錄額外的使用者可見變更。

## v3.7.1 (2026-10-01)

- 更新設定的遊戲啟動參數。
- 更新無音區刷取。
- 新增心的自動戰鬥。

## v3.7.0 (2026-10-01)

- 更新遊戲3.7相容性。
- 修正多帳號登入與切換的問題。
- 修正夏空的自動戰鬥的問題。
- 新增匯入與內建隊伍程式碼切換。
- 修正對話確認按鈕辨識的問題。
- 新增工坊隊伍瀏覽、搜尋與匯入。
- 修正所有帳號完成日常後的結果狀態的問題。

## v3.6.9-beta.1 (2026-09-25)

- 修正對話確認按鈕辨識的問題。
- 新增工坊隊伍瀏覽、搜尋與匯入。
- 修正所有帳號完成日常後的結果狀態的問題。

## v3.6.8 (2026-09-11)

- 新增景燃的自動戰鬥。
- 更新贊妮、菲比、漂泊者的自動戰鬥。

## v3.6.7 (2026-09-06)

- 最佳化露西、蕾貝卡、莫寧的自動戰鬥。
- 修正索拉指南開啟與導覽的問題。
- 最佳化防止搶占滑鼠。
- 新增凌陽的自動戰鬥。
- 新增角色辨識。
- 最佳化自動登入。

## v3.6.7-beta.2 (2026-09-05)

- 新增凌陽的自動戰鬥。
- 新增角色辨識。

## v3.6.7-beta.1 (2026-08-29)

- 最佳化露西、蕾貝卡、莫寧的自動戰鬥。
- 修正索拉指南開啟與導覽的問題。
- 最佳化防止搶占滑鼠。

## v3.6.6 (2026-08-27)

- 修正工坊隊伍連結處理的問題。

## v3.6.6-beta.1 (2026-08-25)

- 修正工坊隊伍連結處理的問題。

## v3.6.5 (2026-08-24)

- 修正索拉指南開啟與導覽的問題。
- 最佳化清霄、贊妮、菲比、漂泊者的自動戰鬥。

## v3.6.4 (2026-08-21)

- 維護版本，未記錄額外的使用者可見變更。

## v3.6.3 (2026-08-21)

- 維護版本，未記錄額外的使用者可見變更。

## v3.6.2 (2026-08-20)

- 維護版本，未記錄額外的使用者可見變更。

## v3.6.1 (2026-08-20)

- 維護版本，未記錄額外的使用者可見變更。

## v3.6.0 (2026-08-20)

- 更新遊戲3.6相容性。
- 新增清霄的自動戰鬥。
- 最佳化自訂隊伍管理。
- 新增刪除自訂隊伍。
- 修正自訂隊伍資料夾無法讀取的問題。
- 修正風主形態初始化的問題。
- 更新批次合成聲骸。
- 最佳化編隊介面開始挑戰。

## v3.5.32 (2026-08-18)

- 新增自訂隊伍工坊。
- 新增未拾取聲骸時重試夢魘聚落。
- 更新下載連結。
- 最佳化自訂隊伍管理。
- 修正缺少DLL導致的啟動失敗的問題。

## v3.5.32-beta.2 (2026-08-18)

- 最佳化自訂隊伍管理。

## v3.5.32-beta.1 (2026-08-18)

- 新增自訂隊伍工坊。
- 新增未拾取聲骸時重試夢魘聚落。
- 更新下載連結。

## v3.5.31 (2026-08-17)

- 更新啟動器。
- 修正程式啟動的問題。

## v3.5.30 (2026-08-17)

- 最佳化程式介面。

## v3.5.29 (2026-08-17)

- 不再透過舊版啟動器檢查更新。

## v3.5.28 (2026-08-17)

- 新增90級週本首領選擇。
- 最佳化贊妮、菲比、漂泊者的自動戰鬥。
- 新增多解析度聲骸強化。
- 新增21:9寬螢幕聲骸合成。
- 修正愛彌斯等待治療角色變奏時卡住的問題。
- 新增預設啟用自訂任務。
- 更新下載連結。
- 更新原始碼安裝說明。
- 最佳化贊妮、菲比的自動戰鬥。
- 最佳化可攜版下載大小。
- 新增啟動器中的官網連結。

## v3.5.28-beta.9 (2026-08-16)

- 新增啟動器中的官網連結。

## v3.5.28-beta.8 (2026-08-16)

- 最佳化可攜版下載大小。

## v3.5.28-beta.7 (2026-08-16)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.28-beta.6 (2026-08-16)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.28-beta.5 (2026-08-10)

- 最佳化贊妮、菲比的自動戰鬥。

## v3.5.28-beta.4 (2026-08-09)

- 新增預設啟用自訂任務。
- 更新下載連結。
- 更新原始碼安裝說明。

## v3.5.28-beta.3 (2026-08-08)

- 修正愛彌斯等待治療角色變奏時卡住的問題。

## v3.5.28-beta.2 (2026-08-08)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.28-beta.1 (2026-08-08)

- 新增90級週本首領選擇。
- 最佳化贊妮、菲比、漂泊者的自動戰鬥。
- 新增多解析度聲骸強化。
- 新增21:9寬螢幕聲骸合成。

## v3.5.27 (2026-08-06)

- 新增寬螢幕樂園自動化。
- 最佳化愛彌斯、達妮婭、千咲的自動戰鬥。
- 最佳化愛彌斯、達妮婭、穗穗的自動戰鬥。
- 新增戰鬥前切換治療角色。

## v3.5.27-beta.5 (2026-08-05)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.27-beta.4 (2026-08-05)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.27-beta.3 (2026-08-05)

- 新增寬螢幕樂園自動化。
- 最佳化愛彌斯、達妮婭、千咲的自動戰鬥。
- 最佳化愛彌斯、達妮婭、穗穗的自動戰鬥。
- 新增戰鬥前切換治療角色。

## v3.5.26-beta.1 (2026-08-04)

- 新增寬螢幕樂園自動化。
- 最佳化愛彌斯、達妮婭、千咲的自動戰鬥。

## v3.5.25 (2026-08-03)

- 最佳化穗穗的自動戰鬥。
- 新增21:9寬螢幕適配。
- 最佳化21:9寬螢幕適配。
- 新增21:9寬螢幕登入。
- 修正長按切人導致愛彌斯重擊循環的問題。
- 最佳化秧秧新形態自動戰鬥。
- 最佳化程式介面。

## v3.5.25-beta.11 (2026-08-02)

- 最佳化秧秧新形態自動戰鬥。

## v3.5.25-beta.10 (2026-08-02)

- 修正長按切人導致愛彌斯重擊循環的問題。

## v3.5.25-beta.9 (2026-08-02)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.25-beta.8 (2026-08-02)

- 新增21:9寬螢幕登入。

## v3.5.25-beta.7 (2026-08-01)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.25-beta.6 (2026-08-01)

- 最佳化21:9寬螢幕適配。

## v3.5.25-beta.5 (2026-07-31)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.25-beta.4 (2026-07-31)

- 最佳化穗穗的自動戰鬥。
- 新增21:9寬螢幕適配。

## v3.5.24-beta.3 (2026-07-31)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.24-beta.2 (2026-07-31)

- 新增21:9寬螢幕適配。

## v3.5.24-beta.1 (2026-07-30)

- 最佳化穗穗的自動戰鬥。

## v3.5.23 (2026-07-30)

- 最佳化穗穗的自動戰鬥。
- 最佳化秧秧新形態自動戰鬥。

## v3.5.22 (2026-07-30)

- 修正無音區刷取的問題。

## v3.5.21 (2026-07-30)

- 修正秧秧新形態自動戰鬥的問題。
- 新增穗穗的自動戰鬥。
- 最佳化穗穗的自動戰鬥。
- 最佳化夢魘巢穴刷取。

## v3.5.20 (2026-07-29)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.19 (2026-07-27)

- 修正彈窗阻止進入挑戰的問題。
- 新增日常任務設定錯誤提示。
- 修正每週樂園任務的問題。
- 移除舊版自動肉鴿任務。

## v3.5.19-beta.1 (2026-07-26)

- 修正彈窗阻止進入挑戰的問題。
- 新增日常任務設定錯誤提示。

## v3.5.18 (2026-07-26)

- 更新啟動器。
- 最佳化日常任務執行。

## v3.5.17 (2026-07-25)

- 維護版本，未記錄額外的使用者可見變更。

## v3.5.16 (2026-07-25)

- 新增首次執行程式時啟動遊戲。

## v3.5.15 (2026-07-25)

- 新增日常完成後繼續刷4費首領。
- 日常任務先刷夢魘巢穴，再消耗體力。
- 修正夢魘巢穴刷取的問題。

## v3.5.15-beta.2 (2026-07-24)

- 日常任務先刷夢魘巢穴，再消耗體力。

## v3.5.15-beta.1 (2026-07-24)

- 新增日常完成後繼續刷4費首領。

## v3.5.14 (2026-07-24)

- 新增超過1000個棄置聲骸時自動合成。

## v3.5.13 (2026-07-24)

- 修正啟動器中的程式圖示的問題。

## v3.5.12 (2026-07-23)

- 新增啟動器中的程式圖示。

## v3.5.11 (2026-07-23)

- 最佳化達到日常聲骸目標後退出夢魘副本。
- 修正菲比、贊妮的自動戰鬥的問題。
- 更新角色形態與變體名稱。
- 修正劇情與任務跳過的問題。
- 修正體力不足240時執行日常的問題。
- 最佳化程式介面。
- 修正角色形態與變體名稱的問題。
- 最佳化每週樂園任務。

## v3.5.11-beta.3 (2026-07-22)

- 最佳化達到日常聲骸目標後退出夢魘副本。
- 修正菲比、贊妮的自動戰鬥的問題。
- 更新角色形態與變體名稱。
- 修正劇情與任務跳過的問題。
- 修正體力不足240時執行日常的問題。
- 最佳化程式介面。

## v3.5.10-beta.2 (2026-07-22)

- 修正劇情與任務跳過的問題。
- 修正體力不足240時執行日常的問題。

## v3.5.10-beta.1 (2026-07-20)

- 最佳化達到日常聲骸目標後退出夢魘副本。
- 修正菲比、贊妮的自動戰鬥的問題。
- 更新角色形態與變體名稱。

## v3.5.9 (2026-07-18)

- 最佳化贊妮、菲比、守岸人的自動戰鬥。

## v3.5.8 (2026-07-17)

- 最佳化直接傳送到指定4費首領。
- 最佳化夢魘巢穴刷取。

## v3.5.7 (2026-07-14)

- 修正夢魘巢穴刷取的問題。

## v3.5.6 (2026-07-14)

- 更新夢魘巢穴刷取。
- 更新夢魘聚落刷取。

## v3.5.5 (2026-07-12)

- 最佳化編隊介面開始挑戰。

## v3.5.4 (2026-07-12)

- 新增遊戲3.5新增角色造型辨識。

## v3.5.3 (2026-07-12)

- 新增已簽章的Windows程式。

## v3.5.2 (2026-07-11)

- 最佳化索拉指南開啟與導覽。
- 最佳化編隊介面開始挑戰。
- 修正角色辨識的問題。

## v3.5.1 (2026-07-11)

- 更新夢魘巢穴刷取。
- 更新角色與任務名稱翻譯。
- 最佳化自動登入。

## v3.5.0 (2026-07-10)

- 新增秧秧新形態自動戰鬥。
- 更新無音區刷取。
- 修正使用備用體力的問題。
- 最佳化樂園挑戰失敗後返回。
- 最佳化角色切換。

## v3.4.18-beta.1 (2026-07-07)

- 最佳化樂園挑戰失敗後返回。
- 最佳化角色切換。

## v3.4.17 (2026-07-01)

- 最佳化緋雪、洛瑟菈、維里奈、露西、蕾貝卡的自動戰鬥。
- 修正贊妮、菲比的自動戰鬥的問題。
- 修正每週樂園任務的問題。

## v3.4.16 (2026-06-30)

- 最佳化日常任務導覽。
- 最佳化每週樂園任務。

## v3.4.15 (2026-06-28)

- 修正多帳號登入與切換的問題。
- 最佳化緋雪、洛瑟菈的自動戰鬥。

## v3.4.14 (2026-06-26)

- 修正蕾貝卡的自動戰鬥的問題。
- 最佳化維里奈的自動戰鬥。

## v3.4.13 (2026-06-25)

- 修正攀牆時錯誤進入戰鬥的問題。
- 最佳化每週樂園任務。

## v3.4.12 (2026-06-25)

- 修正琳奈的自動戰鬥的問題。
- 最佳化緋雪、洛瑟菈的自動戰鬥。
- 修正樂園獎勵選擇的問題。

## v3.4.11 (2026-06-24)

- 最佳化每週樂園任務。
- 最佳化復活傳送前開啟地圖。
- 最佳化琳奈、卜靈的自動戰鬥。
- 更新角色與任務名稱翻譯。

## v3.4.10 (2026-06-22)

- 新增蕾貝卡的自動戰鬥。
- 最佳化露西、洛瑟菈的自動戰鬥。
- 修正角色工具快捷鍵設定的問題。

## v3.4.10-beta.1 (2026-06-21)

- 新增蕾貝卡的自動戰鬥。
- 最佳化露西、洛瑟菈的自動戰鬥。

## v3.4.9 (2026-06-21)

- 修正戰鬥狀態偵測的問題。
- 更新角色與任務名稱翻譯。

## v3.4.8 (2026-06-19)

- 最佳化洛瑟菈的自動戰鬥。
- 最佳化角色切換。
- 最佳化洛瑟菈、緋雪的自動戰鬥。
- 新增自訂索拉指南快捷鍵。
- 修正夢魘巢穴刷取的問題。
- 修正每週樂園任務的問題。
- 修正復活傳送前開啟地圖的問題。
- 新增露西的自動戰鬥。
- 最佳化角色自動戰鬥。
- 修正角色辨識的問題。

## v3.4.8-beta.4 (2026-06-18)

- 修正每週樂園任務的問題。
- 修正復活傳送前開啟地圖的問題。

## v3.4.8-beta.3 (2026-06-18)

- 新增自訂索拉指南快捷鍵。
- 修正夢魘巢穴刷取的問題。

## v3.4.8-beta.2 (2026-06-18)

- 最佳化角色切換。
- 最佳化洛瑟菈、緋雪的自動戰鬥。

## v3.4.8-beta.1 (2026-06-18)

- 最佳化洛瑟菈的自動戰鬥。

## v3.4.7 (2026-06-16)

- 修正無音區刷取的問題。
- 修正日常任務執行的問題。
- 新增洛瑟菈的自動戰鬥。
- 修正角色死亡後恢復刷取的問題。
- 修正索拉指南開啟與導覽的問題。
- 新增每週樂園任務。
- 更新遊戲內飛訊跳過。
- 新增記住角色程式碼模式選擇。
- 最佳化愛彌斯、緋雪的自動戰鬥。
- 最佳化弗洛洛、守岸人的自動戰鬥。
- 新增洛瑟菈的自動戰鬥。
- 最佳化維里奈、卡提希婭、琳奈的自動戰鬥。
- 新增日常完成後繼續消耗剩餘體力。

## v3.4.7-beta.9 (2026-06-16)

- 新增日常完成後繼續消耗剩餘體力。

## v3.4.7-beta.8 (2026-06-16)

- 新增洛瑟菈的自動戰鬥。
- 最佳化維里奈、卡提希婭、琳奈的自動戰鬥。

## v3.4.7-beta.7 (2026-06-15)

- 新增每週樂園任務。
- 最佳化弗洛洛、守岸人的自動戰鬥。

## v3.4.7-beta.6 (2026-06-15)

- 更新遊戲內飛訊跳過。
- 新增記住角色程式碼模式選擇。
- 最佳化愛彌斯、緋雪的自動戰鬥。

## v3.4.7-beta.5 (2026-06-14)

- 最佳化每週樂園任務。

## v3.4.7-beta.4 (2026-06-14)

- 新增每週樂園任務。

## v3.4.7-beta.3 (2026-06-14)

- 修正索拉指南開啟與導覽的問題。

## v3.4.7-beta.2 (2026-06-14)

- 新增洛瑟菈的自動戰鬥。
- 修正角色死亡後恢復刷取的問題。

## v3.4.7-beta.1 (2026-06-12)

- 修正無音區刷取的問題。
- 修正日常任務執行的問題。

## v3.4.6 (2026-06-11)

- 程式啟動後自動關閉啟動器。

## v3.4.5-beta.2 (2026-06-11)

- 程式啟動後自動關閉啟動器。

## v3.4.5-beta.1 (2026-06-11)

- 程式啟動後自動關閉啟動器。

## v3.4.4 (2026-06-10)

- 維護版本，未記錄額外的使用者可見變更。

## v3.4.3 (2026-06-10)

- 修正日常任務執行的問題。

## v3.4.2 (2026-06-09)

- 修正日常活躍獎勵領取的問題。

## v3.4.1 (2026-06-09)

- 修正日常任務執行的問題。
- 修正副本傳送的問題。
- 更新索拉指南開啟與導覽。

## v3.4.0 (2026-06-09)

- 更新遊戲3.4相容性。
- 更新索拉指南開啟與導覽。
- 修正國際服登入視窗的問題。

## v3.3.81-beta.1 (2026-06-06)

- 修正國際服登入視窗的問題。

## v3.3.80 (2026-06-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.79 (2026-06-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.78 (2026-06-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.77 (2026-06-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.76 (2026-06-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.75 (2026-06-06)

- 修正國際服登入視窗的問題。
- 修正日常任務執行的問題。
- 更新啟動器。
- 最佳化自訂角色程式碼編輯頁。
- 最佳化角色與任務名稱翻譯。
- 修正雙倍獎勵活動期間的傳送的問題。
- 修正缺少PATH環境變數時的啟動的問題。

## v3.3.75-beta.6 (2026-06-05)

- 修正缺少PATH環境變數時的啟動的問題。

## v3.3.75-beta.5 (2026-06-05)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.75-beta.4 (2026-06-05)

- 最佳化自訂角色程式碼編輯頁。
- 最佳化角色與任務名稱翻譯。
- 修正雙倍獎勵活動期間的傳送的問題。

## v3.3.75-beta.3 (2026-06-05)

- 更新啟動器。

## v3.3.75-beta.2 (2026-06-05)

- 修正日常任務執行的問題。

## v3.3.75-beta.1 (2026-06-05)

- 修正國際服登入視窗的問題。

## v3.3.74 (2026-06-05)

- 更新已簽章的Windows程式。

## v3.3.73 (2026-06-04)

- 新增已簽章的Windows程式。

## v3.3.72 (2026-06-03)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.71 (2026-06-03)

- 新增自訂角色程式碼編輯頁。

## v3.3.70 (2026-06-03)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.69 (2026-06-01)

- 最佳化千咲的自動戰鬥。
- 最佳化程式介面。

## v3.3.68 (2026-06-01)

- 修正半自動肉鴿任務的問題。

## v3.3.67 (2026-06-01)

- 修正自動登入的問題。
- 最佳化日常任務執行。

## v3.3.66 (2026-05-31)

- 修正月卡獎勵處理的問題。
- 修正自動登入的問題。

## v3.3.65 (2026-05-30)

- 修正緋雪的自動戰鬥的問題。
- 最佳化4費首領聲骸刷取。

## v3.3.64 (2026-05-30)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.63 (2026-05-30)

- 更新啟動器。

## v3.3.62 (2026-05-30)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.61 (2026-05-30)

- 新增更新日誌顯示。

## v3.3.60 (2026-05-30)

- 修正日常任務導覽的問題。
- 最佳化尤諾的自動戰鬥。
- 修正日常完成後結束的問題。

## v3.3.59 (2026-05-28)

- 最佳化琳奈的自動戰鬥。

## v3.3.58 (2026-05-28)

- 修正弗洛洛的自動戰鬥的問題。

## v3.3.57 (2026-05-28)

- 修正角色切換的問題。
- 最佳化戰鬥索敵、冷卻檢查與切人。

## v3.3.56 (2026-05-26)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.55 (2026-05-26)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.54 (2026-05-26)

- 最佳化弗洛洛的自動戰鬥。

## v3.3.53 (2026-05-26)

- 修正程式啟動的問題。

## v3.3.52 (2026-05-26)

- 新增在設定中隱藏遊戲UID。

## v3.3.51 (2026-05-25)

- 更新NVIDIA顯示卡設定提示。
- 修正夢魘巢穴刷取的問題。

## v3.3.50 (2026-05-24)

- 更新NVIDIA顯示卡設定提示。
- 最佳化角色自動戰鬥。

## v3.3.49 (2026-05-24)

- 最佳化角色自動戰鬥。
- 修正無銘探索者刷取的問題。

## v3.3.48 (2026-05-24)

- 新增直接傳送到指定4費首領。
- 新增日常任務分組選項。
- 最佳化副本傳送。
- 最佳化愛彌斯的自動戰鬥。
- 最佳化愛彌斯、達妮婭、千咲的自動戰鬥。

## v3.3.47-beta.1 (2026-05-23)

- 新增直接傳送到指定4費首領。
- 新增日常任務分組選項。
- 最佳化副本傳送。
- 最佳化愛彌斯的自動戰鬥。

## v3.3.46 (2026-05-22)

- 修正角色自動戰鬥的問題。

## v3.3.45 (2026-05-22)

- 最佳化角色自動戰鬥。
- 新增角色死亡後恢復刷取。

## v3.3.44 (2026-05-22)

- 修正角色自動戰鬥的問題。

## v3.3.43 (2026-05-21)

- 修正角色自動戰鬥的問題。

## v3.3.42 (2026-05-21)

- 更新角色切換。

## v3.3.41 (2026-05-21)

- 新增達妮婭的自動戰鬥。

## v3.3.40 (2026-05-21)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.39 (2026-05-21)

- 修正暫停後繼續任務與匯出日誌的問題。

## v3.3.38 (2026-05-20)

- 最佳化多帳號日常任務。
- 最佳化批次強化聲骸。

## v3.3.37 (2026-05-20)

- 新增多帳號登入與切換。
- 最佳化介面導覽與顯示卡濾鏡提示。

## v3.3.36 (2026-05-18)

- 最佳化多帳號日常任務。

## v3.3.35 (2026-05-18)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.34 (2026-05-18)

- 修正批次強化聲骸的問題。

## v3.3.33 (2026-05-17)

- 修正防止搶占滑鼠的問題。

## v3.3.32 (2026-05-17)

- 修正多帳號登入與切換的問題。

## v3.3.31 (2026-05-17)

- 修正辨識範本缺失的問題。

## v3.3.30 (2026-05-17)

- 最佳化多帳號日常任務。

## v3.3.29 (2026-05-17)

- 修正多帳號日常任務的問題。
- 更新遊戲內飛訊跳過。

## v3.3.28 (2026-05-16)

- 修正多帳號日常任務的問題。

## v3.3.27 (2026-05-15)

- 最佳化索拉指南開啟與導覽。

## v3.3.26 (2026-05-14)

- 修正使用備用體力的問題。
- 更新雙倍獎勵活動期間的傳送。

## v3.3.25 (2026-05-13)

- 修正角色死亡後恢復刷取的問題。
- 最佳化菲比、洛可可的自動戰鬥。

## v3.3.23 (2026-05-09)

- 修正無銘探索者刷取的問題。

## v3.3.22 (2026-05-09)

- 修正使用備用體力的問題。

## v3.3.21 (2026-05-08)

- 新增聲骸強化成功後暫停。
- 新增首領戰鬥後切換治療角色。

## v3.3.20 (2026-05-08)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.19 (2026-05-08)

- 最佳化卡提希婭的自動戰鬥。

## v3.3.18 (2026-05-07)

- 最佳化多帳號日常任務。
- 最佳化莫寧、緋雪、西格莉卡的自動戰鬥。
- 更新下載連結。

## v3.3.17 (2026-05-06)

- 修正夢魘巢穴刷取的問題。

## v3.3.16 (2026-05-06)

- 修正日常任務執行的問題。
- 修正副本傳送的問題。

## v3.3.15 (2026-05-06)

- 新增莫寧新造型辨識。

## v3.3.14 (2026-05-04)

- 修正角色重擊的問題。

## v3.3.13 (2026-05-04)

- 最佳化緋雪的自動戰鬥。

## v3.3.12 (2026-05-04)

- 新增緋雪的自動戰鬥。
- 新增GPU文字辨識的顯示卡驅動檢查。

## v3.3.11 (2026-05-03)

- 修正戰鬥後切人拾取聲骸的問題。

## v3.3.10 (2026-05-03)

- 更新夢魘巢穴刷取。

## v3.3.9 (2026-05-03)

- 更新批次強化聲骸。

## v3.3.8 (2026-05-03)

- 修正文字辨識的問題。

## v3.3.7 (2026-05-03)

- 更新劇情與任務跳過。
- 修正月卡獎勵處理的問題。

## v3.3.6 (2026-05-02)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.5 (2026-05-02)

- 修正批次合成聲骸的問題。

## v3.3.4 (2026-05-02)

- 修正多帳號登入與切換的問題。

## v3.3.3 (2026-04-30)

- 修正角色重擊的問題。

## v3.3.2 (2026-04-30)

- 維護版本，未記錄額外的使用者可見變更。

## v3.3.1 (2026-04-30)

- 更新遊戲3.3相容性。

## v3.2.12 (2026-04-25)

- 更新下載連結。

## v3.2.11 (2026-04-23)

- 最佳化NPU文字辨識。

## v3.2.10 (2026-04-21)

- 最佳化西格莉卡的自動戰鬥。

## v3.2.9 (2026-04-21)

- 修正多帳號登入與切換的問題。

## v3.2.8 (2026-04-14)

- 最佳化遊戲內飛訊跳過。
- 更新韓語介面翻譯。

## v3.2.7 (2026-04-12)

- 新增NPU驅動程式更新提示。

## v3.2.6 (2026-04-12)

- 維護版本，未記錄額外的使用者可見變更。

## v3.2.5 (2026-04-09)

- 新增遊戲內飛訊跳過。

## v3.2.4 (2026-04-08)

- 修正劇情與任務跳過的問題。

## v3.2.3 (2026-04-08)

- 最佳化批次合成聲骸。
- 新增繁體中文聲骸合成。

## v3.2.2 (2026-04-07)

- 修正觸發任務開關的問題。

## v3.2.1 (2026-04-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.2.0 (2026-04-06)

- 最佳化角色辨識。

## v3.1.94 (2026-04-04)

- 移除雲端遊戲支援。
- 修正副本傳送的問題。
- 最佳化愛彌斯、琳奈、莫寧的自動戰鬥。

## v3.1.93 (2026-04-01)

- 最佳化多帳號登入與切換。
- 最佳化陸·赫斯的自動戰鬥。

## v3.1.92 (2026-03-30)

- 修正西格莉卡的自動戰鬥的問題。

## v3.1.91 (2026-03-30)

- 最佳化遊戲更新後的重新啟動等待。
- 最佳化莫寧的自動戰鬥。

## v3.1.90 (2026-03-26)

- 新增日常完成後結束。
- 新增每個帳號分別設定任務。
- 最佳化自動登入。

## v3.1.89 (2026-03-24)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.88 (2026-03-24)

- 修正自動登入的問題。
- 新增多帳號登入與切換。

## v3.1.87 (2026-03-24)

- 修正戰鬥狀態偵測的問題。
- 最佳化無音區獎勵領取。
- 最佳化戰鬥索敵、冷卻檢查與切人。

## v3.1.86 (2026-03-23)

- 修正角色自動戰鬥的問題。

## v3.1.85 (2026-03-23)

- 新增B站用戶端登入。

## v3.1.84 (2026-03-22)

- 新增國服登入視窗操作。

## v3.1.83 (2026-03-21)

- 修正夢魘巢穴刷取的問題。

## v3.1.82 (2026-03-20)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.81 (2026-03-20)

- 修正無音區刷取的問題。

## v3.1.80 (2026-03-20)

- 新增西格莉卡的自動戰鬥。

## v3.1.79 (2026-03-20)

- 修正無音區刷取的問題。
- 新增排程任務執行。
- 修正日常活躍獎勵領取的問題。

## v3.1.78 (2026-03-18)

- 更新下載連結。

## v3.1.77 (2026-03-18)

- 最佳化奧古斯塔的自動戰鬥。

## v3.1.76 (2026-03-18)

- 新增無銘探索者刷取。
- 最佳化自動登入。
- 最佳化副本傳送。

## v3.1.75 (2026-03-17)

- 修正聲骸屬性辨識與篩選的問題。

## v3.1.74 (2026-03-17)

- 修正聲骸屬性辨識與篩選的問題。

## v3.1.73 (2026-03-17)

- 最佳化批次強化聲骸。
- 修正無音區獎勵領取的問題。
- 修正月卡獎勵處理的問題。

## v3.1.72 (2026-03-16)

- 修正戰鬥後切人拾取聲骸的問題。
- 最佳化劇情與任務跳過。

## v3.1.71 (2026-03-14)

- 修正夢魘巢穴刷取的問題。

## v3.1.70 (2026-03-13)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.69 (2026-03-13)

- 最佳化愛彌斯、琳奈的自動戰鬥。

## v3.1.68 (2026-03-13)

- 最佳化愛彌斯、琳奈的自動戰鬥。

## v3.1.67 (2026-03-13)

- 更新月卡獎勵處理。

## v3.1.66 (2026-03-13)

- 更新月卡獎勵處理。
- 修正遊戲視窗變動時的擷取錯誤的問題。

## v3.1.65 (2026-03-11)

- 最佳化NPU文字辨識。
- 修正批次強化聲骸的問題。

## v3.1.63 (2026-03-10)

- 最佳化NPU文字辨識。

## v3.1.62 (2026-03-09)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.61 (2026-03-09)

- 新增排程任務執行。
- 更新角色與任務名稱翻譯。
- 最佳化維里奈的自動戰鬥。

## v3.1.59 (2026-03-09)

- 新增排程任務執行。

## v3.1.58 (2026-03-09)

- 修正自動選擇Intel Ultra NPU的問題。
- 最佳化千咲的自動戰鬥。

## v3.1.57 (2026-03-07)

- 修正NPU文字辨識的問題。
- 新增千咲的自動戰鬥。

## v3.1.56 (2026-03-06)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.55 (2026-03-06)

- 最佳化自動選擇Intel Ultra NPU。

## v3.1.54 (2026-03-05)

- 新增自動選擇Intel Ultra NPU。

## v3.1.53 (2026-03-03)

- 聲骸強化任務僅在中文介面顯示。

## v3.1.52 (2026-03-03)

- 最佳化索拉指南開啟與導覽。

## v3.1.51 (2026-03-02)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.50 (2026-03-02)

- 修正奧古斯塔的自動戰鬥的問題。

## v3.1.49 (2026-03-02)

- 最佳化戰鬥索敵、冷卻檢查與切人。
- 最佳化愛彌斯的自動戰鬥。

## v3.1.48 (2026-03-02)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.47 (2026-03-02)

- 修正戰鬥索敵、冷卻檢查與切人的問題。
- 修正無音區刷取的問題。

## v3.1.46 (2026-03-01)

- 最佳化戰鬥中的控物檢查。
- 修正守岸人、維里奈的自動戰鬥的問題。

## v3.1.45 (2026-02-28)

- 最佳化守岸人、維里奈的自動戰鬥。

## v3.1.44 (2026-02-28)

- 新增聲骸強化前啟用同步調諧的提示。

## v3.1.43 (2026-02-28)

- 修正日常任務執行的問題。
- 修正4費首領聲骸刷取的問題。

## v3.1.42 (2026-02-28)

- 最佳化日常任務執行。
- 最佳化自動登入。
- 最佳化漂泊者的自動戰鬥。

## v3.1.41 (2026-02-27)

- 最佳化琳奈的自動戰鬥。

## v3.1.40 (2026-02-27)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.39 (2026-02-27)

- 修正日常任務卡在喚取介面的問題。

## v3.1.38 (2026-02-27)

- 修正戰鬥結束後繼續普攻的問題。

## v3.1.37 (2026-02-27)

- 修正雲端遊戲支援的問題。

## v3.1.36 (2026-02-26)

- 最佳化聲骸屬性辨識與篩選。

## v3.1.35 (2026-02-26)

- 最佳化聲骸雙暴屬性檢查。

## v3.1.34 (2026-02-26)

- 修正強化聲骸後停留在背包的問題。

## v3.1.33 (2026-02-26)

- 新增在設定中切換擷取方式。

## v3.1.32 (2026-02-26)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.31 (2026-02-26)

- 新增陸·赫斯的自動戰鬥。

## v3.1.30 (2026-02-26)

- 新增偵錯版程式。

## v3.1.29 (2026-02-25)

- 最佳化畫面擷取。

## v3.1.28 (2026-02-25)

- 修正戰鬥結束後繼續普攻的問題。

## v3.1.27 (2026-02-25)

- 最佳化角色辨識。

## v3.1.26 (2026-02-25)

- 修正啟動逾時的問題。

## v3.1.25 (2026-02-24)

- 修正無音效裝置時啟用背景靜音的啟動流程的問題。

## v3.1.24 (2026-02-24)

- 修正啟動逾時的問題。
- 最佳化劇情與任務跳過。

## v3.1.23 (2026-02-24)

- 修正角色辨識的問題。

## v3.1.22 (2026-02-24)

- 最佳化聲骸雙暴屬性檢查。

## v3.1.21 (2026-02-24)

- 最佳化批次合成聲骸。
- 更新聲骸屬性辨識與篩選。
- 修正戰鬥結束後繼續普攻的問題。
- 修正批次強化聲骸的問題。

## v3.1.20 (2026-02-23)

- 修正戰鬥結束後繼續普攻的問題。

## v3.1.19 (2026-02-19)

- 更新莫寧的自動戰鬥。
- 修正日常任務執行的問題。

## v3.1.18 (2026-02-18)

- 新增雲端遊戲HDR擷取。

## v3.1.17 (2026-02-18)

- 修正雲端遊戲支援的問題。
- 最佳化體力辨識與消耗。

## v3.1.16 (2026-02-18)

- 新增批次修改聲骸主屬性。

## v3.1.15 (2026-02-18)

- 修正強化時保留已鎖定聲骸的問題。

## v3.1.14 (2026-02-18)

- 修正強化時保留已鎖定聲骸的問題。

## v3.1.13 (2026-02-18)

- 修正4費首領聲骸刷取的問題。

## v3.1.12 (2026-02-17)

- 修正批次強化聲骸的問題。
- 最佳化日常任務導覽。

## v3.1.11 (2026-02-16)

- 維護版本，未記錄額外的使用者可見變更。

## v3.1.10 (2026-02-16)

- 最佳化治療角色站場時間與切人優先順序。
- 最佳化愛彌斯的自動戰鬥。

## v3.1.9 (2026-02-16)

- 最佳化愛彌斯的自動戰鬥。
- 最佳化治療角色站場時間與切人優先順序。
- 最佳化4費首領聲骸刷取。

## v3.1.8 (2026-02-15)

- 修正批次合成聲骸的問題。
- 修正愛彌斯的自動戰鬥的問題。

## v3.1.7 (2026-02-15)

- 修正批次強化聲骸的問題。

## v3.1.6 (2026-02-15)

- 最佳化愛彌斯的自動戰鬥。

## v3.1.5 (2026-02-14)

- 最佳化愛彌斯的自動戰鬥。
- 更新莫寧的自動戰鬥。

## v3.1.4 (2026-02-13)

- 最佳化愛彌斯的自動戰鬥。

## v3.1.3 (2026-02-13)

- 最佳化愛彌斯的自動戰鬥。

## v3.1.2 (2026-02-13)

- 最佳化愛彌斯、莫寧的自動戰鬥。

## v3.1.1 (2026-02-12)

- 最佳化批次強化聲骸。

## v3.1.0 (2026-02-12)

- 新增批次強化聲骸。

## v3.0.35 (2026-02-12)

- 移除自動切換工具輪盤。
- 最佳化防止搶占滑鼠。
- 修正戰鬥後切人拾取聲骸的問題。

## v3.0.34 (2026-02-11)

- 最佳化戰鬥狀態偵測。

## v3.0.33 (2026-02-11)

- 最佳化程式啟動。
- 最佳化戰鬥後切人拾取聲骸。
- 最佳化夢魘巢穴刷取。

## v3.0.32 (2026-02-11)

- 修正戰鬥狀態偵測的問題。

## v3.0.31 (2026-02-11)

- 新增淺色主題。
- 修正啟動器視窗正常顯示的問題。

## v3.0.30 (2026-02-11)

- 修正雲端遊戲支援的問題。

## v3.0.29 (2026-02-09)

- 最佳化愛彌斯的自動戰鬥。

## v3.0.28 (2026-02-08)

- 最佳化夢魘巢穴刷取。

## v3.0.27 (2026-02-07)

- 更新無音區刷取。
- 最佳化琳奈、莫寧的自動戰鬥。
- 最佳化夢魘巢穴刷取。
- 最佳化戰鬥狀態偵測。

## v3.0.26 (2026-02-06)

- 新增愛彌斯的自動戰鬥。
- 最佳化千咲的自動戰鬥。
- 新增自動調整為16:9視窗。

## v3.0.25 (2026-01-30)

- 移除舊版Windows的雲端遊戲支援。

## v3.0.24 (2026-01-30)

- 移除自動調整為16:9視窗。

## v3.0.23 (2026-01-29)

- 維護版本，未記錄額外的使用者可見變更。

## v3.0.22 (2026-01-29)

- 最佳化雲端遊戲支援。
- 修正啟動器視窗正常顯示的問題。

## v3.0.21 (2026-01-21)

- 最佳化遊戲更新後的重新啟動等待。

## v3.0.20 (2026-01-20)

- 修正戰鬥中停止任務的問題。

## v3.0.19 (2026-01-20)

- 最佳化戰鬥狀態偵測。
- 最佳化戰鬥中的互動按鍵處理。
- 最佳化夢魘巢穴刷取。
- 最佳化散華、贊妮的自動戰鬥。
- 最佳化共鳴解放施放時機。

## v3.0.18 (2026-01-16)

- 最佳化戰鬥後切人拾取聲骸。

## v3.0.17 (2026-01-16)

- 最佳化莫寧的自動戰鬥。

## v3.0.16 (2026-01-15)

- 新增莫寧的自動戰鬥。

## v3.0.15 (2026-01-13)

- 最佳化戰鬥後切人拾取聲骸。

## v3.0.14 (2026-01-11)

- 更新雲端遊戲使用說明。

## v3.0.13 (2026-01-10)

- 新增海維夏首領刷取。
- 最佳化體力辨識與消耗。

## v3.0.12 (2026-01-09)

- 最佳化露帕的自動戰鬥。

## v3.0.11 (2026-01-08)

- 最佳化多顯示器視窗處理。
- 最佳化遊戲更新後自動重新啟動遊戲。

## v3.0.10 (2026-01-07)

- 新增遊戲更新後自動重新啟動遊戲。

## v3.0.9 (2026-01-07)

- 維護版本，未記錄額外的使用者可見變更。

## v3.0.8 (2026-01-01)

- 最佳化戰鬥中的互動按鍵處理。
- 最佳化日常任務執行。

## v3.0.7 (2025-12-29)

- 最佳化戰鬥中的互動按鍵處理。
- 新增凝素領域15次挑戰。

## v3.0.6 (2025-12-29)

- 更新日常消耗體力前先刷夢魘巢穴。

## v3.0.5 (2025-12-28)

- 修正夢魘巢穴刷取的問題。

## v3.0.4 (2025-12-28)

- 修正夢魘巢穴刷取的問題。

## v3.0.3 (2025-12-28)

- 修正夢魘巢穴刷取的問題。

## v3.0.2 (2025-12-27)

- 維護版本，未記錄額外的使用者可見變更。

## v3.0.1 (2025-12-27)

- 最佳化夢魘巢穴刷取。
- 最佳化夢魘聚落刷取。

## v3.0.0 (2025-12-27)

- 更新夢魘巢穴和聚落歸入日常群組。
- 最佳化夢魘巢穴刷取。
- 最佳化夢魘聚落刷取。
