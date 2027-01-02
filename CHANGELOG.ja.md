# Changelog

履歴はv3.0.0から掲載しています。

> v3.9.x は本プロジェクト独自のバージョン系列です（上流 v3.8.21 の後続）。

## 4.0.7-beta.2 (2027-01-02)
- `2K`（`2560x1440`）スケーリング認識の全倉監査修正と最新ログ不具合修正ベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：`GardenTask` の OCR 範囲 `to_y` を `0.956→0.925` に調整し下部装飾グリフ誤読を解消（実機 3 枚で検証済み）；`BaseWWTask.py:1132` の不正な `returning_to_main=True` による `TypeError` 修正と `guide_targets`/`NightmareNestTask`/`DailyTask`/`MergeEchoTask` の `_find_best_feature` 化で `too many 2` 警告を除去；`Changli`/`Lupa`/`Carlotta`/`Zhezhi`/`Phoebe`/`Ciaccona` の FFT `min_amp` と最小幅を解像度比でスケーリング（48/48 通過）、`Phoebe.confession_ready` の `hcenter=True` と `Zani` 上限 `257→255` を修正；`CombatCheck.check_f_break` の等倍フォールバック、`FeatureSet` リサイズ後サイズガード、`isolate_gua_strokes`/`boss_health_box`/`click_boss_octagon`/F2 許容差スケーリング、`wastes_run._region` 丸め、`MatrixTask.read_level` 拡大対応、および `get_monitor_rect_for_hwnd()` によるマルチモニタ／`Auto` ボーダレス `2K` リサイズとクライアントサイズ検証を追加。

## 4.0.7-beta.1 (2026-12-31)
- クラウドゲームで「システムカーソルを隠す」が公式の `.custom-cursor * !important` に上書きされて効かない不具合を修正したベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/cloud_input.py` の `HIDE_CURSOR_JS`（`version: 2`）を `:root:not(#__okww_no_cursor)`（詳細度 `1,1,0`、`::before`/`::after` 含む）へ強化し、旧版からの自動更新・オフ時の復元に対応。`_evaluate()` は `page.frames` を巡回し、`execution context` 未準備の iframe をスキップして 30 秒待機を回避します。

## v4.0.6 (2026-12-31)
- 正式版ホットフィックス：クラウドゲーム起動直後にブラウザウィンドウが即閉じる不具合を修正（CI ポータブルパッケージをビルド）：`ok/device/browser_cdp.py` の `Page` に `on(event, handler)`（重複登録防止付き）を追加し、`Page._on_lifecycle()` のメインフレーム `'load'` イベントで例外隔離つきディスパッチを実装。`browser.py:354` の `self.page.on('load', self._on_page_load)` による `AttributeError`（起動即終了・5秒強制終了リトライ・終了時 `ExitWatchdog`）を解消し、`pointer_lock_epoch` リセットを復旧。`docs/images/` のスクリーンショット 8 枚（`481fd24`）も本リリースに含みます。

## v4.0.5 (2026-12-31)
- 正式リリース：`4.0.4-beta.1`〜`4.0.4-beta.2`、`4.0.5-beta.1`〜`4.0.5-beta.7` および刷新した `README.md` を統合（CI ポータブルパッケージをビルド）：デュアル上流デルタ同期（`coco-ww v4.0.16` 算力支援・実写カード 46 枚・1080p 疲労拡大・ドラッグ並べ替え・#18 修正・`okww #2002/#2006`）；Liquid Glass 再設計、`0.5× + 4×` ガウスぼかし（再オープン `2.50ms`）、単線角丸、ライト 2 配色（`Ice Porcelain` / `Wuthering Mist`）、`468px` 等幅 `RunBar`＋縮小・見切れ修正済み `ConnectionPopover`、`ComboBox` 高さ修正；`165 Hz` ティッシュ引き出し風スプリング（`ENTER 314.2ms / 160.9 FPS`、`EXIT 148.2ms / 159.6 FPS`、`delta=0.0000`）；4 バッチ UI 監査、`EndgameTab` 案 A 遅延起動（**`68×`** 高速化）、`AxisRecorderTab` 3 カラム＆小幅対応、工房プレビュー、ツールボックス権限/安全復元、ガチャ UI 復元、`docs/images/` 8 枚入り `README.md` 刷新を収録。

## 4.0.5-beta.7 (2026-12-31)
- `Popover` / `ConnectionPopover` の表示・収納カーブを連続最適化し、末尾の引っかかりと急な非表示を解消したベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：`popover.py` の終了を目標超過スプリング（`damping=1.0, response=0.30s → -0.22`、`p<=0.015` 収束、`dy=-32px`）＋ `C¹` `smoothstep` フェードで **`0.000`** まで滑らかに消去（`220→148.2ms`、`159.6 FPS`）；開始を `damping=0.74, response=0.24s, epsilon=0.004, velocity_epsilon=0.08`（**`419.1→314.2ms`**、`160.9 FPS`、ピーク `1.031`）と `0.52→1.00` `smoothstep` へ調整；途中反転時の透明度連続性（`delta=0.0000`）と `run_bar.py` の `closing` 連動シェブロン回転を実装。

## 4.0.5-beta.6 (2026-12-31)
- 磨りガラスの透過ぼかし復元・角丸二重枠線の解消・`165 Hz` ティッシュ引き出し風スプリング拡大アニメーション対応ベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：`glass.py`/`connection.py`/`inputs.py` の白被りを `blur_sigma=8.0, wash_alpha=0.60/0.58, sat_boost=1.24` へ調整し、`0.5×` 半解像度キャプチャ＋`4×` ダウンサンプル処理で復開 **`30.41→2.50ms`** に高速化；`paint_glass_rim()` の内側リングを廃し `snap_hairline` の単線外枠へ統一（`4×` 拡大検証済み）；`popover.py` に `_PopoverRevealOverlay`（`damping=0.76, response=0.28s`、約 `2.5%` クッション、途中反転可、0 フレーム目からぼかし反映）を追加し描画領域を **`-79.5%`** 縮小、実測 **`168.6 FPS`（中央値 `5.93ms`、起動 `10.39ms`）** を達成。

## 4.0.5-beta.5 (2026-12-31)
- 案 1 等幅 `468px` Liquid Glass `RunBar`／`ConnectionPopover`、クリック時 `-200px` 縮小と右端見切れの完全修正、澄んだミルキー磨りガラス、選択可能なライトテーマ 2 配色（`Ice Porcelain` / `Wuthering Mist`）ベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：`theme.py`/`config.py`/`MainWindow.py`/`settings_page.py` に 4 段階の明度差を広げた `LIGHT_PALETTES`（`porcelain` 既定／`wuthering`、ダークモード不変）と設定切替・永続化を追加；`glass.py` のぼかしを `blur_sigma=14.0, sat_boost=1.06, wash_alpha=0.89` へ調整し色ムラを解消、ライト時の縁取り・陰影を強化；`run_bar.py` を `HEIGHT=42`・待機表示付き `468px` 等幅カプセル化（`edge_dx=(0,0)`）；`connection.py` は `_option_sig` インプレース更新と `viewport` 幅ロックで縮小・スクロールバー見切れを根絶し、窪みリスト＋浮き上がり選択カード（`3px` 左バー）と `18px` 角丸へ刷新。

## 4.0.5-beta.4 (2026-12-31)
- 静的 Liquid Glass `RunBar`、コンパクトな磨りガラス `ConnectionPopover`（右端見切れ修正）、背景ガウスぼかし `ComboBox`（1 項目のみ表示される不具合修正＋モーション刷新）ベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：共通 `ok/ui/qt/kit/glass.py`（`QGraphics*Effect` 不使用・デスクトップ非キャプチャ・`2×` ダウンサンプルぼかし、`reduced_transparency` フォールバック）を追加；`RunBar` を案 A 静的 Liquid Glass 化しチップの入れ子を解消（未接続時は `.exe` 非表示）；`ConnectionPopover` の `scroll_content` 幅を厳密固定して右端見切れを解消し、グループリストと 2 列インタラクションカードへ再設計；`ComboBox` の高さ計算に影パディングを含め（`≤10` 項目スクロールバーなし）、ぼかし背景・アンカー展開＆凝縮表示・スライディングホバーピルを実装。

## 4.0.5-beta.3 (2026-12-31)
- デュアル上流デルタ同期（`coco-ww v4.0.15 → v4.0.16` および `okww` `v4.0.3` 後の `#2002` / `#2006`）と案 A `EndgameTab` 統合ベータ（リリースビルドなし、ランチャーのテスト版チェックで表示）：自動マトリックス「算力支援」（`MatrixAidDialog` / `AidPickDialog` + 3 アバター表示）、スコア予測改善（崩れ局除外・6 凸緋洛穗下限 `25,000`・既存編成優先・再挑戦回数分離・表通り実行）、リトライ 3 回再試行、左下「重新挑战」誤クリック防止、開戦時ウィンドウ前面化；実写カード画像 46 枚、`CARD_BACK` 合成、1080p 疲労 OCR 拡大と早期打ち切り；`TableRowDrag` による枠なしリストのドラッグ並べ替え、`TeamVariants` の読み取り専用フォルダ削除修正（#18）；`BaseWWTask.walk_to_treasure` の `WaitFailedException` 化と `DailyTask` 警告文言の切り分け（5 言語 i18n 増分マージ）。`CustomCharLoader.py`・`config.py`・`HomeTab.py`・`tests/*` は境界ルールによりスキップ。

## 4.0.5-beta.2 (2026-12-31)
- 小サイズ時の `AxisRecorderTab` 可読性を改善し、ガチャ記録 UI スタイルをリファクタ前へ戻したベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/plugins/axis_recorder/RecorderTab.py` で `SIDEBAR_AUTO_COLLAPSE_W` を `1280` に引き上げ表示時の最小幅を `220px` 固定（格納時 `0`）、`0.00s` 時刻表示を「読屏」ヘッダー右へ移動し `此刻 | 診断 18 | 原图` の見切れを解消（最小幅 `260px`）、`<820px` でラベル短縮・`<720px` でフレーム表示を改行、`LapStrip` を `28px` へ拡大；`src/gui/GachaPanel.py` / `GachaForecast.py` / `GachaManual.py` の UI を `4.0.4-beta.2`（`4df621d`）へ戻しつつ、`theme.changed` リーク修正・武器アイコン LRU・`250ms` デバウンスを維持。

## 4.0.5-beta.1 (2026-12-31)
- 4 バッチにわたる Apple Design 全画面 UI 監査・刷新ベータ版（79 ファイル、リリースビルドなし、ランチャーのテスト版チェックで表示）：第 1 バッチで P0 不具合・`theme.changed` リーク・ホットパスを解消（`OtherTab`、`Gacha*` キャッシュ/250ms デバウンス、`Base.small()` LRU、`MapRoutePicture` 部分更新、`EndgameTab` 互換/AA/不要コード削減、`character_code` プリセット/工房 150ms デバウンス自前描画、`BackupTab` Delegate、`RecorderTab` ショートカット/対比度/動的再生ヘッド、`MirrorChyan`/`PluginTab`/`TemplateTab`/`ModifyListDialog`/`StartLoadingDialog`/`LogPage`/`ScheduleTaskTab`/`MarkUpWindow`/`ConnectionPopover`）；第 2 バッチで `ok/ui/qt/kit/` を刷新（両端 AA `accent_text`/`primary_bg`、Windows アクセシビリティ、`theme.install()` 重複抑制、同心角丸、`more`/`save`/`archive` アイコン、`snap_hairline`/四隅パッチ、`60↔165Hz` 更新と装飾省電力、`Toast` 制限/フェード、`ComboBox` 影、統一 `info` トーン、新共通部品 4 種）；第 3 バッチで単一ヘッダー/`RunBar`/`TasksPage`/`SettingsPage`/`AboutTab`/`PluginTab`/`DiagnosisPage`/複数アカウント/`GuideTargetPicker`/ガチャ/マップ/`KeyBar`/`MapOverlay`/`win32_gdi.py`/キャラコードを再設計；第 4 バッチで `EndgameTab` 遅延初期化（冷起動 **`593.30ms → 8.69ms`**、68× 高速化）・キーボード/右クリック/実行中強調、`AxisRecorderTab` 3 カラム Pro ワークベンチ、工房 `>=880px` 右プレビュー、ツールボックス「権限」タブ＆安全復元を追加。

## 4.0.4-beta.2 (2026-12-30)
- `EndgameTab` 案 A リデザイン＋ツールバー垂直中央揃えベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/gui/EndgameTab.py` で `TabStrip('pill')` を上部ガラスコックピットに統合し、開始/停止ボタンを一本化＆折りたたみ式キャラ選択ドロワー化（閉じ時 `gap=0`、初回展開 `1254×715`）；6 列 `setCellWidget()` テーブルを `PlanRowDelegate`＋`OptionPopover` による枠なし 4 列 2 行リストへ刷新（`cellWidget=0`、`FLASHES=0`、`860px` 横スクロールなし）；`_CenteredFlowLayout` でチェックボックス群と更新ボタンをコンボボックスと垂直中央揃え（誤差 `≤ 1px`）；下部重複ボタンを削除し低頻度/デバッグ設定を `高級与调试选项` に格納（マトリックス高 `-564px`、海墟 `-306px`）；`260ms smoothstep` SIMD クロスフェードを維持（`mean=0.0000`、`24/24` 切替ゼロドリフト）、`_settle_scroll_layout()` 中央値 **`2.98ms`**。

## 4.0.4-beta.1 (2026-12-30)
- `v4.0.3` クロス監査修正ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/gui/EndgameTab.py` で `updateEditorGeometries()` による非表示セルウィジェットの再表示を防ぐため `CopiedRow` / `plain` `BUFF_COLUMN` を `removeCellWidget()` に戻し（`flashes=0`）、`horizontalScrollBar().rangeChanged` 連動で表高を再計算・`header_h` に `sizeHint()` を加味、`_settle_scroll_layout()` で `updateGeometries()` と子レイアウトのボトムアップ `LayoutRequest` フラッシュを行い `row_host`/`wastes_box` 膨張と `matrix` `dy=56/66px` ズレを解消（`1200`/`1000`/`860` 計 `18` 回 `Δy=0, Δh=0, Δview_h=0, CLIPPED=False`）、`_set_status()`/`_set_busy()` にダーティ通知を追加；`src/plugins/axis_recorder/RecorderTab.py` に `_cold_gen` 世代トークンを追加して `340ms` 以内の高速切替競合を解消（`forced=1`）し同一記録の再読込をスキップ；`src/mapoverlay/look.py` は `HAS_OPTFLOW=False` 時に `picture()` と特徴点検出を省略；`src/plugins/character_code/tab.py` で `editor.viewport()` の `Resize` と `theme.changed` に応じて差分ハイライトを再同期（`34 → 45`）。

## v4.0.3 (2026-12-30)
- 正式リリース：`4.0.3-beta.1`〜`4.0.3-beta.9` を統合し、`EndgameTab` `plan_table` の展開→縮小ジャンプ修正を反映（CI ポータブルパッケージをビルド）：デュアル上流デルタ同期（`okww v4.0.3`、`ok-script 3.0.37`、`coco-ww v4.0.15`）およびローカルログ修正、`ok-opencv-minimal` 光流ガード、プレリリース版比較修正（自動再取得対応）、陰影キャッシュ固定＆SIMD `Dialog`/工房高速化、全画面 `260ms`/`320ms` 適応クロスフェード（Windows `1.5×` DPR 拡大不具合解消）、`165 Hz` `FrameClock`、キャラコード左スライド/右フェード＆可視行 diff（`3,000` 行 `4.64ms`）、`EndgameTab` スナップショットキャッシュ/事前ウォーム/`setRowHidden()` 再利用/小窓フラッシュ修正/`hero_summary` 見切れ修正/3 モードフェード/`_fit_plan_table_height()`＋`_settle_scroll_layout()`（`Δy=0, Δh=0`）、および `AxisRecorderTab` 初回読込/記録切替フェードを収録。

## 4.0.3-beta.9 (2026-12-30)
- `EndgameTab` 上部サマリー見切れ修正、3 モード切替＆`AxisRecorderTab` 初回読込/記録切替クロスフェード対応ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/gui/EndgameTab.py` で `hero_summary` に余白と最小高さを確保（`1.5×` DPR 下余白 `2px → 7px`）；`motion.py` に共通 `_RegionCrossfadeOverlay` を追加（自己遮蔽防止・丸め一致）；`EndgameTab` の 3 モード切替を `260ms` クロスフェード化（偶数 `top_y` で `1.5×` 整列、`mean=0.1244`、`flashes=0`）；`RecorderTab.py` の初回 `refresh(force=True)` を `340ms` に遅延して `260ms` フェード表示、記録切替も `220ms` フェード化。

## 4.0.3-beta.8 (2026-12-30)
- `EndgameTab` 切替時の小ウィンドウ一瞬表示修正・重ページ `320ms` 適応フェード・`FrameClock` `165 Hz` 対応ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/gui/EndgameTab.py` で `setCellWidget()` 後にのみ既存非表示セルへ `.show()` を呼ぶよう修正（`TOP_LEVEL_FLASH_COUNT=0`）；`ok/ui/qt/kit/motion.py` に `PAGE_HEAVY_FADE_DURATION = 320` ms を追加（軽量ページは `260ms` 維持）；`ok/ui/qt/kit/spring.py` で `_FrameClock` 上限を `120 Hz`（`8ms`）から `165 Hz`（`6ms`）へ引き上げ。

## 4.0.3-beta.7 (2026-12-30)
- キャラコード左スライド/右フェード＆可視行 diff、エンドコンテンツ スナップショットキャッシュ/アイドル事前ウォーム/行非表示最適化ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/plugins/character_code/tab.py` で左リストに `150ms RectSpring` スライドピルを復元し、右 `editor_frame` に `220ms smoothstep` SIMD クロスフェードを導入、diff キャッシュと可視行限定ハイライト化（`3,000` 行 `4.64ms`）；`motion.py`/`MainWindow.py`/`EndgameTab.py` で opt-in LRU キャッシュ＆アイドル事前ウォーム（初回 `154.0ms → 45.1ms`、再切替 `14.9ms`）、`setRowHidden()` によるセル再利用（`matrix → tower` `162.94ms → 28.18ms`）、`excluded_table` 遅延生成、`_deferred_replan` `320ms` 化を実施。

## 4.0.3-beta.6 (2026-12-30)
- Windows 高 DPI（`1.5×`）でのクロスフェード拡大縮小不具合修正ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`ok/ui/qt/kit/motion.py` の `_CrossfadeBlender.prepare()` で `eff_dpr` を保持し、`motion.py`・`ok/ui/qt/kit/dialogs.py` の `painter.resetTransform()` を撤去することで、Windows `QBackingStore` が DPR を二重適用しフレームが `1.5×` に拡大されて終了時に戻る不具合を解消（実 `windows` QPA `DPR=1.5` で `max=0` 検証済み、`4.44ms/フレーム`）。

## 4.0.3-beta.5 (2026-12-30)
- 全画面クロスフェード統一＆SIMD 高速化不透明 `Dialog` ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`ok/ui/qt/kit/motion.py` で全 `AnimatedStackedWidget` 切替を対称・無バウンス `260ms smoothstep` クロスフェードへ統一し、`cv2.addWeighted` を用いる `_CrossfadeBlender` を導入（Qt 6 の `1.5×` DPR `setOpacity()` 低下を回避、`1200×800@1.5×` `13.67ms → 3.52ms/フレーム`、`1920×1080@1.5×` `30.60ms → 7.63ms/フレーム`、フォールバック・途中反転・`12px` 角丸維持）；`ok/ui/qt/kit/dialogs.py` で全 `Dialog`（工房含む）を不透明 2 フレーム事前合成クロスフェード化（`220ms`/`170ms`、背景再描画と 1px ステップを排除、`1200×800@1.0×` `5.60ms → 0.43ms`、`1.5×` `15.80ms → 3.52ms`）；`surface.py` の `paint_ambient_shadow()` は既定 `smooth=False`（高 DPI で `4.3×` 高速）。

## 4.0.3-beta.4 (2026-12-30)
- 工房/ダイアログ/ポップオーバー描画 `4.7×` 高速化＆キャラコードページ フェード微調整ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`surface.py`/`popover.py` で `paint_ambient_shadow()` に `opacity` 引数を追加しキャッシュキーを固定（16 フレームで `0/16 -> 15/1` ヒット）；`dialogs.py`/`tab.py` で開閉アニメーションを `QPixmap` スナップショット＋`setMask` 化しテーブル更新に `setUpdatesEnabled(False)` を適用（50 行工房 16 フレーム `307.85ms -> 65.23ms`）；`motion.py` はキャラコードページへの**進入時のみ**対称 `260ms smoothstep` クロスフェードとし、他ページへ戻る際は元のスライドを維持。

## 4.0.3-beta.3 (2026-12-30)
- プレリリース版更新判定修正ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`pyappify/versions.py` の `is_greater_version()` を `version_tag_key()` 優先（`alpha < beta < rc < release` および番号対応）に変更し、`4.0.3-beta.2` と `4.0.3-beta.1` の比較失敗で「最新です」と誤表示される不具合を解消；`ok/ui/qt/about/UpdateCard.py` と `ok/ui/qt/util/pyappify_startup.py` も `ok.util.version.compare_versions()` を優先し、「テスト版を確認」切替時に自動再取得するように改善。

## 4.0.3-beta.2 (2026-12-30)
- フローティングマップの軽量 OpenCV クラッシュ修正＆キャラコードページのバウンスなしクロスフェード ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`src/mapoverlay/look.py` に `HAS_OPTFLOW` 判定を追加し、`ok-opencv-minimal 5.1.0` で欠落している `OPTFLOW_USE_INITIAL_FLOW`/`calcOpticalFlowPyrLK` による起動クラッシュを解消（マップ本体・8 本の同梱ルート・工房は正常動作、既定オフの画面カーソルは左右方向のみへ安全降格）；`ok/ui/qt/kit/motion.py` と `src/plugins/character_code/tab.py` でキャラコードページの切替を `200ms` `ease-out cubic` 不透明 2 層 `QPixmap` クロスフェード（バウンス・黒フラッシュ・`QGraphicsOpacityEffect` なし、割り込み対応）へ変更。

## 4.0.3-beta.1 (2026-12-30)
- デュアル上流デルタ同期（`okww v4.0.2 → v4.0.3`、`ok-script 3.0.35 → 3.0.37`、`coco-ww v4.0.11 → v4.0.15`）＆ローカル P1/P2/P3 ログ修正ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`ok-script 3.0.37`（WGC 再開・HDR フォールバック抑止、ADB 分離、明示終了コード、子セッション再試行、`pointer_lock_mode`、`editor_factory`/`on_form_ready()`）を `ESC 80ms`・Apple-design UI を維持したまま適用；`okww v4.0.3` の 7 修正および `MainQuestTask`・`boss_picker`/`TargetEditor`・`guide_targets`・`standard_fusion`・`cloud_restart`・`Mouse Lock Mode`・5 言語 `i18n` 差分を統合；`coco-ww v4.0.15` の S3 マトリックス対応・会場内「再挑戦」誤クリック防止・4C 秘境リスタート・フローティングマップ＆ルート工房（`mouse.py` を `src.plugins.axis_recorder` に適合）・`_drop_wheel_filter()` を収録し、ローカルの秘境離脱ガード・`is_con_full` 警告間引き・`matrix_cards.py` 解析修正を維持。

## v4.0.2 (2026-12-30)
- 正式リリース：`4.0.2-beta.1` を統合し、ワークショップ起動クラッシュ修正・戦闘不能メンバー切替フォールバック・内蔵モーニェ協奏補充改善を収録（CI ポータブルパッケージをビルド）：`src/gui/CharacterCodeTab.py` に不足していた `import threading` を追加し、`_open_workshop()`（ボタン永久無効化を含む）と `_import_workshop_code()` の `NameError` を解消；`src/task/BaseCombatTask.py` に `_is_char_portrait_dead()`（`box_char_{i+1}` 内側、`mean_chroma < 4.0 and p90 < 6.0`）を追加し、`2.0s` 未切替かつ `2` フレーム連続グレースケール時は生存メンバーへ自動フォールバック（単独生存時は続行）、`wait_switch()` にも `10s` タイムアウト保護を追加；`src/char/Mornye.py` の空中 `2s` 協奏補充ループで解放 `R` を優先；あわせてクラウド `ESC` `80ms`・ターミナル `X` 閉じ補完・`Alt` レスガイドブック・`wait_book()` 閾値 `0.5`・`too many 2` 抑制・`TacetTask` 再クリックを含みます。

## 4.0.2-beta.1 (2026-12-30)
- クラウド版 `ESC` / `F2` / 無音区タブ操作の信頼性向上＆`too many` 警告抑制ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`BrowserInteraction.back()` を `down_time=0.08` に延長して WebRTC の `ESC` 取りこぼしを防止；`BaseWWTask.py` でターミナル閉じ忘れ時の右上 `X` クリック補完（`(0.942, 0.058)`、上限 `2` 回）、クラウド時の `mode=browser browser_hwnd=<hwnd>` 診断ログ、`use_stamina()` ログ明確化を実施；`openF2Book()` はクラウドで `Alt+Click` を廃止し `_open_book_from_terminal()`（`ESC` → `索拉指南`/多言語タイトル OCR）へ変更、PC 時序と座標 `(0.7745, 0.0471)` を調整し `wait_book()` の閾値を `0.3 -> 0.5` へ引き上げ；`_find_best_feature()` で複数エイリアスの `too many 2` 連発を解消；`TacetTask.py` で初回 `2.5s` スタミナ未検出時に `gray_book_boss` を再クリック（予備座標を `(0.04, 0.297)` へ修正）。

## v4.0.1 (2026-12-29)
- 正式リリース：`4.0.1-beta.1`〜`4.0.1-beta.3` を統合し、**31 ファイル**にわたる 3 バッチの挙動コード監査修正を収録（CI ポータブルパッケージをビルド）：基盤（`task.py`/`TaskExecutor.py`/`BaseWWTask.py`/`BaseCombatTask.py`/`CombatCheck.py`/`AxisWatch.py`）で `reset_scene(check_enabled=False)` 前のキー/マウス解放、`sys.exit(0)` の `FinishedException()` 置換、一時停止再開符号・タイムアウト修正、移動/メニュー操作の `try...finally` 徹底（`do_walk_to_box` の `Dodge Key` 誤解放修正）、月額カード/`ensure_main()`/熊音骸二重 `esc` 制限/`AxisWatch` 例外耐性を強化；日常/周回/音骸（12 ファイル）で `try_click_skip`/`GardenTask`/`TacetTask`/`EnhanceEchoTask`/`MergeEchoTask`/`FiveToOneTask`/`FarmEchoTask`/`FarmMapTask` の上限・ガード追加、`ChangeEchoTask` の `TypeError`、`RedeemCodeTask`、スタミナ判定、`DailyTask` 古いモンキーパッチ撤去を実施；エンドコンテンツ/複数アカウント/トリガー/キャラ（13 ファイル）で `TaskDisabledException` 伝播と `load_chars()`、`MatrixTask`/`WastesTask`/`MultiAccountDailyTask`/`MouseResetTask`（待機時 `4Hz`）、`BaseChar`/`Zani`/`Carlotta`/`Changli`/`Augusta`/`Phoebe`/`ShoreKeeper` のキー張り付き・無限ループを修正；あわせて `ensure_main()` 無限 `ESC` 防止＆HUD 診断、15 秒警告「今後表示しない」、GitHub ホスト別キャッシュ＆Web 版 Releases フォールバックを含みます。

## 4.0.1-beta.3 (2026-12-29)
- GitHub プラグインの Web 版 Releases フォールバック＆ホスト別ルートキャッシュ ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`_prefer_direct` を `_prefer_direct_by_host` へ変更して `api.github.com` と `github.com` の経路キャッシュを分離；API がプロキシ `403` 制限や直連タイムアウト時は `releases/latest`（`allow_redirects=False`）→ `releases/expanded_assets/<tag>`（プレリリース `/releases` HTML フォールバック＆大小文字無視対応）へ自動切替；API/Web タイムアウトを `(6, 12)`/`(6, 15)` へ短縮し、`10054` 瞬断リトライと不要な `403` リトライ抑止を実装（`Ryshcyn/ok-cube-duel` `1.2.5` 実網検証済み）。

## 4.0.1-beta.2 (2026-12-29)
- プラグイン導入 UX および GitHub ダウンロード接続性修正ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：15 秒警告ダイアログに既定オフの多言語「今後表示しない」を追加（確認時のみ `configs/ui_config.json` の `skip_import_warning` を保存）し、ZIP/GitHub/更新/`.okscript` を `ImportWarningDialog.confirm_import()` に統一；`ok/core/plugins.py` に `User-Agent: ok-ww` とシステムプロキシ↔直連の自動フォールバック（`10054` 等の `ConnectionError`/`Timeout`/`SSLError`/`ChunkedEncodingError`/`HTTP 403/429/5xx` 対応、成功経路キャッシュ）を追加し、`PluginTab._job_finished()` にエラーログを記録。

## 4.0.1-beta.1 (2026-12-29)
- `ensure_main()` の無限 `ESC` 連打防止＆HUD 診断ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`ESC` 前後で `esc_setting`（`threshold=0.75`、`variance=0.006`）を確認し、3D フィールドからポーズメニューを開いた場合は即座に閉じて `in_team_and_world()` を再検証（2 回連続失敗時はメニューを閉じて診断ログ・スクリーンショット付きで中止、600s 最大 300 回連打を防止；メニュー開状態からの起動は正常終了）。さらに `64×36` サムネイルによる `A ↔ B` 往復検出（4 回目の前に中止）、静止画面 4 回での一時停止、上限 12 回（クラウド `BackBrake` 除外、進行時リセット）、`_diagnose_main_hud()`（`char_1/2/3_text` 等のスコア・`(dx, dy)` ずれ・1 枚限りの `ensure_main_hud_miss` 撮影）を追加。

## v3.9.49 (2026-12-28)
- 正式リリース：`3.9.49-beta.1`・`3.9.49-beta.2` を統合し、テーブル列幅の崩れとライトモードの上辺枠線消失を修正（CI ポータブルパッケージをビルド）：`style_item_view()` が `_TableHeader` へ差し替える際に列ごとの `resizeMode`/`sectionSize`/非表示状態とヘッダー設定を保持し、`PICK_COMBO_CHARS = 16` により `1200×800` でも横スクロールゼロを実現；ライトモードの `*_specular` を `tokens["border"]`/`border_strong` へ調整してボタン/カード/ポップオーバーの上辺枠線を復元（ダークモードの高光辺は維持）；PC ボーダーレス 2K 自動適応、終了時 `eventFilter` 再帰解消、黒フラッシュゼロのスナップショット切替、単一遅延 `_TouchScrollEventHub`、`LazyPage` プリウォームを含みます。

## 3.9.49-beta.2 (2026-12-28)
- 黒フラッシュゼロのページ切替滑らかさ＆UI パフォーマンス最適化ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`AnimatedStackedWidget` を透過安全な単一 `QPixmap` スナップショットスライド（`setMask` で再描画回避・左上 `12px` 角丸クリップ・`resizeEvent` ガード）へ刷新し、`1.5×` DPI で `0.80–0.86 ms/フレーム`（`5.3×–8.4×` 高速化、21 組で `diff=0.00%`・`flash=(0/0)`）を達成；`touch_scroll.py` を単一遅延登録 `_TouchScrollEventHub` へ統合し非操作時のグローバル `eventFilter` 呼び出しを `0` 化；`MainWindow.py` の `LazyPage` 二重スライド解消とアイドル時プリウォーム、`window.py` の Mica 領域クリップ、`navigation.py` のアイコンキャッシュ、`EndgameTab.py` の再計画遅延と差分セル更新を実装。

## 3.9.49-beta.1 (2026-12-28)
- PC ボーダーレス 2K（`2560×1440`）自動適応および終了時 `eventFilter` 再帰エラー修正ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`get_window_frame_size()`（`AdjustWindowRectExForDpi` で枠サイズを事前推定）・`hide_title_bar()`（元スタイル保存＆`WS_POPUP`、`_to_signed_long()` でオーバーフロー回避）・`show_title_bar()` 可逆復元を追加し、`try_resize_to(..., borderless_sizes=None)` により `2560x1440` や `--resize` 指定時に枠だけが画面を超える場合へ自動でボーダーレス中央配置（失敗時はウィンドウ化へフォールバック、`Auto` の既定挙動は維持）し、中/繁翻訳（`70/70`）を更新。あわせて `touch_scroll.py` / `mouse_buttons.py` のグローバル `eventFilter` を `destroyed` / `aboutToQuit` で解除し、`closingDown()` ガードと直接 `return False` により終了時の `RuntimeError` 大量出力を解消。

## v3.9.48 (2026-12-27)
- 正式リリース：`3.9.47-beta.1`〜`3.9.48-beta.6` を統合し、**2560×1440（2K）解像度対応と自動リサイズオプション**、および新規「其他 → 抽卡记录」ページの Apple-design モーション/レイアウト仕上げを収録（CI ポータブルパッケージをビルド）：クラウド解像度・基本設定 `Auto Resize Resolution`（`Auto`/`2560x1440` 等）・録画プリセットに 2K を追加し、`BaseCombatTask.py` の `con_full_size` 解像度別管理を修正（面積法維持）；`OtherTab`/`GachaPanel`/`GachaForecast`/`GachaManual` にスプリング・`tnum`・WCAG AA 強調色・曲線グラデーション・260px スクロールを適用；`okww v4.0.2`・`ok-script 3.0.35`・`coco-ww` プレビュー（`measure_con_arc` と金色上書き除外）および Apple-design 全面刷新を含みます。

## 3.9.48-beta.6 (2026-12-27)
- 双上流同期ベータ版（`okww v4.0.1 -> v4.0.2`、`ok-script 3.0.34 -> 3.0.35`、`coco-ww v2.0.10 -> main` プレビュー；リリースビルドなし、ランチャーのテスト版チェックで表示）：`AutoLoginTask`（60秒月額カード）、`CultivationTask`（OpenCC 簡繁正規化・先行開放確認・2行音骸・スクロール `3->6`）、`DomainTask`（宝箱未到達リトライ）、`EchoBoxMixin`（英語 `Valuables`）、関数級 `BaseWWTask`/`DailyTask`/`MultiAccountDailyTask`（1440p 宝箱等倍フォールバック・先駆ラジオ結果ポップアップ・7日ギフト順次受取）、`MultiAccountConfigDialog`（幅 `1040`）を移植し、`BaseCombatTask.py` `#1971` `measure_con_arc` は引き続き除外；`ok-script 3.0.35` の差分（`runtime.quit()`、子セッション DPI・サービスアカウント回避、`ContentLayer.hasHeightForWidth()`）を適用；`coco-ww` のキーバー背面表示/Zオーダー修正、「其他 → 抽卡记录」ページ（`src/gacha/*`・`OtherTab`/`Gacha*`、既存テーマ/ログ経路へ適合・金色テーマ上書きは除外）、`EndgameTab` 警告アイコン、`RecorderTab` チップ間隔を追加し、不足していたワークショップ翻訳2件（70/70）を補完。

## 3.9.48-beta.5 (2026-12-27)
- Apple-design 4バッチ全面改善・WCAG AA コントラスト調整・キーボード操作性・非同期/レスポンシブ修正ベータ版（42ファイル；リリースビルドなし、ランチャーのテスト版チェックで表示）：`CollapsiblePane` 途中反転、`Toast` スプリング復帰＆スワイプ退場、`StatusDot`/`ProgressRing` 背景停止、`Switch` ピクセル慣性、`motion_changed` 分離、`MainWindow` マルチモニタ負座標、`child_session_tab` 展開修正＆未接続時 COM 停止、`RecorderTab` 148px ずれ/キーガード/対称ドロワー、`EndgameTab` テーマ再着色/バッジ視認性/`FlowLayout`、`CharacterCodeTab` `hideEvent` 削除/14箇所 `deleteLater()`/ワークショップ非同期化、`backup.py` 安全デフォルトパス＆削除確認；WCAG AA（≥4.5:1）調整、フォーカスリング＆矢印キー、`Popover` 自動反転、`Dialog` 危険時キャンセル既定、`smooth_scroll` `reduced_motion` 対応、`MessageWindow` 可変化、`RunBar` 同心 `30px`、`LogPage` 2行化、`EditTaskTab`/`MarkUpWindow` `QSplitter`、`TemplateTab` 空状態と `shiboken6.isValid()` ガードを適用。

## 3.9.48-beta.4 (2026-12-26)
- ポップオーバー重なり・展開時黒フラッシュ・接続ポップオーバー高さ修正ベータ版（5ファイル；リリースビルドなし、ランチャーのテスト版チェックで表示）：`AxisPicker`/`TeamPicker` のフッター重なりを修正（`hide() + setParent(None)`・新規チップ即時 `.show()`・`Popover._activate_subtree()`・弾性リスト、30通り重なりゼロ）；`CollapsiblePane` の `grab()` を透過 `QPixmap` + `render(DrawChildren)` へ置き換え `#1e1e1e` 黒フラッシュを解消；`ConnectionPopover` の `QScrollArea` を撤回し `3.9.48-beta.2` のフル高さ（`520×624`）へ復元；`OptionGroup.set_options()` とプレビュー列の動的更新を補強。

## 3.9.48-beta.3 (2026-12-26)
- フォント復帰・4バッチUIモーション/応答性/不具合修正ベータ版（33ファイル；リリースビルドなし、ランチャーのテスト版チェックで表示）：`FONT_FAMILY` と `600/700` を元に戻し（新 `Switch` とミニマップ修正は維持）；`StatusDot`/`ProgressRing`/`smooth_scroll` を共有 `frame_clock` へ統合しアクティブ画面レートに追従；`ComboBox` スプリング化・`Dialog` 終了スプリング＆フォーカストラップ・`SettingRow` レスポンシブ幅・`PythonHighlighter` 明暗対応・`OverlayWidget` 非表示時停止・`MarkUpWindow` `_ColorSwatch` 化＆`960×600`/`Esc`；ツールボックス `mirror`/`backup` の非同期化（`processEvents()` 解消）；`tabular=True` 6箇所と `install_smooth_scroll` 10箇所追加；`CollapsiblePane`/`QSplitter`/`ConnectionPopover` スクロール/`TemplateTab` 40ms デバウンス；0フレーム閉じ固まり・`SettingRow` 初期幅・`self.table` 参照ミスを修正。

## 3.9.48-beta.2 (2026-12-26)
- フォント視認性・`Switch` 見た目・ミニマップクラッシュ修正ベータ版（6 ファイル；リリースビルドなし、ランチャーのテスト版チェックで表示）：`Noto Sans SC` 導入環境では先頭配置＋`500 Medium` を採用して密集した太字の潰れを解消（未導入時は `Microsoft YaHei UI` + `600` へ自動フォールバック）；`switch.py` を硬い枠線から半透明の内凹グラデーション溝・`0.75px` 微光リム・`18px` ノブ＋2層ソフトシャドウへ刷新；`RecorderTab.py` の `zoom <= 1.0` 縮小フェード中の `NoneType.adjusted` 例外を修正し、スプリング更新を `paintEvent()` 外へ移動。

## 3.9.48-beta.1 (2026-12-26)
- Apple-design 物理モーション・ガラス質感・単一トップバー再構築ベータ版（26 ファイル；リリースビルドなし、ランチャーのテスト版チェックで表示）：`spring.py`（解析解スプリング・待機時停止 `FrameClock`・戦闘バックグラウンド自動回避）と `surface.py`（上部ハイライト・9-Patch 影キャッシュ・スクロールエッジ細線）を追加；`theme.py`/`qss.py`/`labels.py`/`config.py`（5 層奥行き、光学トラッキング、等幅数字、`fluid`/`reduced` 切替）を刷新；`motion.py`/`smooth_scroll.py`/`buttons.py`/`switch.py`/`dialogs.py`/`popover.py`/`feedback.py`/`tabs.py` をタクタイル化（`QGraphicsOpacityEffect` 撤去、Switch ドラッグ・Toast スワイプ消去対応）；フルハイトサイドバー＋単一 `52px` トップバー＋Dynamic Run Island・`160ms` テーマフェードを実装；`tasks_page.py`、`settings_page.py`、`log_page.py`、`EndgameTab.py`、`RecorderTab.py`、`MultiAccountConfigTab.py`、`character_code/tab.py` を磨き上げ、`FrameClock` 再入・`StatusDot` 最小化停止・ブランド 2 行化・`RunBar` クリップを修正（20 スプリング `0.0506 ms/フレーム`、影キャッシュ `49/50` ヒット）。

## 3.9.47-beta.1 (2026-12-24)
- UI 負荷軽減・モーション最適化ベータ版（リリースビルドなし、ランチャーのテスト版チェックで表示）：`EndgameTab` の表コンボ再利用と `ChainPopover` QSS 隔離（6行再計算 `77.1ms -> 0.7ms`）、ポップアップ QSS 初期化限定、非表示タブの整形スキップ；`RecorderTab` の `max_ends` 二分探索・描画キャッシュ・`LapStrip` 部分再描画・`NowPanel` HTML 重複排除・`export_usage()` 20s 間隔化；`MultiAccountConfigTab` の動的ポーリング（`1000ms/2000ms`）と差分更新；`table.py` ホバー部分再描画とヘッダーパスキャッシュ；`smooth_scroll.py` `PreciseTimer` とリフレッシュレート追従；`inputs.py` `OutQuart` 統一と popup ガード；`OverlayWidget.py` アイドル時の不要な再描画スキップ。

## v3.9.46 (2026-12-24)
- 起動後の `ESC` 連打、先駆ラジオ報酬の「空白をタップして続行」によるスキップ、無音区クリア後の空振りと終了時 `10s` 待機を修正（`BaseWWTask.py`、`DailyTask.py`、`CombatCheck.py`、`TacetTask.py`）。

## v3.9.45 (2026-12-24)
- `coco-ww v2.0.9 -> v2.0.10` を選択同期（`LogExport` および `ok/ui/qt/` 変更はスキップ）：清宵・穂穂・秧秧(玄翎)の音骸発動を追加し、デフォルトオフのフローティングキーバー（`src/keybar/*`、`src.plugins.axis_recorder` 適合・`LiveLog.close()` 対応）を統合。
- 実機修正を同梱（`walk_to_marker()` の A/D 振動修正と塔/行列統一、ポップアップ連続処理改善、行列編成待機短縮、`process_feature.py` の 4K 先二値化汎用化）、`config.py` の `links.github` を本リポジトリへ変更。

## v3.9.44 (2026-12-23)
- エンドゲームの編成選択をさらに高速化：`_rank()` の2段階等価スクリーニング（マスクなし `TM_CCORR` 粗選＋上位8件の厳密再評価、59/59 取りこぼしなし）、`WastesTask.other_team` の遅延読込と待機 `0.7s` 化、`set_formation()` の適応読取（`0.25s`＋未更新時のみ `0.35s`）。

## v3.9.43 (2026-12-23)
- 1080p/1440p/900p/720p で開始マーカー（`abyss_tower_start_marker`）が認識されず前進して `F` で戦闘開始できない不具合を修正（`src/task/process_feature.py` で 4K 元テンプレートを先に二値化してから `INTER_AREA` 縮小し 1080p のスコアを `0.702 -> 0.825` に改善、`src/task/BaseCombatTask.py` のしきい値を `0.70` に調整）。

## v3.9.42 (2026-12-23)
- エンドゲームの編成選択を高速化（`read_preview()` で中央サイズ `144` を優先スキャンし、`set_formation()` でクリック後結果を再利用・待機 `0.5s` に短縮）。
- `find_start_marker()` の OCR 検出を `1.5s` 間隔にスロットリングし、`walk_to_marker()` と `WastesTask.wait_arena_or_result()` の負荷と診断ログを改善しました。

## v3.9.41 (2026-12-23)
- エンドゲームの自動編成で、未ダウンロードの工房軸よりローカルのカスタム軸を優先するようにしました（有効中 → ローカル保存 → タイプの順）。
- `Lily`、`Qingxiao`、`Suoming` の中国語翻訳を追加し表記を統一しました。

## v3.9.40 (2026-12-23)
- エンドゲーム配隊でローカル軸が非表示／上書きされる2つの問題を修正：未チェック時でもローカルの上級軸をリストに表示し、バージョン重複排除で有効なローカル版を未ダウンロードの工房新版より優先しつつ手動選択リストに両方残すようにしました。
- アンナ（Anna）の中国語ローカライズを追加しました。

## v3.9.39 (2026-12-23)
- `okww v3.8.37 -> v4.0.1` の差分をマージ（`GalGameTask`/`RahaiBlocksTask` を維持、`src/user_data_transfer.py` はスキップ）：クラウドのカーソル非表示と中クリックカメラリセット、アップデート待機と再起動後のログイン継続、バージョン報酬と先駆ラジオ無料報酬ポップアップ確認、名もない探索者の再挑戦確認、エイメス2人編成対応。
- `ok-script 3.0.29 -> 3.0.34` の非 UI 修正を移植（WGC 再起動クラッシュ修正 `CoIncrementMTAUsage`、WebRTC 非 WGC 対応、`task_exit_code` 伝播）。
- `coco-ww v2.0.6 -> v2.0.9` の差分をマージ（`MacroKit`/`CustomCharLoader`/`CharacterCodeTab`/`BossBook` を除外）：新キャラ・アンナ（2モード切替＋エンドゲーム登録）、交代直後の誤認識修正、緋雪・穂穂・ルシラ修正、エンドゲーム各修正、`axis_recorder` 競合・クラッシュ修正。
- 5ロケールに6件の翻訳を追加し `.mo` を再コンパイル。

## v3.9.38 (2026-12-21)
- クラウドゲームのキャプチャ・実行修正：`browser.py`（`ws-failed` 段階的バックオフ `5s→10s→30s` と状態ログ間引き）、`BaseCombatTask.py`（複数リング時の最大面積維持と警告間引き）、`BaseWWTask.py`（報酬移動タイムアウト `45s`・スタミナ異常低値の再読取）、`TrayNotifier.py`（開始通知の重複抑止）。
- 主上流 `okww v3.8.35 -> v3.8.37` を同期：クラウドブラウザの初回サイズ自動調整（`src/cloud_window.py`）、音骸メインステのクリ率/クリダメ区別、育成素材の在庫再確認、`DailyTask.py` の `F4` 優先＋先駆ラジオタイトル/レベル確認＋休止中スキップ。
- 上流 `coco-ww v2.0.3 -> v2.0.6` を差分移植（`MacroKit`・`dialogs.py`・未リリース `v2.0.7` を除外）：内蔵 OpenCC 繁簡変換（`ok/third_party/opencc_t2s.py`）、自動エンドゲーム（マトリクス/塔/海墟の敵読取・目標スコア停止・期待値リトライ・1番枠切替・リザルト停止・トークン最適化）を統合。

## v3.9.37 (2026-12-20)
- デイリー任務の先駆ラジオ起動処理を修正（`src/task/DailyTask.py`）：`F4` を優先し、失敗時のみ `Alt+クリック` へフォールバック（`try/finally` で `Alt` を確実に解放）。上流 `v3.8.35` の画面確認・スキップ通知も統合。
- クラウド版 WebRTC 圧縮環境での協奏リング誤判定を修正（`src/task/BaseCombatTask.py`）：`is_browser()` 時のみ `CLOUD_CON_COLOR_RELAX = 15` と `5x5` クロージングを適用し、PC 版の挙動は変更なし。
- 上流 `okww v3.8.31 -> v3.8.35` の差分および `ok-script 3.0.29` 非 UI 修正（`ok/ui/` は未変更）を同期：クラウドゲーム無効化スイッチ、繁体字 OCR ログイン認識、蘇生ナビゲーション保護、悪夢の巣再試行上限、育成素材の行指定、音骸強化の代替サブステ、4C 音骸再挑戦確認、クラウド画面サイズ確認、PC 二重起動防止、ログ配信の耐障害化。

## v3.9.36 (2026-12-18)
- `Dialog.open()` / `_fit()` がサブクラスで設定した `panel.setFixedWidth(...)` をデフォルトの `440px` に戻してしまう問題を修正（`ok/ui/qt/kit/dialogs.py`）。
- キャラコード「チーム工房」ダイアログ（`src/plugins/character_code/tab.py`）の幅を `1140px`・高さを最大 `700px` に拡大し、操作列幅（`108px`）を調整して `1200x800` のウィンドウ表示でも最後の「インポート」列まで見切れず収まるようにしました。

## v3.9.35 (2026-12-17)
- 接続パネルの「ゲームウィンドウ / キャプチャ方法 / 操作方式」ドロップダウンが空になる問題を修正。`ok/util/win32_window.py` が `EnumWindows` 中に消えたウィンドウ（`GetClassName`/`GetWindowText` の pywintypes 1400）をスキップし、デバイス走査全体が失敗して `device_dict` が空になるのを防止。

## v3.9.34 (2026-12-17)
- **okww v3.8.31 の機能修正を同期（パッケージ/クラウドリンク変更はスキップ）**: クラウド互換モード（1080p/900p/720p のブラウザ解像度選択とメイン画面復帰時の ESC レート制限）とクラウド入力のスロットリング。
- **アカウント切り替えの安定化**: 切り替え候補をクリックする前に接続プロンプトを確認、ESC メニューが開かない場合の再試行、月カードと「空白をタップして続行」ポップアップの閉じる、ログアウト前の確認。
- 6 言語すべてに i18n を追加。本プロジェクト独自のパッケージング、pyappify、依存関係の固定、リリースノートと self-use マーカーは変更なし。

## v3.9.33 (2026-12-15)
- **coco-ww v2.0.2 → v2.0.3 を同期（自動周回「全自動分析(テスト)」）**：おすすめ編成カードにモード別の戦法ドロップダウンを追加。全自動分析では手動選択を無視し、深塔は各層の深境干渉を読んで編成、行列はスコアモデルで敵を読み順序決め・振るわなければ再挑戦や編成変更・与ダメージ構成で増幅回路を選択、海墟は編成と信物を自動選択。`src/endgame/{damage_profile,matrix_cards,matrix_model}.py` と行列の再挑戦回数設定を追加。
- **軸記録とゲームログの照合**：`src/plugins/axis_recorder/gamelog.py` を追加し、各局終了後に鳴潮の `Client.log` からスキル、出なかった技、必殺演出、協奏、交代、ボスの状態を抽出して `<局>.game.json` に保存。「ゲーム」レーン、「現在 · ゲーム内」、メニューからの手動照合を追加し、旧記録形式との互換も維持。
- **工坊と編成 UI の連携**：キャラコードタブで工房を開くと自動周回用の工房キャッシュも更新。編成ホバーカードは本プロジェクトの再設計 UI に合わせて構造化詳細を表示し、ローカル編成優先ボーナス、`yamadafz` オフラインミラー、依存関係の固定など独自パッチを保持。

## v3.9.32 (2026-12-14)
- **黒フラッシュなしの高速ページ遷移（`ok/ui/qt/kit/motion.py`）**：`AnimatedStackedWidget` の `QGraphicsOpacityEffect` と毎フレーム `setGeometry()` を廃止し、純粋な `page.move()` 平行移動＋ `OutQuart`（`160 ms` / `16 px`）へ刷新しました。
- **アダプティブ平滑スクロール導入（`ok/ui/qt/kit/smooth_scroll.py`）**：`QElapsedTimer` ベースの二次イーズアウト補間（タッチパッドの `pixelDelta` や境界バブリングを維持）を `Tab`、ナビゲーション、タスク、設定、概要、プラグイン、スケジュール各画面へ適用しました。
- **モーション曲線とレイアウト最適化**：ナビ、スイッチ、ダイアログ、ポップオーバー、トーストのイージングを `OutQuart` に統一し、`SettingRow`（`ok/ui/qt/kit/cards.py`）に同幅リサイズ時の `heightForWidth()` 重複抑止を追加しました。

## v3.9.31 (2026-12-14)
- `v3.9.29`/`v3.9.30` の実験的 UI 変更（`_TransitionOverlay` スナップショット合成、`TaskDetail` の `takeWidget()` フォームキャッシュ、`PluginTab` 遅延構築など）を `v3.9.28` の安定ベースラインへ戻し、画面切り替え時の黒フラッシュと一時ウィンドウ表示を解消しました。
- `v3.9.28` ベース上で描画リスクのない保守的な高速化のみを維持：
  - `ThemeManager` の色・スタイルシート・パレットキャッシュおよび一括適用 `set_all()`、`ok/ui/qt/kit/icons.py` の SVG/着色アイコンキャッシュ。
  - `Button`/`RunBar`/`ConnectionPill`/`TaskRow`/`TaskDetail` の重複更新抑止および非表示・最小化時のタイマースキップ。
  - `NavItem` ブレンド画像の事前変換、ページ遷移時間・距離の調整（`180 ms` / `16 px`）、`AxisRecorderTab` の表示時遅延読み込み。

## v3.9.30 (2026-12-14)
- `AnimatedStackedWidget` の画面遷移時に黒くフラッシュする問題を修正（`ok/ui/qt/kit/motion.py`）：`WA_OpaquePaintEvent` を設定し、スナップショット合成前に親 `Card`／ウィンドウの不透明背景色を塗りつぶすようにしました。
- `TaskDetail` でタスク切り替え時にデスクトップ上に一時ウィンドウがちらつく問題を修正（`ok/ui/qt/tasks/tasks_page.py`）：分離・キャッシュ済み `ConfigForm` の親を保持し、`setWidget()` 後に `show()` を呼ぶようにしました。
- 遅延読み込み化したプラグインページのサイドバー翻訳を `QCoreApplication.translate("PluginTab", "Plugins")` で復元しました（`ok/ui/qt/MainWindow.py`）。

## v3.9.29 (2026-12-14)
- **UI レスポンス・アニメーション描画の高速化**：
  - `AnimatedStackedWidget` の遷移を毎フレームの `QGraphicsOpacityEffect`＋子ウィジェット再配置からスナップショット合成オーバーレイ（`OutQuart` 180 ms、1フレーム約 7.6倍高速）へ刷新し、`NavItem` アイコンブレンド事前変換やダイアログ／ポップオーバー／トーストの `OutQuart` イージングを適用しました。
  - `ThemeManager` に色・アクセント・スタイルシート・パレットのキャッシュと一括適用 `set_all()` を実装し、`ok/ui/qt/kit/icons.py` に SVG／着色アイコンの `@lru_cache` を追加しました。
  - `Button`、`RunBar`、`ConnectionPill`、`TaskRow`、`TaskDetail` の冗長な更新・タイマー処理を削減し、`TaskDetail` にタスク単位の `ConfigForm` キャッシュ、`PluginTab` の `LazyPage` 遅延構築、`AxisRecorderTab` の表示時遅延読み込みと非表示時タイマー停止を導入しました。
- **サイレント実行時保護（`src/runtime_guard.py`、既定有効・UI 変更なし）**：
  - ログメッセージのサニタイズ、`PROCESS_QUERY_LIMITED_INFORMATION` による Win32 プロセス取得、OpenVINO GA4 テレメトリ無効化、`DeleteDC` 0.5 秒タイムアウト保護、`BlockInput` の no-op 化を統合しました。

## v3.9.28 (2026-12-14)
- ランチャーを使わず直接起動した場合の更新チェック失敗およびバージョン表記 `dev` 問題を修正：
  - `.gitignore` に残っていた `pyappify` 除外ルールを削除（`update/` も `/update/` に限定）し、ランチャーによる同期時に `working/pyappify/` と `ok/update/` が正しく更新されるようにしました。
  - `pyappify/__init__.py` で `PYAPPIFY_VERSION` 未設定時は `ok-ww.exe` の有無に関わらず `detect_app_checkout()` でチェックアウトタグを検出し、直接起動時でも正しいバージョン表示と差分更新チェックが可能になりました。

## v3.9.27 (2026-12-14)
- pyappify_version: None の更新チェックエラーを修正（ランチャー exe はあるがランチャー起動でない場合 standalone にフォールバック）。

## v3.9.26 (2026-12-14)
- 起動速度・編集応答・ポーリング頻度・メモリ使用量を最適化：
  - 「自動攻略」：折りたたみ初期状態での 61 キャラタイル生成を初回展開時まで遅延し、待機時はタイマー間隔を `2000ms` へ自動緩和。`axis_catalog.local_entries()` に `(size, mtime_ns)` キャッシュを追加。
  - 「キャラクターコード」：文字入力中の `SequenceMatcher` 差分ハイライトへ 150ms デバウンスを導入。
  - 「ログ」：`LogBuffer` の小文字検索キャッシュと非表示時のハイライト遅延、および一括描画抑制を追加。
  - 「ツールボックス -> チームバックアップ」：SHA256 ハッシュキャッシュとバックグラウンドスレッド実行により UI フリーズを解消。
  - 「ローテーション記録」：`media.py` のリングバッファ上限を 320MB→192MB、終了後保持を 60s→30s に削減。

## v3.9.25 (2026-12-14)
- 「キャラクターコード」タブでチームを切り替えた際、右側のキャラタブ・プリセット件数・ポートレートが更新されず重なる不具合を修正し、キャラアイコンを `assets/char_heads/` の完全な `128×128` 画像へ統一しました。
- 「自動攻略」画面のキャラクター選択パネルを初期状態で折りたたみ表示に変更（クリックで展開）。
- カスタム交換コードタスク（`RedeemCodeTask`）の説明文・ステータス・ログ出力を中国語にローカライズしました。

## v3.9.24 (2026-12-14)
- ツールボックスとマルチアカウント設定画面を刷新：ツールボックスに固定ヘッダー `TabStrip('pill')`＋`AnimatedStackedWidget` 切替を導入し、キャッシュ KPI カード・`SettingGroup`/`Switch`・進捗バーを追加、バックアップ一覧を Kit `Table`＋状態ピル化し正常時の権限カードを自動折りたたみ。マルチアカウントカードに順序バッジ・状態ピル・上下並べ替えを追加し、ダイアログ時の重複ヘッダー除去と幅圧縮不具合を修正。
- 「について」「ログ」「ゲームホットキー」「タスク」「スケジュール」「診断」およびオーバーレイ表示を刷新：更新カードとブランドカードを2層構造に再設計し、ログ画面へピル型レベル切替・WARN/ERROR 件数バッジ・最下部ジャンプ配置を導入。ゲームホットキーを3グループ＋キートップ表示へ整理、複数選択設定を丸角チップ化、スケジュールダイアログのネイティブ時刻・チェックボックスを刷新、診断ページへホイール拡大・二行 `ShotDelegate` を追加、Kit `Dialog`/`Popover`/`Toast` に軽量フェード表示を実装。

## v3.9.23 (2026-12-14)
- 「キャラクターコード」タブおよび各種ダイアログの UI を刷新：左側のチーム一覧を Kit Card＋リアルタイム検索＋折りたたみ操作メニュー（エクスポート・アップロード・削除を集約）に整理。右側を角丸ポートレート（`char_heads` 補完対応）、3キャラ `TabStrip` 切替、コード状態ピル、ファイル名・差分行数を表示するインセットエディタへ刷新し、ワークショップダイアログの不要な罫線も整理。

## v3.9.22 (2026-12-14)
- 「自動攻略」タブの UI を刷新：上部に開始/停止ボタンとリアルタイム状態を表示するコックピットカードを新設し、キャラ選択を折りたたみ可能な軽量カード図鑑（共有共鳴チェーンポップオーバー＋折りたたみ時プレビュー）へ変更。編成テーブルを 6 列へ整理し、海墟階層チップとネイティブ `SettingGroup` / `Switch` 設定を導入。
- 「ローテーション再生（跑轴复盘）」タブを洗練：タイムラインとラップバーをライト/ダークのテーマトークンに統一し、角丸ブロック・グラデーション端・再生ヘッドを追加。「此刻」パネルをインセットカードで構造化し、下部ドロワー切替を `TabStrip` + `AnimatedStackedWidget` へアップグレード。

## v3.9.21 (2026-12-14)
- ツールボックスタブのカード/ボタンの枠線を復元（子ウィジェットに伝播するインラインスタイルを削除）。

## v3.9.20 (2026-12-14)
- ツールボックスタブの黒背景を修正（QTabWidget の代わりにアプリ内蔵 TabStrip と透明コンテナを使用）。

## v3.9.19 (2026-12-14)
- 引き換えコード設定ページのレイアウトを修正（狭いウィンドウで説明文が縦並びになる問題）。
- 工坊オフラインミラーとチームバックアップを「ツールボックス」タブに統合、自動周回を「実行」セクションへ、キャラ設定を設定ページに統合。
- Windows トレー通知を診断ログとトレーアイコン代替で強化。

## v3.9.18 (2026-12-14)
- プレイヤー設定の引き換えコードタスクを追加：タスク設定に自分のコードをスペース区切りで入力し、アカウントごとに1回引き換え、オプションでメール報酬を受け取ります。
- 内蔵 ok-script を 3.0.27b2 にアップグレード：クラウドゲームのキャプチャを Playwright から DevTools Protocol に変更し、OpenCV/OpenVINO をミニマルビルドに。Edge 優先は維持。
- Rahai Blocks の報酬ポップアップ再試行修正と coco-ww 自動周回の編隊改善を同期。
- フォーク固有の機能はすべて維持。coco-ww のチームエクスポートカードUIは保留。

## v3.9.17 (2026-12-12)
- 上流 v3.8.21 → v3.8.26 の主要修正を取り込み、内蔵 ok-script を 3.0.19 から 3.0.26 へ更新：RDP セッションでの GPU ドライバー後処理チェックのスキップと非同期化、WGC キャプチャフォールバック競合の修正、自身が開始した Windows 子セッションのみサインアウトする改善、収まらないタブ名の省略記号＋ホバー表示に対応。
- 音骸 YOLO 検出の DirectML 設定と OpenVINO フォールバック、スキルクールタイム暗色文字 OCR フォールバック、育成目標の欠如/達成済み行のスキップ、デイリータスクの再ログイン時ドメイン退出、フェンリコ周回のフィールドワープスキップ、3.8 GalGame の旅開始リトライを関数レベルで移植（面積法協奏検出・キャラコードホットスワップ・トレイ通知は保持）。
- README.md を更新し、独立プロジェクトとして coco-ww および元の上流プロジェクトへの謝辞を明記。

## v3.9.16 (2026-12-10)
- キャラクターの頭像素材を復元（既定 58 枚、スキン/女性漂流者 12 枚、カード 3 枚）。自動周回ページの頭像とゲーム内キャラ一覧の認識が正常化。
- 「自動周回」のチーム選択に「ローカル編成」行を追加。選択するとそのローカル軸も固定され、工坊の高スコア軸に置き換わらない。
- リリース: v* タグの push でポータブル 7z を GitHub Releases に自動ビルド・公開。Python 環境なしで導入可能。

## v3.9.15 (2026-12-10)
- 自動周回は手持ちのローカルコードを優先（ローカル保存 +10、現在有効なカスタム編成はさらに +20）。工坊軸が一段階上の場合のみ置き換え。
- 工坊軸のダウンロードに失敗した場合、同じ編成の別ローカル軸または内蔵コードへフォールバックし、ログに記録。

## v3.9.14 (2026-12-10)
- 自動周回が角色コード工坊のキャッシュ（yamadafz/ok-ww-char-code と okww-toolbox のオフラインミラー）を第 2 の供給元として読み込み、軸カタログが 39 件から 118 件に増加。
- ミラー済みの軸はネットワークなしで導入でき、「ローカルミラー」と表示。

## v3.9.13 (2026-12-10)
- coco-ww の自動編成と自動エンドコンテンツを移植。「自動周回」ページで深塔・海墟・マトリクスに対応。
- キャラ一覧（共鳴チェーン）、おすすめ編成、手動指定、モード別オプション、ワンクリック開始。チームコードは再起動なしで切り替え。
- チームコードは工坊・ローカル編成・内蔵コードから選択可能。

## v3.9.12 (2026-12-10)
- 軸記録を内蔵（coco-ww v2.0.0）：HUD を考慮した切替タイミング診断、A/B 比較、速度調整・スロー・イベントジャンプ・ラップバー付きリプレイ、録画品質の調整。
- 旧形式（0.4 以前）の記録も読み込み可能。

## v3.9.11 (2026-12-07)
- 上流 v3.8.18 → v3.8.21 を同期し、内蔵 ok-script を 3.0.19 に更新。
- 再ロック時の待機、スキル CD OCR のスロット跨ぎ、月カード閾値、活動進捗 100 超え、死亡後の再入場、タイトル画面のアカウントパネルを修正。

## v3.9.10 (2026-11-28)
- トレイ通知設定の 12 文字列を 5 言語に翻訳。中国語 UI で英語が残らないように。

## v3.9.9 (2026-11-28)
- .gitignore が内蔵 ok-script の 16 ファイルを除外していた問題を修正。v3.9.6〜v3.9.8 の新規インストールが起動できず、WebRTC クラウドキャプチャも実際には反映されていなかった。

## v3.9.8 (2026-11-28)
- 拉海洛ブロックスをクラウドゲームに対応（CDP 経由）。PC ウィンドウも前面化も不要。

## v3.9.7 (2026-11-28)
- トレイ通知を追加（タスク開始・完了・中断、イベント別スイッチ付き）。
- 招待出行のループを修正。好感度上限後もボタンが残る場合を「ロック済み」としてスキップ。

## v3.9.6 (2026-11-28)
- 内蔵 ok-script を 3.0.15b2 に更新し、WebRTC クラウドゲームキャプチャを有効化。ブラウザ最小化でも動作。

## v3.9.5 (2026-11-28)
- 上流 v3.8.13 → v3.8.18 を同期。キャラ・タスク修正、12 種のエコー箱テンプレート、子セッションとブラウザキャプチャ設定。

## v3.9.4 (2026-11-23)
- 上流 v3.8.5 → v3.8.13 を同期。修行・GalGame タスクを追加し、デイリー・エコー・拉海洛ブロックスの不具合を修正。

## v3.9.3 (2026-11-20)
- 上流 v3.8.5 を統合。拉海洛ブロックスタスク、マップアイコン重複時のウェイポイント再試行、6 言語の履歴と文言。

## v3.9.2 (2026-11-18)
- キャラクターコード画面の中国語文言（113 件）を復元し、カタログを再コンパイル。

## v3.9.1 (2026-11-18)
- 未公開の ok-script==3.0.6 固定を削除。pip 失敗によるランチャーの v3.8.3 へのロールバックを修正。

## v3.8.26 (2026-12-11)
- ok-script を 3.0.26 に更新しました。ok-ww を終了したときに Windows の子セッションからサインアウトするのは、ok-ww 自身が開始した場合だけになり、OK-Manager と共有している子セッションとその中で動作中のゲームを終了させなくなりました。収まらないタブのラベル（英語 UI のタスク絞り込みタブなど）は、途中で切れずに省略記号で短縮され、マウスを合わせると全体が表示されます。
- README とドキュメント：ok-ww のダウンロードと管理に OK-Manager をおすすめし、現在の UI のアニメーション付きデモを掲載しました。

## v3.8.25 (2026-12-10)
- ok-script を 3.0.24 に更新しました。RDP セッションでは GPU ドライバーの後処理チェックをスキップして非同期で実行し、ウィンドウクラス切り替え時の WGC キャプチャフォールバック競合を修正しました。
- デイリータスク：再ログイン後に秘境・ドメイン内に残っている場合は、デイリー画面を開く前に正しく退出するようにし、ドメイン内からの開始で失敗する問題を修正しました。
- スキルのクールタイム OCR：クールタイムの数字が暗くて読み取れない場合に暗色テキスト用のしきい値へフォールバックし、フォールバック再認識時のスロット境界またぎの誤認識を修正しました。

## v3.8.24 (2026-12-09)
- 3.8 GalGame：イベントホームから離れるまで旅の開始を最大 3 回再試行するようにし、クリックが反応しない際に報酬ページを繰り返し開いたりホーム復帰エラーで停止したりする問題を防ぎました。
- 4C 音骸周回：ドメイン内でフェンリコを周回する際はフィールド用の最寄りボスワープ処理をスキップし、通常のドメイン連続再挑戦フローで進行するようにしました。
- 育成目標：スキル強化素材がすでに目標達成済みで一覧に表示されない場合や必要数を満たしている場合はスキップし、行の欠如や週間回数未認識で停止しないようにしました。
- 音骸 YOLO 検出：`use_openvino` がオフで `onnxruntime` が未導入の場合は警告を出して OpenVINO へフォールバックするようにし、`OnnxYolo8Detect` の DirectML セッション設定と float32 前処理を修正しました。

## v3.8.21 (2026-12-07)
- ok-script を 3.0.19 に更新しました。エクスポートされるログは直近1日分かつ 20 MB 以内に制限され、ログ出力は呼び出し元スレッドの外で実行されます。
- 敵の再ロックオン時にロック操作後すぐ古いフレームで判定してしまう問題を修正し、ロック／解除の繰り返しや月間パス確認の再帰を防ぎました。
- スキルのクールタイム OCR で認識テキストが共鳴スキル・音骸・共鳴解放のスロット境界をまたいだ際に、別のスロットへ誤割り当てされる問題を修正しました。

## v3.8.20 (2026-12-04)
- ok-script を 3.0.18 に更新しました。Windows の子セッションでパスワードなしサインインに対応し、Pynput 入力を使用してゲームウィンドウを最前面に保ちます。
- タスク説明ダイアログのレイアウト、長文のスクロール、テーマに応じたリッチテキストとリンクの表示を改善しました。

## v3.8.19 (2026-12-01)
- オープンワールドでの音骸周回は、チームの復活後に再開します。自動会話は復活確認を閉じず、周回タスクが復活処理を行えるようにします。
- デイリータスクは100を超える活躍度を認識します。育成目標を選択したとき、アプリの表示言語が簡体字中国語以外なら無音区の周回に切り替えます。
- 複数アカウント設定で、ゲームのタイトル画面からアカウントパネルを開けるようになりました。
- ゲーム内メール画面を月パスのポップアップと誤認する問題を修正しました。
- ok-script を 3.0.17 に更新しました。オーバーレイが時々表示されない問題を修正し、Windows の子セッションが入れ子になるのを防ぎ、`--resize` で指定したウィンドウサイズを実行中ずっと維持します。

## v3.8.18 (2026-11-27)
- デイリータスク：デイリー活躍度が 100 未満のときにバッグから音骸ボックスを 1 個使用して報酬を受け取る任意設定「音骸ボックスでデイリー用の音骸を獲得」（デフォルトオフ）を追加しました（簡体字中国語・繁体字中国語・英語のゲーム UI に対応）。
- 自動戦闘：Lily の睡眠状態からの交代時の停滞や戦闘終了後に睡眠中の Lily へ戻る問題を修正し、2 種類の重撃形態と押し直しに対応しました。交代中の協奏誤判定や古い戦闘チェックによる停滞も修正しました。
- 「3.8 拉海洛方块·逆转」：4 トレイのステージで探索状態を制限し 3 秒の上限を設けることで、配置計算が長時間止まらないようにしました。

## v3.8.17 (2026-11-27)
- 子セッション：ゲーム画面がポップアップやツールチップを覆う問題を修正し、再接続をより安定させ、ウィンドウがバックグラウンドのときはゲームをミュートするようにしました（ok-script 3.0.15b2）。

## v3.8.16 (2026-11-26)
- 新オプション：PC 版ゲームを Windows の子セッションで実行できるようになり、タスクがあなたのマウスやキーボードを動かさなくなります（ok-script 3.0.15b1、ベータ版）。
- インストーラーとポータブル版アーカイブのサイズが小さくなりました。

## v3.8.15 (2026-11-25)
- 繁体字中国語の画面で OCR エラーが繰り返し発生する問題を修正し、認識した文字を簡体字に変換する機能を復旧しました。
- ゲームへのログインがタイムアウトすると、スケジュール実行を終了します。復活時は信号塔への移動完了をより長く待つようになりました。
- 秘境の再挑戦で次の開始表示が出ない場合は、ガイドから入り直して周回を続けられるようになりました。
- 自動戦闘で協奏エネルギーをより正確に読み取り、スキルが発動しない場合の待ち時間やサポート同士の交代を減らしました。Suisui の共鳴スキル後に余分な交代が発生する問題も修正しました。
- 自動戦闘の交代判断で Lily の睡眠時間を考慮し、OCR でショートカットを検出するときもマウスボタンのカスタム割り当てを保持します。

## v3.8.14 (2026-11-24)

- クラウド版：ブラウザウィンドウではなくゲームの映像ストリームから直接画面を取得するようになり、ブラウザを最小化してもキャプチャが続きます（ok-script 3.0.13）。
- クラウド版：ブラウザの起動に失敗した後も、ok-ww を再起動せずに再開できるようになりました（ok-script 3.0.12）。
- タスクがエラーで停止したとき、待機直後のエラーでもスクリーンショットを保存し、`screenshots/error/` に `error_DailyTask_CannotFindException` のような名前で保存するようになりました（ok-script 3.0.11）。
- 「3.8 拉海洛方块·逆转」：配置プレビューが一致しないたびにスクリーンショットを保存しなくなりました。再試行と警告ログは従来どおりです。

## v3.8.13 (2026-11-23)

- 「3.8 拉海洛方块·逆转」：予測より多くのブロックが消えるステージ（爆破ブロック、故障ブロック）で中断しなくなりました。
- 「3.8 拉海洛方块·逆转」：新ステージで盤面に重なる仕組みの説明を閉じ、ピース枠が4つある盤面を認識するようになりました。
- 「3.8 拉海洛方块·逆转」：盤面の上枠が数ピクセル上下にずれていても認識できるようになりました。

## v3.8.12 (2026-11-22)

- デイリータスクをタスクリストの先頭に戻しました。
- コマンドラインの説明を、リストの番号ではなくタスクのクラス名で起動する方法（例: `-t DailyTask -e`）に変更し、よく使うタスクのクラス名を一覧にしました。

## v3.8.11 (2026-11-22)

- 下記の v3.8.10 の変更を公開します（v3.8.10 は正式リリースされませんでした）。ユーザー向けの追加変更はありません。

## v3.8.10 (2026-11-22)

- 手動タスク「育成素材周回」を追加しました。ガイドブックの育成目標に従い、エコーセットの悪夢の巣をクリア（結晶波片は消費しません）し、共鳴者の突破素材とスキル素材を優先して周回（スキル素材の週 3 回の受け取り制限に従います）、残りの結晶波片でエコーセットの無音区を周回します。簡体字中国語のゲーム UI と 16:9 のみ対応です。
- 「📅 デイリータスク」の「周回対象」に「育成目標」を追加しました。「育成素材周回」タスクの設定で周回します。
- ログタブに「ログをエクスポート」ボタンを追加しました（ok-script 3.0.10）。

## v3.8.9 (2026-11-20)

- 「3.8 GalGame」タスクが追加の初回チュートリアルで止まる問題を修正しました（「点击【档案存储】」案内、「疲劳」の複数ページヘルプポップアップ、およびスケジュールタブ切り替え時に表示される特別依頼チュートリアルに対応）。

## v3.8.8 (2026-11-20)

- 「3.8 GalGame」タスクが初回のスケジュール休憩チュートリアル（「执行【休息】类行为后，会【减少】疲劳」）で止まる問題を修正し、イベント報酬ページを開く際に「档案管理」画面が重なった場合は先に閉じて再試行するようにしました。

## v3.8.7 (2026-11-20)

- 「3.8 GalGame」タスクでメニュー切り替えアニメーション中にイベント報酬ページを開けない、または戻れない問題を修正しました。
- デイリータスクの実行順を変更し、スタミナ消費後に悪夢の巣を実行するようにしました。無音区の報酬を受け取った場合は、先にデイリー報酬を受け取ってから悪夢の巣を実行します。
- 無音区周回を改善し、戦闘継続中で報酬を受け取れない場合は同じエリアで戦闘を再開し、文字認識で「再挑戦」ボタンを特定（認識できない場合は既定座標へフォールバック）するようにしました。

## v3.8.6 (2026-11-20)

- 簡体字中国語クライアント向けに、デイリー活動へ「3.8 GalGame」タスクを追加しました。イベント「第二索拉：未名之梦」のページから開始すると、学期を進めて受け取り可能なイベント報酬を受け取ります。

## v3.8.5 (2026-11-20)

- デイリー活動の先頭に、Windows PC 版の簡体字中国語専用タスク「3.8 拉海洛方块·逆转」を追加しました。イベントのステージ一覧を開き、ゲームウィンドウを最前面にしてください。解放済みで未クリアの難易度に挑戦し、クリアするたびに一覧へ戻ります。
- 固定された灰色のブロックが四隅にある 4500 点ステージを含め、トレイが 2 つまたは 3 つの盤面に対応しました。各ブロックを置く前に配置プレビューを確認します。
- マップのアイコンが重なって復活時のワープが中断する問題を修正しました。最寄りのワープポイントを使えない場合は、近くの別のポイントを試します。

## v3.8.5-beta.2 (2026-11-18)

- メンテナンスリリース：GitHub リリースノートの生成方法を更新しました。ユーザー向けの追加変更はありません。

## v3.8.4 (2026-11-18)

- 1080p のブラウザ版クラウドゲームへの対応を復元しました。Edge を優先し、HDR ディスプレイでのキャプチャの色を修正しました。
- クラウドゲームの戦闘中のターゲットと HP バーの認識を改善しました。長いアクションバーや、圧縮の影響を受けた残り HP の少ないバーにも対応します。
- クラウドゲームの切断ダイアログ（エラー 1020、4012）からの復帰処理を追加しました。

## v3.8.3 (2026-11-15)

- 入力方式としてPynputを選択できるようにしました。デフォルトは引き続きPostMessageです。

## v3.8.2 (2026-11-15)

- 文字認識をPP-OCRv6 smallモデルに更新しました。

## v3.8.1 (2026-11-14)

- コマンドライン（`-t`/`-e`）から開始したタスクがゲーム起動後に実行されない問題を修正しました。
- ドロップダウンメニューとタスクリストの絞り込みをよりスムーズにしました。

## v3.8.0-beta.1 (2026-11-12)

- Lilyの自動戦闘を追加しました。
- 緋雪の別衣装認識を追加しました。
- 深塔の再挑戦時に表示される場合があるキャラクター紹介を自動で閉じるようにしました。
- 更新内容を選択中のUI言語で表示し、翻訳がない場合は英語で表示するようにしました。
- スタンドアロンのPyAppify更新マネージャーを追加しました。

## v3.7.20 (2026-11-11)

- ポータブル版のアーカイブを追加しました。
- 更新リポジトリに最新30バージョンのみを保持するようにしました。
- 統合された複数アカウントUIの個別設定を追加しました。
- ザンニーの自動戦闘の問題を修正しました。
- 編成画面からの挑戦開始の問題を修正しました。
- ポータブル版をインストーラーとコード署名なしで配布するようにしました。

## v3.7.20-beta.8 (2026-11-11)

- ポータブル版をインストーラーとコード署名なしで配布するようにしました。

## v3.7.20-beta.7 (2026-11-11)

- 中国サーバー向けポータブル版をMirrorChyan経由で配布するようにしました。

## v3.7.20-beta.6 (2026-11-11)

- 統合された複数アカウントUIの個別設定を追加しました。
- ザンニーの自動戦闘の問題を修正しました。
- 編成画面からの挑戦開始の問題を修正しました。

## v3.7.20-beta.5 (2026-11-10)

- 更新リポジトリに最新30バージョンのみを保持するようにしました。

## v3.7.20-beta.4 (2026-11-10)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.20-beta.3 (2026-11-10)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.20-beta.2 (2026-11-10)

- ポータブル版のアーカイブを追加しました。

## v3.7.20-beta.1 (2026-11-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.19 (2026-11-05)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.18 (2026-11-04)

- ゲーム終了後にのみアプリの更新を確認するようにしました。

## v3.7.17 (2026-11-04)

- 旧複数アカウント設定タブを削除しました。
- 支援リンクを削除しました。

## v3.7.16 (2026-11-04)

- UI内のダウンロードとコミュニティリンクを削除しました。
- ソースからのインストール手順を更新しました。

## v3.7.15 (2026-11-04)

- 旧キャラクターコードタブを削除しました。

## v3.7.14 (2026-11-04)

- キャラクターの自動戦闘を改善しました。
- キャラクター認識を改善しました。
- 自動回収中の心の鍵への誤操作防止の問題を修正しました。
- ダウンロードリンクを更新しました。
- タスクのグループ化とテーマ対応ゲームアイコンを備えたQt UIを追加しました。
- 会話スキップのアイコンを更新しました。

## v3.7.14-beta.7 (2026-11-03)

- 会話スキップのアイコンを更新しました。

## v3.7.14-beta.6 (2026-11-03)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.14-beta.5 (2026-11-03)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.14-beta.4 (2026-11-03)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.14-beta.3 (2026-11-03)

- タスクのグループ化とテーマ対応ゲームアイコンを備えたQt UIを追加しました。

## v3.7.14-beta.2 (2026-11-01)

- ダウンロードリンクを更新しました。

## v3.7.14-beta.1 (2026-11-01)

- キャラクターの自動戦闘を改善しました。
- キャラクター認識を改善しました。
- 自動回収中の心の鍵への誤操作防止の問題を修正しました。

## v3.7.13 (2026-10-30)

- 無音消去の前提完了後の最終挑戦とスコア更新を追加しました。
- 開始表示が消えた後の深塔の戦闘検出の問題を修正しました。

## v3.7.13-beta.1 (2026-10-29)

- 開始表示が消えた後の深塔の戦闘検出の問題を修正しました。

## v3.7.12 (2026-10-28)

- 無音消去の自動化を追加しました。
- ウルトラワイド画面での穗穗のHUD認識の問題を修正しました。
- 単発戦闘タスク再開前の状態リセットの問題を修正しました。
- 自動回収中の心の鍵への誤操作防止の問題を修正しました。
- インポート後のチーム説明表示を追加しました。
- 現在のチームの検出とエクスポートを追加しました。
- ロココの自動戦闘を改善しました。

## v3.7.12-beta.2 (2026-10-28)

- 単発戦闘タスク再開前の状態リセットの問題を修正しました。
- 自動回収中の心の鍵への誤操作防止の問題を修正しました。
- インポート後のチーム説明表示を追加しました。
- 現在のチームの検出とエクスポートを追加しました。
- ロココの自動戦闘を改善しました。

## v3.7.12-beta.1 (2026-10-27)

- 無音消去の自動化を追加しました。
- ウルトラワイド画面での穗穗のHUD認識の問題を修正しました。

## v3.7.11 (2026-10-25)

- ゲームリソース品質の自動検出を追加しました。
- ヒーラー2人編成でのアタッカー選択の問題を修正しました。
- アカウント別のタスク設定を追加しました。
- 凌陽、アールト、灯灯、秧秧の自動戦闘を追加しました。
- 色付きスキップアイコンとウルトラワイドの任務確認の問題を修正しました。

## v3.7.11-beta.3 (2026-10-25)

- 色付きスキップアイコンとウルトラワイドの任務確認の問題を修正しました。

## v3.7.11-beta.2 (2026-10-24)

- アカウント別のタスク設定を追加しました。
- 凌陽、アールト、灯灯、秧秧の自動戦闘を追加しました。

## v3.7.11-beta.1 (2026-10-23)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.10 (2026-10-23)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.9 (2026-10-23)

- ワークショップのアクセスエラーと古いダウンロードリンクの問題を修正しました。

## v3.7.8 (2026-10-23)

- カスタムチームのワークショップを更新しました。

## v3.7.7 (2026-10-22)

- Suomingの自動戦闘を追加しました。

## v3.7.6 (2026-10-21)

- HDRとAuto HDRのキャプチャ方式を追加しました。
- 卦象ゲージに応じた卜霊の強化重撃の終了を改善しました。
- 無効化または再起動後の自動戦闘状態リセットの問題を修正しました。
- キャラクター名とタスク名の翻訳を更新しました。
- ヒーラーの出場時間と交代優先度を改善しました。
- 長いチーム説明のスクロールを追加しました。

## v3.7.5 (2026-10-08)

- 音骸回収の移動前のカメラ方向調整を改善しました。
- サポート2人編成での変奏なしのエイメス出場の問題を修正しました。
- モーニエの飛行状態を吹き飛ばしと誤認する現象の問題を修正しました。
- 戦闘中の索敵、クールタイム判定と交代を改善しました。
- Hsinの自動戦闘を改善しました。

## v3.7.4 (2026-10-05)

- コスト4のボス音骸周回の問題を修正しました。
- 漂泊者・電導の自動戦闘を追加しました。
- 日課後の音骸毎時獲得数の統計の問題を修正しました。

## v3.7.3 (2026-10-03)

- 音骸の一括強化を更新しました。
- キャラクター死亡後の周回再開の問題を修正しました。
- 特殊なナイトメアボスへの直接移動を追加しました。
- ナイトメア集落の周回の問題を修正しました。

## v3.7.2 (2026-10-03)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.7.1 (2026-10-01)

- 設定されたゲーム起動引数を更新しました。
- 無音区の周回を更新しました。
- Hsinの自動戦闘を追加しました。

## v3.7.0 (2026-10-01)

- ゲーム3.7との互換性を更新しました。
- 複数アカウントのログインと切り替えの問題を修正しました。
- シャコンヌの自動戦闘の問題を修正しました。
- インポート済みコードと内蔵コードの切り替えを追加しました。
- 会話の確認ボタン検出の問題を修正しました。
- ワークショップのチーム閲覧、検索、インポートを追加しました。
- 全アカウントの日課完了後の結果判定の問題を修正しました。

## v3.6.9-beta.1 (2026-09-25)

- 会話の確認ボタン検出の問題を修正しました。
- ワークショップのチーム閲覧、検索、インポートを追加しました。
- 全アカウントの日課完了後の結果判定の問題を修正しました。

## v3.6.8 (2026-09-11)

- 景燃の自動戦闘を追加しました。
- ザンニー、フィービー、漂泊者の自動戦闘を更新しました。

## v3.6.7 (2026-09-06)

- ルーシー、レベッカ、モーニエの自動戦闘を改善しました。
- ソラガイドの表示と操作の問題を修正しました。
- 意図しないマウス移動の防止を改善しました。
- 凌陽の自動戦闘を追加しました。
- キャラクター認識を追加しました。
- 自動ログインを改善しました。

## v3.6.7-beta.2 (2026-09-05)

- 凌陽の自動戦闘を追加しました。
- キャラクター認識を追加しました。

## v3.6.7-beta.1 (2026-08-29)

- ルーシー、レベッカ、モーニエの自動戦闘を改善しました。
- ソラガイドの表示と操作の問題を修正しました。
- 意図しないマウス移動の防止を改善しました。

## v3.6.6 (2026-08-27)

- ワークショップのチームURL処理の問題を修正しました。

## v3.6.6-beta.1 (2026-08-25)

- ワークショップのチームURL処理の問題を修正しました。

## v3.6.5 (2026-08-24)

- ソラガイドの表示と操作の問題を修正しました。
- Qingxiao、ザンニー、フィービー、漂泊者の自動戦闘を改善しました。

## v3.6.4 (2026-08-21)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.6.3 (2026-08-21)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.6.2 (2026-08-20)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.6.1 (2026-08-20)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.6.0 (2026-08-20)

- ゲーム3.6との互換性を更新しました。
- Qingxiaoの自動戦闘を追加しました。
- カスタムチームの管理を改善しました。
- カスタムチームの削除を追加しました。
- カスタムチームフォルダーの読み取り失敗の問題を修正しました。
- 漂泊者・気動の初期化の問題を修正しました。
- 音骸の一括合成を更新しました。
- 編成画面からの挑戦開始を改善しました。

## v3.5.32 (2026-08-18)

- カスタムチームのワークショップを追加しました。
- 音骸未回収時のナイトメア集落再試行を追加しました。
- ダウンロードリンクを更新しました。
- カスタムチームの管理を改善しました。
- DLL不足による起動失敗の問題を修正しました。

## v3.5.32-beta.2 (2026-08-18)

- カスタムチームの管理を改善しました。

## v3.5.32-beta.1 (2026-08-18)

- カスタムチームのワークショップを追加しました。
- 音骸未回収時のナイトメア集落再試行を追加しました。
- ダウンロードリンクを更新しました。

## v3.5.31 (2026-08-17)

- ランチャーを更新しました。
- アプリの起動の問題を修正しました。

## v3.5.30 (2026-08-17)

- アプリのUIを改善しました。

## v3.5.29 (2026-08-17)

- 旧ランチャー経由の更新確認を停止しました。

## v3.5.28 (2026-08-17)

- レベル90の週ボス選択を追加しました。
- ザンニー、フィービー、漂泊者の自動戦闘を改善しました。
- 複数解像度での音骸強化を追加しました。
- 21:9画面での音骸合成を追加しました。
- ヒーラーの変奏待ちによるエイメスの停止の問題を修正しました。
- カスタムタスクの標準有効化を追加しました。
- ダウンロードリンクを更新しました。
- ソースからのインストール手順を更新しました。
- ザンニー、フィービーの自動戦闘を改善しました。
- ポータブル版のダウンロードサイズを改善しました。
- ランチャー内の公式サイトリンクを追加しました。

## v3.5.28-beta.9 (2026-08-16)

- ランチャー内の公式サイトリンクを追加しました。

## v3.5.28-beta.8 (2026-08-16)

- ポータブル版のダウンロードサイズを改善しました。

## v3.5.28-beta.7 (2026-08-16)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.28-beta.6 (2026-08-16)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.28-beta.5 (2026-08-10)

- ザンニー、フィービーの自動戦闘を改善しました。

## v3.5.28-beta.4 (2026-08-09)

- カスタムタスクの標準有効化を追加しました。
- ダウンロードリンクを更新しました。
- ソースからのインストール手順を更新しました。

## v3.5.28-beta.3 (2026-08-08)

- ヒーラーの変奏待ちによるエイメスの停止の問題を修正しました。

## v3.5.28-beta.2 (2026-08-08)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.28-beta.1 (2026-08-08)

- レベル90の週ボス選択を追加しました。
- ザンニー、フィービー、漂泊者の自動戦闘を改善しました。
- 複数解像度での音骸強化を追加しました。
- 21:9画面での音骸合成を追加しました。

## v3.5.27 (2026-08-06)

- ウルトラワイド画面での楽園自動化を追加しました。
- エイメス、ダーニャ、千咲の自動戦闘を改善しました。
- エイメス、ダーニャ、Suisuiの自動戦闘を改善しました。
- 戦闘前のヒーラーへの交代を追加しました。

## v3.5.27-beta.5 (2026-08-05)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.27-beta.4 (2026-08-05)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.27-beta.3 (2026-08-05)

- ウルトラワイド画面での楽園自動化を追加しました。
- エイメス、ダーニャ、千咲の自動戦闘を改善しました。
- エイメス、ダーニャ、Suisuiの自動戦闘を改善しました。
- 戦闘前のヒーラーへの交代を追加しました。

## v3.5.26-beta.1 (2026-08-04)

- ウルトラワイド画面での楽園自動化を追加しました。
- エイメス、ダーニャ、千咲の自動戦闘を改善しました。

## v3.5.25 (2026-08-03)

- Suisuiの自動戦闘を改善しました。
- 21:9画面への対応を追加しました。
- 21:9画面への対応を改善しました。
- 21:9画面でのログインを追加しました。
- 長押し交代によるエイメスの重撃ループの問題を修正しました。
- 秧秧の新形態の自動戦闘を改善しました。
- アプリのUIを改善しました。

## v3.5.25-beta.11 (2026-08-02)

- 秧秧の新形態の自動戦闘を改善しました。

## v3.5.25-beta.10 (2026-08-02)

- 長押し交代によるエイメスの重撃ループの問題を修正しました。

## v3.5.25-beta.9 (2026-08-02)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.25-beta.8 (2026-08-02)

- 21:9画面でのログインを追加しました。

## v3.5.25-beta.7 (2026-08-01)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.25-beta.6 (2026-08-01)

- 21:9画面への対応を改善しました。

## v3.5.25-beta.5 (2026-07-31)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.25-beta.4 (2026-07-31)

- Suisuiの自動戦闘を改善しました。
- 21:9画面への対応を追加しました。

## v3.5.24-beta.3 (2026-07-31)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.24-beta.2 (2026-07-31)

- 21:9画面への対応を追加しました。

## v3.5.24-beta.1 (2026-07-30)

- Suisuiの自動戦闘を改善しました。

## v3.5.23 (2026-07-30)

- Suisuiの自動戦闘を改善しました。
- 秧秧の新形態の自動戦闘を改善しました。

## v3.5.22 (2026-07-30)

- 無音区の周回の問題を修正しました。

## v3.5.21 (2026-07-30)

- 秧秧の新形態の自動戦闘の問題を修正しました。
- Suisuiの自動戦闘を追加しました。
- Suisuiの自動戦闘を改善しました。
- ナイトメアの巣の周回を改善しました。

## v3.5.20 (2026-07-29)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.19 (2026-07-27)

- 挑戦開始を妨げるポップアップの問題を修正しました。
- 日課設定の誤りの通知を追加しました。
- 週間の楽園タスクの問題を修正しました。
- 旧自動ローグライクタスクを削除しました。

## v3.5.19-beta.1 (2026-07-26)

- 挑戦開始を妨げるポップアップの問題を修正しました。
- 日課設定の誤りの通知を追加しました。

## v3.5.18 (2026-07-26)

- ランチャーを更新しました。
- 日課の実行を改善しました。

## v3.5.17 (2026-07-25)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.5.16 (2026-07-25)

- アプリ初回実行時のゲーム起動を追加しました。

## v3.5.15 (2026-07-25)

- 日課完了後のコスト4ボス周回を追加しました。
- 日課のスタミナ消費前にナイトメアの巣を周回するようにしました。
- ナイトメアの巣の周回の問題を修正しました。

## v3.5.15-beta.2 (2026-07-24)

- 日課のスタミナ消費前にナイトメアの巣を周回するようにしました。

## v3.5.15-beta.1 (2026-07-24)

- 日課完了後のコスト4ボス周回を追加しました。

## v3.5.14 (2026-07-24)

- 破棄指定の音骸が1000個を超えた場合の自動合成を追加しました。

## v3.5.13 (2026-07-24)

- ランチャー内のアプリアイコンの問題を修正しました。

## v3.5.12 (2026-07-23)

- ランチャー内のアプリアイコンを追加しました。

## v3.5.11 (2026-07-23)

- 日課の音骸目標達成後のナイトメア退出を改善しました。
- フィービー、ザンニーの自動戦闘の問題を修正しました。
- キャラクターの形態名と派生名を更新しました。
- 会話と任務のスキップの問題を修正しました。
- スタミナ240未満での日課周回の問題を修正しました。
- アプリのUIを改善しました。
- キャラクターの形態名と派生名の問題を修正しました。
- 週間の楽園タスクを改善しました。

## v3.5.11-beta.3 (2026-07-22)

- 日課の音骸目標達成後のナイトメア退出を改善しました。
- フィービー、ザンニーの自動戦闘の問題を修正しました。
- キャラクターの形態名と派生名を更新しました。
- 会話と任務のスキップの問題を修正しました。
- スタミナ240未満での日課周回の問題を修正しました。
- アプリのUIを改善しました。

## v3.5.10-beta.2 (2026-07-22)

- 会話と任務のスキップの問題を修正しました。
- スタミナ240未満での日課周回の問題を修正しました。

## v3.5.10-beta.1 (2026-07-20)

- 日課の音骸目標達成後のナイトメア退出を改善しました。
- フィービー、ザンニーの自動戦闘の問題を修正しました。
- キャラクターの形態名と派生名を更新しました。

## v3.5.9 (2026-07-18)

- ザンニー、フィービー、ショアキーパーの自動戦闘を改善しました。

## v3.5.8 (2026-07-17)

- 指定したコスト4ボスへの直接移動を改善しました。
- ナイトメアの巣の周回を改善しました。

## v3.5.7 (2026-07-14)

- ナイトメアの巣の周回の問題を修正しました。

## v3.5.6 (2026-07-14)

- ナイトメアの巣の周回を更新しました。
- ナイトメア集落の周回を更新しました。

## v3.5.5 (2026-07-12)

- 編成画面からの挑戦開始を改善しました。

## v3.5.4 (2026-07-12)

- ゲーム3.5の新衣装認識を追加しました。

## v3.5.3 (2026-07-12)

- 署名付きWindows実行ファイルを追加しました。

## v3.5.2 (2026-07-11)

- ソラガイドの表示と操作を改善しました。
- 編成画面からの挑戦開始を改善しました。
- キャラクター認識の問題を修正しました。

## v3.5.1 (2026-07-11)

- ナイトメアの巣の周回を更新しました。
- キャラクター名とタスク名の翻訳を更新しました。
- 自動ログインを改善しました。

## v3.5.0 (2026-07-10)

- 秧秧の新形態の自動戦闘を追加しました。
- 無音区の周回を更新しました。
- 予備スタミナの使用の問題を修正しました。
- 楽園の挑戦失敗後の復帰を改善しました。
- キャラクター交代を改善しました。

## v3.4.18-beta.1 (2026-07-07)

- 楽園の挑戦失敗後の復帰を改善しました。
- キャラクター交代を改善しました。

## v3.4.17 (2026-07-01)

- 緋雪、ルシラー、ヴェリーナ、ルーシー、レベッカの自動戦闘を改善しました。
- ザンニー、フィービーの自動戦闘の問題を修正しました。
- 週間の楽園タスクの問題を修正しました。

## v3.4.16 (2026-06-30)

- 日課の移動処理を改善しました。
- 週間の楽園タスクを改善しました。

## v3.4.15 (2026-06-28)

- 複数アカウントのログインと切り替えの問題を修正しました。
- 緋雪、ルシラーの自動戦闘を改善しました。

## v3.4.14 (2026-06-26)

- レベッカの自動戦闘の問題を修正しました。
- ヴェリーナの自動戦闘を改善しました。

## v3.4.13 (2026-06-25)

- 壁登り中の誤った戦闘判定の問題を修正しました。
- 週間の楽園タスクを改善しました。

## v3.4.12 (2026-06-25)

- リンネーの自動戦闘の問題を修正しました。
- 緋雪、ルシラーの自動戦闘を改善しました。
- 楽園の報酬選択の問題を修正しました。

## v3.4.11 (2026-06-24)

- 週間の楽園タスクを改善しました。
- 復活用移動前のマップ表示を改善しました。
- リンネー、卜霊の自動戦闘を改善しました。
- キャラクター名とタスク名の翻訳を更新しました。

## v3.4.10 (2026-06-22)

- レベッカの自動戦闘を追加しました。
- ルーシー、ルシラーの自動戦闘を改善しました。
- キャラクター用ユーティリティキー設定の問題を修正しました。

## v3.4.10-beta.1 (2026-06-21)

- レベッカの自動戦闘を追加しました。
- ルーシー、ルシラーの自動戦闘を改善しました。

## v3.4.9 (2026-06-21)

- 戦闘状態の検出の問題を修正しました。
- キャラクター名とタスク名の翻訳を更新しました。

## v3.4.8 (2026-06-19)

- ルシラーの自動戦闘を改善しました。
- キャラクター交代を改善しました。
- ルシラー、緋雪の自動戦闘を改善しました。
- ソラガイドのカスタムキー設定を追加しました。
- ナイトメアの巣の周回の問題を修正しました。
- 週間の楽園タスクの問題を修正しました。
- 復活用移動前のマップ表示の問題を修正しました。
- ルーシーの自動戦闘を追加しました。
- キャラクターの自動戦闘を改善しました。
- キャラクター認識の問題を修正しました。

## v3.4.8-beta.4 (2026-06-18)

- 週間の楽園タスクの問題を修正しました。
- 復活用移動前のマップ表示の問題を修正しました。

## v3.4.8-beta.3 (2026-06-18)

- ソラガイドのカスタムキー設定を追加しました。
- ナイトメアの巣の周回の問題を修正しました。

## v3.4.8-beta.2 (2026-06-18)

- キャラクター交代を改善しました。
- ルシラー、緋雪の自動戦闘を改善しました。

## v3.4.8-beta.1 (2026-06-18)

- ルシラーの自動戦闘を改善しました。

## v3.4.7 (2026-06-16)

- 無音区の周回の問題を修正しました。
- 日課の実行の問題を修正しました。
- ルシラーの自動戦闘を追加しました。
- キャラクター死亡後の周回再開の問題を修正しました。
- ソラガイドの表示と操作の問題を修正しました。
- 週間の楽園タスクを追加しました。
- ゲーム内メッセージのスキップを更新しました。
- 選択したキャラクターコードモードの保存を追加しました。
- エイメス、緋雪の自動戦闘を改善しました。
- フローヴァ、ショアキーパーの自動戦闘を改善しました。
- ルシラーの自動戦闘を追加しました。
- ヴェリーナ、カルテジア、リンネーの自動戦闘を改善しました。
- 日課完了後の残りスタミナ消費を追加しました。

## v3.4.7-beta.9 (2026-06-16)

- 日課完了後の残りスタミナ消費を追加しました。

## v3.4.7-beta.8 (2026-06-16)

- ルシラーの自動戦闘を追加しました。
- ヴェリーナ、カルテジア、リンネーの自動戦闘を改善しました。

## v3.4.7-beta.7 (2026-06-15)

- 週間の楽園タスクを追加しました。
- フローヴァ、ショアキーパーの自動戦闘を改善しました。

## v3.4.7-beta.6 (2026-06-15)

- ゲーム内メッセージのスキップを更新しました。
- 選択したキャラクターコードモードの保存を追加しました。
- エイメス、緋雪の自動戦闘を改善しました。

## v3.4.7-beta.5 (2026-06-14)

- 週間の楽園タスクを改善しました。

## v3.4.7-beta.4 (2026-06-14)

- 週間の楽園タスクを追加しました。

## v3.4.7-beta.3 (2026-06-14)

- ソラガイドの表示と操作の問題を修正しました。

## v3.4.7-beta.2 (2026-06-14)

- ルシラーの自動戦闘を追加しました。
- キャラクター死亡後の周回再開の問題を修正しました。

## v3.4.7-beta.1 (2026-06-12)

- 無音区の周回の問題を修正しました。
- 日課の実行の問題を修正しました。

## v3.4.6 (2026-06-11)

- アプリ起動後にランチャーを自動で閉じるようにしました。

## v3.4.5-beta.2 (2026-06-11)

- アプリ起動後にランチャーを自動で閉じるようにしました。

## v3.4.5-beta.1 (2026-06-11)

- アプリ起動後にランチャーを自動で閉じるようにしました。

## v3.4.4 (2026-06-10)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.4.3 (2026-06-10)

- 日課の実行の問題を修正しました。

## v3.4.2 (2026-06-09)

- 日課の活躍度報酬回収の問題を修正しました。

## v3.4.1 (2026-06-09)

- 日課の実行の問題を修正しました。
- 挑戦へのファストトラベルの問題を修正しました。
- ソラガイドの表示と操作を更新しました。

## v3.4.0 (2026-06-09)

- ゲーム3.4との互換性を更新しました。
- ソラガイドの表示と操作を更新しました。
- グローバルサーバーのログインウィンドウの問題を修正しました。

## v3.3.81-beta.1 (2026-06-06)

- グローバルサーバーのログインウィンドウの問題を修正しました。

## v3.3.80 (2026-06-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.79 (2026-06-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.78 (2026-06-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.77 (2026-06-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.76 (2026-06-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.75 (2026-06-06)

- グローバルサーバーのログインウィンドウの問題を修正しました。
- 日課の実行の問題を修正しました。
- ランチャーを更新しました。
- カスタムキャラクターコードの編集画面を改善しました。
- キャラクター名とタスク名の翻訳を改善しました。
- 報酬2倍イベント中のファストトラベルの問題を修正しました。
- PATH環境変数がない場合の起動の問題を修正しました。

## v3.3.75-beta.6 (2026-06-05)

- PATH環境変数がない場合の起動の問題を修正しました。

## v3.3.75-beta.5 (2026-06-05)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.75-beta.4 (2026-06-05)

- カスタムキャラクターコードの編集画面を改善しました。
- キャラクター名とタスク名の翻訳を改善しました。
- 報酬2倍イベント中のファストトラベルの問題を修正しました。

## v3.3.75-beta.3 (2026-06-05)

- ランチャーを更新しました。

## v3.3.75-beta.2 (2026-06-05)

- 日課の実行の問題を修正しました。

## v3.3.75-beta.1 (2026-06-05)

- グローバルサーバーのログインウィンドウの問題を修正しました。

## v3.3.74 (2026-06-05)

- 署名付きWindows実行ファイルを更新しました。

## v3.3.73 (2026-06-04)

- 署名付きWindows実行ファイルを追加しました。

## v3.3.72 (2026-06-03)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.71 (2026-06-03)

- カスタムキャラクターコードの編集画面を追加しました。

## v3.3.70 (2026-06-03)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.69 (2026-06-01)

- 千咲の自動戦闘を改善しました。
- アプリのUIを改善しました。

## v3.3.68 (2026-06-01)

- 半自動のローグライクタスクの問題を修正しました。

## v3.3.67 (2026-06-01)

- 自動ログインの問題を修正しました。
- 日課の実行を改善しました。

## v3.3.66 (2026-05-31)

- 月パス報酬の処理の問題を修正しました。
- 自動ログインの問題を修正しました。

## v3.3.65 (2026-05-30)

- 緋雪の自動戦闘の問題を修正しました。
- コスト4のボス音骸周回を改善しました。

## v3.3.64 (2026-05-30)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.63 (2026-05-30)

- ランチャーを更新しました。

## v3.3.62 (2026-05-30)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.61 (2026-05-30)

- 更新内容の表示を追加しました。

## v3.3.60 (2026-05-30)

- 日課の移動処理の問題を修正しました。
- ユーノの自動戦闘を改善しました。
- 日課完了後の終了の問題を修正しました。

## v3.3.59 (2026-05-28)

- リンネーの自動戦闘を改善しました。

## v3.3.58 (2026-05-28)

- フローヴァの自動戦闘の問題を修正しました。

## v3.3.57 (2026-05-28)

- キャラクター交代の問題を修正しました。
- 戦闘中の索敵、クールタイム判定と交代を改善しました。

## v3.3.56 (2026-05-26)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.55 (2026-05-26)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.54 (2026-05-26)

- フローヴァの自動戦闘を改善しました。

## v3.3.53 (2026-05-26)

- アプリの起動の問題を修正しました。

## v3.3.52 (2026-05-26)

- 設定からのゲームUID非表示を追加しました。

## v3.3.51 (2026-05-25)

- NVIDIAグラフィック設定の案内を更新しました。
- ナイトメアの巣の周回の問題を修正しました。

## v3.3.50 (2026-05-24)

- NVIDIAグラフィック設定の案内を更新しました。
- キャラクターの自動戦闘を改善しました。

## v3.3.49 (2026-05-24)

- キャラクターの自動戦闘を改善しました。
- 無銘の探索者の周回の問題を修正しました。

## v3.3.48 (2026-05-24)

- 指定したコスト4ボスへの直接移動を追加しました。
- 日課設定のグループ化を追加しました。
- 挑戦へのファストトラベルを改善しました。
- エイメスの自動戦闘を改善しました。
- エイメス、ダーニャ、千咲の自動戦闘を改善しました。

## v3.3.47-beta.1 (2026-05-23)

- 指定したコスト4ボスへの直接移動を追加しました。
- 日課設定のグループ化を追加しました。
- 挑戦へのファストトラベルを改善しました。
- エイメスの自動戦闘を改善しました。

## v3.3.46 (2026-05-22)

- キャラクターの自動戦闘の問題を修正しました。

## v3.3.45 (2026-05-22)

- キャラクターの自動戦闘を改善しました。
- キャラクター死亡後の周回再開を追加しました。

## v3.3.44 (2026-05-22)

- キャラクターの自動戦闘の問題を修正しました。

## v3.3.43 (2026-05-21)

- キャラクターの自動戦闘の問題を修正しました。

## v3.3.42 (2026-05-21)

- キャラクター交代を更新しました。

## v3.3.41 (2026-05-21)

- ダーニャの自動戦闘を追加しました。

## v3.3.40 (2026-05-21)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.39 (2026-05-21)

- 一時停止後の再開とログのエクスポートの問題を修正しました。

## v3.3.38 (2026-05-20)

- 複数アカウントの日課を改善しました。
- 音骸の一括強化を改善しました。

## v3.3.37 (2026-05-20)

- 複数アカウントのログインと切り替えを追加しました。
- UI操作とグラフィックフィルターの案内を改善しました。

## v3.3.36 (2026-05-18)

- 複数アカウントの日課を改善しました。

## v3.3.35 (2026-05-18)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.34 (2026-05-18)

- 音骸の一括強化の問題を修正しました。

## v3.3.33 (2026-05-17)

- 意図しないマウス移動の防止の問題を修正しました。

## v3.3.32 (2026-05-17)

- 複数アカウントのログインと切り替えの問題を修正しました。

## v3.3.31 (2026-05-17)

- 認識テンプレートの欠落の問題を修正しました。

## v3.3.30 (2026-05-17)

- 複数アカウントの日課を改善しました。

## v3.3.29 (2026-05-17)

- 複数アカウントの日課の問題を修正しました。
- ゲーム内メッセージのスキップを更新しました。

## v3.3.28 (2026-05-16)

- 複数アカウントの日課の問題を修正しました。

## v3.3.27 (2026-05-15)

- ソラガイドの表示と操作を改善しました。

## v3.3.26 (2026-05-14)

- 予備スタミナの使用の問題を修正しました。
- 報酬2倍イベント中のファストトラベルを更新しました。

## v3.3.25 (2026-05-13)

- キャラクター死亡後の周回再開の問題を修正しました。
- フィービー、ロココの自動戦闘を改善しました。

## v3.3.23 (2026-05-09)

- 無銘の探索者の周回の問題を修正しました。

## v3.3.22 (2026-05-09)

- 予備スタミナの使用の問題を修正しました。

## v3.3.21 (2026-05-08)

- 音骸強化成功後の一時停止を追加しました。
- ボス戦後のヒーラーへの交代を追加しました。

## v3.3.20 (2026-05-08)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.19 (2026-05-08)

- カルテジアの自動戦闘を改善しました。

## v3.3.18 (2026-05-07)

- 複数アカウントの日課を改善しました。
- モーニエ、緋雪、シグリカの自動戦闘を改善しました。
- ダウンロードリンクを更新しました。

## v3.3.17 (2026-05-06)

- ナイトメアの巣の周回の問題を修正しました。

## v3.3.16 (2026-05-06)

- 日課の実行の問題を修正しました。
- 挑戦へのファストトラベルの問題を修正しました。

## v3.3.15 (2026-05-06)

- モーニエの別衣装認識を追加しました。

## v3.3.14 (2026-05-04)

- キャラクターの重撃の問題を修正しました。

## v3.3.13 (2026-05-04)

- 緋雪の自動戦闘を改善しました。

## v3.3.12 (2026-05-04)

- 緋雪の自動戦闘を追加しました。
- GPU文字認識用のグラフィックドライバーチェックを追加しました。

## v3.3.11 (2026-05-03)

- 戦闘後の音骸回収用キャラクター切り替えの問題を修正しました。

## v3.3.10 (2026-05-03)

- ナイトメアの巣の周回を更新しました。

## v3.3.9 (2026-05-03)

- 音骸の一括強化を更新しました。

## v3.3.8 (2026-05-03)

- 文字認識の問題を修正しました。

## v3.3.7 (2026-05-03)

- 会話と任務のスキップを更新しました。
- 月パス報酬の処理の問題を修正しました。

## v3.3.6 (2026-05-02)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.5 (2026-05-02)

- 音骸の一括合成の問題を修正しました。

## v3.3.4 (2026-05-02)

- 複数アカウントのログインと切り替えの問題を修正しました。

## v3.3.3 (2026-04-30)

- キャラクターの重撃の問題を修正しました。

## v3.3.2 (2026-04-30)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.3.1 (2026-04-30)

- ゲーム3.3との互換性を更新しました。

## v3.2.12 (2026-04-25)

- ダウンロードリンクを更新しました。

## v3.2.11 (2026-04-23)

- NPUによる文字認識を改善しました。

## v3.2.10 (2026-04-21)

- シグリカの自動戦闘を改善しました。

## v3.2.9 (2026-04-21)

- 複数アカウントのログインと切り替えの問題を修正しました。

## v3.2.8 (2026-04-14)

- ゲーム内メッセージのスキップを改善しました。
- 韓国語UIの翻訳を更新しました。

## v3.2.7 (2026-04-12)

- NPUドライバー更新の案内を追加しました。

## v3.2.6 (2026-04-12)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.2.5 (2026-04-09)

- ゲーム内メッセージのスキップを追加しました。

## v3.2.4 (2026-04-08)

- 会話と任務のスキップの問題を修正しました。

## v3.2.3 (2026-04-08)

- 音骸の一括合成を改善しました。
- 繁体字中国語での音骸合成を追加しました。

## v3.2.2 (2026-04-07)

- トリガータスクの有効化スイッチの問題を修正しました。

## v3.2.1 (2026-04-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.2.0 (2026-04-06)

- キャラクター認識を改善しました。

## v3.1.94 (2026-04-04)

- クラウドゲームのサポートを削除しました。
- 挑戦へのファストトラベルの問題を修正しました。
- エイメス、リンネー、モーニエの自動戦闘を改善しました。

## v3.1.93 (2026-04-01)

- 複数アカウントのログインと切り替えを改善しました。
- リューク・ヘルセンの自動戦闘を改善しました。

## v3.1.92 (2026-03-30)

- シグリカの自動戦闘の問題を修正しました。

## v3.1.91 (2026-03-30)

- ゲーム更新後の再起動待機を改善しました。
- モーニエの自動戦闘を改善しました。

## v3.1.90 (2026-03-26)

- 日課完了後の終了を追加しました。
- アカウント別のタスク設定を追加しました。
- 自動ログインを改善しました。

## v3.1.89 (2026-03-24)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.88 (2026-03-24)

- 自動ログインの問題を修正しました。
- 複数アカウントのログインと切り替えを追加しました。

## v3.1.87 (2026-03-24)

- 戦闘状態の検出の問題を修正しました。
- 無音区の報酬回収を改善しました。
- 戦闘中の索敵、クールタイム判定と交代を改善しました。

## v3.1.86 (2026-03-23)

- キャラクターの自動戦闘の問題を修正しました。

## v3.1.85 (2026-03-23)

- Bilibili版クライアントのログインを追加しました。

## v3.1.84 (2026-03-22)

- 中国サーバーのログインウィンドウ操作を追加しました。

## v3.1.83 (2026-03-21)

- ナイトメアの巣の周回の問題を修正しました。

## v3.1.82 (2026-03-20)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.81 (2026-03-20)

- 無音区の周回の問題を修正しました。

## v3.1.80 (2026-03-20)

- シグリカの自動戦闘を追加しました。

## v3.1.79 (2026-03-20)

- 無音区の周回の問題を修正しました。
- スケジュールによるタスク実行を追加しました。
- 日課の活躍度報酬回収の問題を修正しました。

## v3.1.78 (2026-03-18)

- ダウンロードリンクを更新しました。

## v3.1.77 (2026-03-18)

- オーガスタの自動戦闘を改善しました。

## v3.1.76 (2026-03-18)

- 無銘の探索者の周回を追加しました。
- 自動ログインを改善しました。
- 挑戦へのファストトラベルを改善しました。

## v3.1.75 (2026-03-17)

- 音骸ステータスの認識と絞り込みの問題を修正しました。

## v3.1.74 (2026-03-17)

- 音骸ステータスの認識と絞り込みの問題を修正しました。

## v3.1.73 (2026-03-17)

- 音骸の一括強化を改善しました。
- 無音区の報酬回収の問題を修正しました。
- 月パス報酬の処理の問題を修正しました。

## v3.1.72 (2026-03-16)

- 戦闘後の音骸回収用キャラクター切り替えの問題を修正しました。
- 会話と任務のスキップを改善しました。

## v3.1.71 (2026-03-14)

- ナイトメアの巣の周回の問題を修正しました。

## v3.1.70 (2026-03-13)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.69 (2026-03-13)

- エイメス、リンネーの自動戦闘を改善しました。

## v3.1.68 (2026-03-13)

- エイメス、リンネーの自動戦闘を改善しました。

## v3.1.67 (2026-03-13)

- 月パス報酬の処理を更新しました。

## v3.1.66 (2026-03-13)

- 月パス報酬の処理を更新しました。
- ゲームウィンドウ変更時のキャプチャエラーの問題を修正しました。

## v3.1.65 (2026-03-11)

- NPUによる文字認識を改善しました。
- 音骸の一括強化の問題を修正しました。

## v3.1.63 (2026-03-10)

- NPUによる文字認識を改善しました。

## v3.1.62 (2026-03-09)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.61 (2026-03-09)

- スケジュールによるタスク実行を追加しました。
- キャラクター名とタスク名の翻訳を更新しました。
- ヴェリーナの自動戦闘を改善しました。

## v3.1.59 (2026-03-09)

- スケジュールによるタスク実行を追加しました。

## v3.1.58 (2026-03-09)

- Intel Ultra NPUの自動選択の問題を修正しました。
- 千咲の自動戦闘を改善しました。

## v3.1.57 (2026-03-07)

- NPUによる文字認識の問題を修正しました。
- 千咲の自動戦闘を追加しました。

## v3.1.56 (2026-03-06)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.55 (2026-03-06)

- Intel Ultra NPUの自動選択を改善しました。

## v3.1.54 (2026-03-05)

- Intel Ultra NPUの自動選択を追加しました。

## v3.1.53 (2026-03-03)

- 音骸強化タスクを中国語UIでのみ表示するようにしました。

## v3.1.52 (2026-03-03)

- ソラガイドの表示と操作を改善しました。

## v3.1.51 (2026-03-02)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.50 (2026-03-02)

- オーガスタの自動戦闘の問題を修正しました。

## v3.1.49 (2026-03-02)

- 戦闘中の索敵、クールタイム判定と交代を改善しました。
- エイメスの自動戦闘を改善しました。

## v3.1.48 (2026-03-02)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.47 (2026-03-02)

- 戦闘中の索敵、クールタイム判定と交代の問題を修正しました。
- 無音区の周回の問題を修正しました。

## v3.1.46 (2026-03-01)

- 戦闘中の浮遊装置チェックを改善しました。
- ショアキーパー、ヴェリーナの自動戦闘の問題を修正しました。

## v3.1.45 (2026-02-28)

- ショアキーパー、ヴェリーナの自動戦闘を改善しました。

## v3.1.44 (2026-02-28)

- 音骸強化前の同時チューニング有効化の案内を追加しました。

## v3.1.43 (2026-02-28)

- 日課の実行の問題を修正しました。
- コスト4のボス音骸周回の問題を修正しました。

## v3.1.42 (2026-02-28)

- 日課の実行を改善しました。
- 自動ログインを改善しました。
- 漂泊者の自動戦闘を改善しました。

## v3.1.41 (2026-02-27)

- リンネーの自動戦闘を改善しました。

## v3.1.40 (2026-02-27)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.39 (2026-02-27)

- 日課が集音画面で止まる現象の問題を修正しました。

## v3.1.38 (2026-02-27)

- 戦闘終了後に通常攻撃が続く現象の問題を修正しました。

## v3.1.37 (2026-02-27)

- クラウドゲームのサポートの問題を修正しました。

## v3.1.36 (2026-02-26)

- 音骸ステータスの認識と絞り込みを改善しました。

## v3.1.35 (2026-02-26)

- 音骸のクリティカル関連ステータス判定を改善しました。

## v3.1.34 (2026-02-26)

- 音骸強化後のバッグ画面維持の問題を修正しました。

## v3.1.33 (2026-02-26)

- 設定でのキャプチャ方式変更を追加しました。

## v3.1.32 (2026-02-26)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.31 (2026-02-26)

- リューク・ヘルセンの自動戦闘を追加しました。

## v3.1.30 (2026-02-26)

- デバッグ版アプリを追加しました。

## v3.1.29 (2026-02-25)

- 画面キャプチャを改善しました。

## v3.1.28 (2026-02-25)

- 戦闘終了後に通常攻撃が続く現象の問題を修正しました。

## v3.1.27 (2026-02-25)

- キャラクター認識を改善しました。

## v3.1.26 (2026-02-25)

- 起動時のタイムアウトの問題を修正しました。

## v3.1.25 (2026-02-24)

- 音声デバイスがない環境でのバックグラウンド消音起動の問題を修正しました。

## v3.1.24 (2026-02-24)

- 起動時のタイムアウトの問題を修正しました。
- 会話と任務のスキップを改善しました。

## v3.1.23 (2026-02-24)

- キャラクター認識の問題を修正しました。

## v3.1.22 (2026-02-24)

- 音骸のクリティカル関連ステータス判定を改善しました。

## v3.1.21 (2026-02-24)

- 音骸の一括合成を改善しました。
- 音骸ステータスの認識と絞り込みを更新しました。
- 戦闘終了後に通常攻撃が続く現象の問題を修正しました。
- 音骸の一括強化の問題を修正しました。

## v3.1.20 (2026-02-23)

- 戦闘終了後に通常攻撃が続く現象の問題を修正しました。

## v3.1.19 (2026-02-19)

- モーニエの自動戦闘を更新しました。
- 日課の実行の問題を修正しました。

## v3.1.18 (2026-02-18)

- クラウドゲームのHDRキャプチャを追加しました。

## v3.1.17 (2026-02-18)

- クラウドゲームのサポートの問題を修正しました。
- スタミナの認識と消費を改善しました。

## v3.1.16 (2026-02-18)

- 音骸メインステータスの一括変更を追加しました。

## v3.1.15 (2026-02-18)

- 強化時の音骸ロックの維持の問題を修正しました。

## v3.1.14 (2026-02-18)

- 強化時の音骸ロックの維持の問題を修正しました。

## v3.1.13 (2026-02-18)

- コスト4のボス音骸周回の問題を修正しました。

## v3.1.12 (2026-02-17)

- 音骸の一括強化の問題を修正しました。
- 日課の移動処理を改善しました。

## v3.1.11 (2026-02-16)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.1.10 (2026-02-16)

- ヒーラーの出場時間と交代優先度を改善しました。
- エイメスの自動戦闘を改善しました。

## v3.1.9 (2026-02-16)

- エイメスの自動戦闘を改善しました。
- ヒーラーの出場時間と交代優先度を改善しました。
- コスト4のボス音骸周回を改善しました。

## v3.1.8 (2026-02-15)

- 音骸の一括合成の問題を修正しました。
- エイメスの自動戦闘の問題を修正しました。

## v3.1.7 (2026-02-15)

- 音骸の一括強化の問題を修正しました。

## v3.1.6 (2026-02-15)

- エイメスの自動戦闘を改善しました。

## v3.1.5 (2026-02-14)

- エイメスの自動戦闘を改善しました。
- モーニエの自動戦闘を更新しました。

## v3.1.4 (2026-02-13)

- エイメスの自動戦闘を改善しました。

## v3.1.3 (2026-02-13)

- エイメスの自動戦闘を改善しました。

## v3.1.2 (2026-02-13)

- エイメス、モーニエの自動戦闘を改善しました。

## v3.1.1 (2026-02-12)

- 音骸の一括強化を改善しました。

## v3.1.0 (2026-02-12)

- 音骸の一括強化を追加しました。

## v3.0.35 (2026-02-12)

- ユーティリティホイールの自動切り替えを削除しました。
- 意図しないマウス移動の防止を改善しました。
- 戦闘後の音骸回収用キャラクター切り替えの問題を修正しました。

## v3.0.34 (2026-02-11)

- 戦闘状態の検出を改善しました。

## v3.0.33 (2026-02-11)

- アプリの起動を改善しました。
- 戦闘後の音骸回収用キャラクター切り替えを改善しました。
- ナイトメアの巣の周回を改善しました。

## v3.0.32 (2026-02-11)

- 戦闘状態の検出の問題を修正しました。

## v3.0.31 (2026-02-11)

- ライトテーマを追加しました。
- ランチャーウィンドウの表示の問題を修正しました。

## v3.0.30 (2026-02-11)

- クラウドゲームのサポートの問題を修正しました。

## v3.0.29 (2026-02-09)

- エイメスの自動戦闘を改善しました。

## v3.0.28 (2026-02-08)

- ナイトメアの巣の周回を改善しました。

## v3.0.27 (2026-02-07)

- 無音区の周回を更新しました。
- リンネー、モーニエの自動戦闘を改善しました。
- ナイトメアの巣の周回を改善しました。
- 戦闘状態の検出を改善しました。

## v3.0.26 (2026-02-06)

- エイメスの自動戦闘を追加しました。
- 千咲の自動戦闘を改善しました。
- ウィンドウの16:9自動調整を追加しました。

## v3.0.25 (2026-01-30)

- 旧バージョンのWindowsでのクラウドゲーム対応を削除しました。

## v3.0.24 (2026-01-30)

- ウィンドウの16:9自動調整を削除しました。

## v3.0.23 (2026-01-29)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.0.22 (2026-01-29)

- クラウドゲームのサポートを改善しました。
- ランチャーウィンドウの表示の問題を修正しました。

## v3.0.21 (2026-01-21)

- ゲーム更新後の再起動待機を改善しました。

## v3.0.20 (2026-01-20)

- 戦闘中のタスク停止の問題を修正しました。

## v3.0.19 (2026-01-20)

- 戦闘状態の検出を改善しました。
- 戦闘中のインタラクトキー処理を改善しました。
- ナイトメアの巣の周回を改善しました。
- 散華、ザンニーの自動戦闘を改善しました。
- 共鳴解放の使用タイミングを改善しました。

## v3.0.18 (2026-01-16)

- 戦闘後の音骸回収用キャラクター切り替えを改善しました。

## v3.0.17 (2026-01-16)

- モーニエの自動戦闘を改善しました。

## v3.0.16 (2026-01-15)

- モーニエの自動戦闘を追加しました。

## v3.0.15 (2026-01-13)

- 戦闘後の音骸回収用キャラクター切り替えを改善しました。

## v3.0.14 (2026-01-11)

- クラウドゲームの利用案内を更新しました。

## v3.0.13 (2026-01-10)

- Hyvatiaのボス周回を追加しました。
- スタミナの認識と消費を改善しました。

## v3.0.12 (2026-01-09)

- ルパの自動戦闘を改善しました。

## v3.0.11 (2026-01-08)

- 複数モニターでのウィンドウ処理を改善しました。
- ゲーム更新後の自動再起動を改善しました。

## v3.0.10 (2026-01-07)

- ゲーム更新後の自動再起動を追加しました。

## v3.0.9 (2026-01-07)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.0.8 (2026-01-01)

- 戦闘中のインタラクトキー処理を改善しました。
- 日課の実行を改善しました。

## v3.0.7 (2025-12-29)

- 戦闘中のインタラクトキー処理を改善しました。
- 凝素領域の15回挑戦を追加しました。

## v3.0.6 (2025-12-29)

- 日課のスタミナ消費前にナイトメアの巣を周回する順序を更新しました。

## v3.0.5 (2025-12-28)

- ナイトメアの巣の周回の問題を修正しました。

## v3.0.4 (2025-12-28)

- ナイトメアの巣の周回の問題を修正しました。

## v3.0.3 (2025-12-28)

- ナイトメアの巣の周回の問題を修正しました。

## v3.0.2 (2025-12-27)

- メンテナンスリリース。追加のユーザー向け変更は記録されていません。

## v3.0.1 (2025-12-27)

- ナイトメアの巣の周回を改善しました。
- ナイトメア集落の周回を改善しました。

## v3.0.0 (2025-12-27)

- 日課グループへのナイトメアの巣と集落の分類を更新しました。
- ナイトメアの巣の周回を改善しました。
- ナイトメア集落の周回を改善しました。
