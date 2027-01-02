# Changelog

버전 기록은 v3.0.0부터 시작합니다.

> v3.9.x는 이 프로젝트의 자체 버전 라인이며 업스트림 v3.8.21 이후를 이어갑니다.

## 4.0.7-beta.2 (2027-01-02)
- `2K`(`2560x1440`) 스케일링·인식 전수 점검 수정 및 최근 로그 버그 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `GardenTask` OCR `to_y`를 `0.956→0.925`로 좁혀 하단 장식 문자 오인식을 해결(실제 스크린샷 3장 통과); `BaseWWTask.py:1132`의 잘못된 `returning_to_main=True` `TypeError` 수정 및 `guide_targets`/`NightmareNestTask`/`DailyTask`/`MergeEchoTask`의 `_find_best_feature` 전환으로 `too many 2` 경고 제거; `Changli`/`Lupa`/`Carlotta`/`Zhezhi`/`Phoebe`/`Ciaccona` FFT `min_amp` 및 최소 너비 해상도 스케일링(48/48 통과), `Phoebe.confession_ready` `hcenter=True`, `Zani` 상한 `257→255` 수정; `CombatCheck.check_f_break` 원본 해상도 폴백, `FeatureSet` 리사이즈 후 경계 보호, `isolate_gua_strokes`/`boss_health_box`/`click_boss_octagon`/F2 허용 오차 스케일링, `wastes_run._region` 반올림, `MatrixTask.read_level` 확대 재사용, `get_monitor_rect_for_hwnd()` 멀티 모니터 및 `Auto` 테두리 없는 `2K` 리사이즈·클라이언트 크기 검증 추가.

## 4.0.7-beta.1 (2026-12-31)
- 클라우드 게임 창에서 '시스템 커서 숨기기'가 공식 `.custom-cursor * !important` 규칙에 덮여 무효화되던 문제를 수정한 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/cloud_input.py`의 `HIDE_CURSOR_JS`(`version: 2`)를 `:root:not(#__okww_no_cursor)`(명시도 `1,1,0`, `::before`/`::after` 포함)로 상향해 구버전 자동 업그레이드와 해제 시 복원을 지원하고, `_evaluate()`가 `execution context`가 없는 iframe을 건너뛰며 `page.frames` 전체에 적용·복원하도록 개선했습니다.

## v4.0.6 (2026-12-31)
- 정식 핫픽스: 클라우드 게임 브라우저 창이 실행 직후 즉시 닫히는 문제를 수정(CI 포터블 패키지 빌드 트리거): `ok/device/browser_cdp.py`의 `Page`에 중복 방지 `on(event, handler)`를 구현하고 `Page._on_lifecycle()`의 메인 프레임 `'load'` 이벤트에서 예외 격리 디스패치를 추가하여, `browser.py:354`의 `self.page.on('load', self._on_page_load)` `AttributeError`(실행 즉시 종료·5초 강제 종료 재시도 루프·종료 시 `ExitWatchdog`)를 해결하고 `pointer_lock_epoch` 초기화를 복구했습니다. `docs/images/`의 스크린샷 8장(`481fd24`)도 포함됩니다.

## v4.0.5 (2026-12-31)
- 정식 릴리스: `4.0.4-beta.1`~`4.0.4-beta.2`, `4.0.5-beta.1`~`4.0.5-beta.7` 및 개편된 `README.md`를 통합(CI 포터블 패키지 빌드 트리거): 이중 업스트림 델타 동기화(`coco-ww v4.0.16` 算力支援·실사 카드 46장·1080p 피로도 확대·드래그 정렬·#18 수정 및 `okww #2002/#2006`), Liquid Glass·`0.5×+4×` 가우시안 블러(재오픈 `2.50ms`)·단일 외곽선·라이트 2색상(`Ice Porcelain`/`Wuthering Mist`)·`468px` 동일 폭 `RunBar`+축소/잘림 해결 `ConnectionPopover`·`ComboBox` 높이 수정, `165 Hz` 티슈 인출형 연속 스프링(`ENTER 314.2ms/160.9 FPS`, `EXIT 148.2ms/159.6 FPS`, `delta=0.0000`), 4단계 Apple Design 감사, `EndgameTab` 안 A 지연 셸(콜드 **`68×`** 가속), `AxisRecorderTab` 3열 및 소폭 가독성 개선, 워크숍 미리보기, 툴박스 권한/안전 복원, 가챠 UI 복원, `docs/images/` 8종 포함 `README.md` 개편을 수록합니다.

## 4.0.5-beta.7 (2026-12-31)
- `Popover` / `ConnectionPopover` 열림·닫힘 곡선을 연속 최적화해 끝부분 멈칫감과 갑작스러운 사라짐을 제거한 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `popover.py` 닫힘을 오버타깃 스프링(`damping=1.0, response=0.30s → -0.22`, `p<=0.015` 종료, `dy=-32px`)과 `C¹` `smoothstep` 페이드아웃(`0.000`까지 소멸, `220→148.2ms`, `159.6 FPS`)으로 개선하고, 열림을 `damping=0.74, response=0.24s, epsilon=0.004, velocity_epsilon=0.08`(**`419.1→314.2ms`**, `160.9 FPS`, 피크 `1.031`) 및 `0.52→1.00` `smoothstep`으로 다듬었습니다. 중간 반전 시 투명도 연속성(`delta=0.0000`)과 `run_bar.py` `closing` 신호 연동 화살표 회전을 추가했습니다.

## 4.0.5-beta.6 (2026-12-31)
- 가우시안 블러 투과감 복원·모서리 이중 테두리 제거·`165 Hz` 티슈 인출형 탄성 확대 애니메이션 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `glass.py`/`connection.py`/`inputs.py`를 `blur_sigma=8.0, wash_alpha=0.60/0.58, sat_boost=1.24`로 조정하고 `0.5×` 반해상도 캡처+`4×` 다운샘플 블러로 재오픈 **`30.41→2.50ms`** 단축, `paint_glass_rim()` 내부 링을 제거해 `snap_hairline` 단일 외곽선으로 통일(`4×` 확대 검증). `popover.py`에 `_PopoverRevealOverlay`(`damping=0.76, response=0.28s`, 약 `2.5%` 바운스·중간 반전·0프레임 블러)를 도입하고 오버레이 영역을 **`-79.5%`** 축소해 실측 **`168.6 FPS`(중앙값 `5.93ms`, 시작 `10.39ms`)**를 달성했습니다.

## 4.0.5-beta.5 (2026-12-31)
- 안 1 동일 폭 `468px` Liquid Glass `RunBar`/`ConnectionPopover`, 클릭 시 `-200px` 축소 및 우측 잘림 완전 수정, 깔끔한 밀키 프로스트, 선택 가능한 라이트 2색상(`Ice Porcelain` / `Wuthering Mist`) 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `theme.py`/`config.py`/`MainWindow.py`/`settings_page.py`에 4단계 명도 계층을 넓힌 `LIGHT_PALETTES`(`porcelain` 기본/`wuthering`, 다크 모드 유지)와 설정 전환·저장을 추가하고, `glass.py`를 `blur_sigma=14.0, sat_boost=1.06, wash_alpha=0.89`로 조정해 얼룩을 제거하고 라이트 외곽·그림자를 강화했습니다. `run_bar.py`는 `HEIGHT=42` 대기 슬롯을 갖춘 `468px` 캡슐로 정렬(`edge_dx=(0,0)`)했으며, `connection.py`는 `_option_sig` 제자리 갱신과 `viewport` 폭 잠금으로 축소·스크롤바 잘림을 제거하고 오목한 리스트+돌출 선택 카드(`3px` 좌측 바)와 `18px` 라운드를 적용했습니다.

## 4.0.5-beta.4 (2026-12-31)
- 정적 Liquid Glass `RunBar`, 컴팩트 프로스트 `ConnectionPopover`(우측 잘림 수정), 가우시안 블러 `ComboBox`(1개 항목만 보이던 버그 수정 + 모션 개선) 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): 공용 `ok/ui/qt/kit/glass.py`(`QGraphics*Effect` 미사용·데스크톱 비캡처·`2×` 다운샘플 블러)를 추가하고, `RunBar`를 안 A 정적 액체 유리 캡슐로 업그레이드하며 중첩 칩을 제거했습니다. `ConnectionPopover`는 `scroll_content` 폭을 고정해 우측 잘림을 해소하고 그룹 인셋 리스트와 2열 상호작용 카드로 재구성했습니다. `ComboBox`는 그림자 여백을 포함해 높이를 재계산(`≤10`개 스크롤바 없음)하고 블러 배경·앵커 전개 모션·슬라이딩 호버 필을 적용했습니다.

## 4.0.5-beta.3 (2026-12-31)
- 이중 업스트림 델타 동기화(`coco-ww v4.0.15 → v4.0.16` 및 `okww` `v4.0.3` 이후 `#2002` / `#2006`) 및 안 A `EndgameTab` 통합 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): 자동 매트릭스 「算力支援」(`MatrixAidDialog`/`AidPickDialog` + 3아바타 표시), 점수 예측 개선(붕괴 판 제외·6돌 하한 `25,000`·기존 조합 우선·재도전 분리·표대로 실행), 재도전 단계별 3회 재시도, 하단 재도전 오클릭 방지, 시작 시 창 전면화; 실사 카드 이미지 46장, `CARD_BACK` 합성, 1080p 피로도 확대 OCR 및 조기 종료; `TableRowDrag` 드래그 순서 변경, `TeamVariants` 읽기 전용 폴더 `WinError 5` 수정(#18); `BaseWWTask.walk_to_treasure` `WaitFailedException` 전환 및 `DailyTask` 경고 구분(5개 언어 i18n 증분 병합). `CustomCharLoader.py`·`config.py`·`HomeTab.py`·`tests/*`는 제외.

## 4.0.5-beta.2 (2026-12-31)
- 작은 창에서 `AxisRecorderTab` 가독성을 개선하고 가챠 기록 UI 스타일을 리팩터링 전으로 되돌린 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/plugins/axis_recorder/RecorderTab.py`에서 `SIDEBAR_AUTO_COLLAPSE_W`를 `1280`으로 높이고 표시 시 최소 폭 `220px` 고정(접힘 시 `0`), `0.00s` 표시를 `读屏` 헤더 우측으로 옮겨 `此刻 | 诊断 18 | 原图` 잘림을 해소(최소 폭 `260px`), `<820px` 버튼 축약 및 `<720px` 프레임 라벨 줄바꿈, `LapStrip` 높이 `28px` 확대; `src/gui/GachaPanel.py`/`GachaForecast.py`/`GachaManual.py`의 UI를 `4.0.4-beta.2`(`4df621d`)로 복원하고 `theme.changed` 누수 수정·무기 아이콘 LRU·`250ms` 디바운스만 유지.

## 4.0.5-beta.1 (2026-12-31)
- 4단계 Apple Design 전체 UI 감사·개편 베타(79개 파일, 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): 1단계에서 P0 버그·`theme.changed` 누수·핫패스 제거(`OtherTab`, `Gacha*` 캐시/250ms 디바운스, `Base.small()` LRU, `MapRoutePicture` 부분 갱신, `EndgameTab` 호환/AA/레거시 정리, `character_code` 프리셋/워크숍 150ms 디바운스 델리게이트, `BackupTab` 델리게이트, `RecorderTab` 단축키/대비/동적 재생헤드, `MirrorChyan`/`PluginTab`/`TemplateTab`/`ModifyListDialog`/`StartLoadingDialog`/`LogPage`/`ScheduleTaskTab`/`MarkUpWindow`/`ConnectionPopover`); 2단계에서 `ok/ui/qt/kit/` 디자인 시스템 업그레이드(양방향 AA `accent_text`/`primary_bg`, Windows 접근성 신호, `theme.install()` 중복 억제, 동심 라운드, `more`/`save`/`archive` 아이콘, `snap_hairline`/모서리 패치, `60↔165Hz` 갱신 및 장식 스로틀, `Toast` 큐/페이드, `ComboBox` 그림자, 통합 `info` 톤, 공용 컴포넌트 4종); 3단계에서 단일 헤더/`RunBar`/`TasksPage`/`SettingsPage`/`AboutTab`/`PluginTab`/`DiagnosisPage`/다계정/`GuideTargetPicker`/가챠/지도/`KeyBar`/`MapOverlay`/`win32_gdi.py`/캐릭터 코드 재설계; 4단계에서 `EndgameTab` 지연 셸(콜드 **`593.30ms → 8.69ms`**, 68배 향상)·키보드/우클릭/실행 강조, `AxisRecorderTab` 3열 Pro 워크벤치, 워크숍 `>=880px` 우측 미리보기, 툴박스 권한 탭 및 안전 복원 기능을 추가했습니다.

## 4.0.4-beta.2 (2026-12-30)
- `EndgameTab` 안 A 리디자인 및 툴바 수직 중앙 정렬 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/gui/EndgameTab.py`에서 `TabStrip('pill')`을 상단 글래스 콕핏에 통합하고 시작/중지 버튼을 단일화하며 접이식 캐릭터 드로어 도입(접힘 `gap=0`, 첫 펼침 `1254×715`); 6열 `setCellWidget()` 표를 `PlanRowDelegate`+`OptionPopover` 기반 무테 4열 2행 리스트로 교체(`cellWidget=0`, `FLASHES=0`, `860px` 가로 스크롤 없음); `_CenteredFlowLayout`으로 체크박스 및 새로고침 버튼을 드롭다운과 수직 중앙 정렬(오차 `≤ 1px`); 하단 중복 시작 버튼을 제거하고 고급/디버그 옵션을 접이식 서랍으로 이동(매트릭스 높이 `-564px`, 폐허 `-306px`); `260ms smoothstep` SIMD 크로스페이드 유지(`mean=0.0000`, `24/24` 전환 드리프트 제로), `_settle_scroll_layout()` 중앙값 **`2.98ms`**.

## 4.0.4-beta.1 (2026-12-30)
- `v4.0.3` 교차 감사 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/gui/EndgameTab.py`에서 Qt `updateEditorGeometries()`가 숨긴 셀 위젯을 다시 표시하는 문제를 막기 위해 `CopiedRow`/`plain` `BUFF_COLUMN`을 `removeCellWidget()`으로 복원하고(`flashes=0`), `horizontalScrollBar().rangeChanged` 연동으로 표 높이를 재계산하며 `_settle_scroll_layout()`에서 `updateGeometries()` 및 자식 레이아웃의 상향식 `LayoutRequest` 플러시로 `row_host`/`wastes_box` 팽창과 `matrix` `dy=56/66px` 점프를 제거(`1200`/`1000`/`860` 총 `18`회 `Δy=0, Δh=0, Δview_h=0, CLIPPED=False`), `_set_status()`/`_set_busy()` 스냅샷 더티 표시를 보완; `src/plugins/axis_recorder/RecorderTab.py`에 `_cold_gen` 세대 토큰을 추가해 `340ms` 내 빠른 전환 경합을 해결(`forced=1`)하고 동일 기록 재로딩을 생략; `src/mapoverlay/look.py`는 `HAS_OPTFLOW=False`일 때 `picture()` 및 코너 검출을 건너뛰며; `src/plugins/character_code/tab.py`는 `editor.viewport()` `Resize` 및 `theme.changed` 시 diff 강조를 재동기화(`34 → 45`).

## v4.0.3 (2026-12-30)
- 정식 릴리스: `4.0.3-beta.1`~`4.0.3-beta.9`를 통합하고 `EndgameTab` `plan_table` 확장→축소 점프 수정을 반영(CI 포터블 패키지 빌드): 듀얼 업스트림 델타 동기화(`okww v4.0.3`, `ok-script 3.0.37`, `coco-ww v4.0.15`) 및 로컬 로그 수정, `ok-opencv-minimal` 광류 가드, 프리릴리스 버전 비교 수정(자동 새로고침), 그림자 캐시 고정 및 SIMD `Dialog`/워크숍 고속화, 전역 `260ms`/`320ms` 적응형 크로스페이드(Windows `1.5×` DPR 확대 버그 수정), `165 Hz` `FrameClock`, 캐릭터 코드 좌측 슬라이드/우측 페이드 및 가시 영역 diff(`3,000`행 `4.64ms`), `EndgameTab` 스냅샷 캐시/유휴 예열/`setRowHidden()` 재사용/팝업 깜빡임 수정/`hero_summary` 잘림 수정/3모드 페이드/`_fit_plan_table_height()`+`_settle_scroll_layout()`(`Δy=0, Δh=0`), `AxisRecorderTab` 첫 로딩/기록 전환 페이드를 포함합니다.

## 4.0.3-beta.9 (2026-12-30)
- `EndgameTab` 상단 요약 잘림 수정 및 3모드 전환/`AxisRecorderTab` 첫 로딩·기록 전환 크로스페이드 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/gui/EndgameTab.py`에서 `hero_summary` 여백과 최소 높이 확보(`1.5×` DPR 하단 여백 `2px → 7px`); `motion.py`에 공용 `_RegionCrossfadeOverlay` 추가(자기 가림 방지·반올림 일치); `EndgameTab` 3모드 전환에 `260ms` 페이드 적용(짝수 `top_y` 정렬, `mean=0.1244`, `flashes=0`); `RecorderTab.py` 첫 `refresh(force=True)`를 `340ms` 지연 후 `260ms` 페이드 표시, 기록 전환도 `220ms` 페이드 적용.

## 4.0.3-beta.8 (2026-12-30)
- `EndgameTab` 전환 시 작은 창 깜빡임 수정·무거운 페이지 `320ms` 적응형 페이드·`FrameClock` `165 Hz` 상향 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/gui/EndgameTab.py`에서 `setCellWidget()` 이후에만 기존 숨김 위젯에 `.show()` 호출(`TOP_LEVEL_FLASH_COUNT=0`); `ok/ui/qt/kit/motion.py`에 `PAGE_HEAVY_FADE_DURATION = 320` ms 추가(일반 페이지 `260ms` 유지); `ok/ui/qt/kit/spring.py`의 `_FrameClock` 상한을 `120 Hz`(`8ms`)에서 `165 Hz`(`6ms`)로 상향.

## 4.0.3-beta.7 (2026-12-30)
- 캐릭터 코드 좌측 슬라이드/우측 페이드·뷰포트 diff 및 엔드게임 스냅샷 캐시/유휴 예열/행 숨김 최적화 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/plugins/character_code/tab.py`에서 좌측 목록 `150ms RectSpring` 슬라이드 필 복원, 우측 `editor_frame` `220ms smoothstep` SIMD 크로스페이드, diff 캐시 및 가시 영역 전용 강조(`3,000`행 `4.64ms`); `motion.py`/`MainWindow.py`/`EndgameTab.py`에 opt-in LRU 캐시·유휴 예열(첫 진입 `154.0ms → 45.1ms`, 재진입 `14.9ms`), `setRowHidden()` 재사용(`matrix → tower` `162.94ms → 28.18ms`), `excluded_table` 지연 생성, `_deferred_replan` `320ms` 적용.

## 4.0.3-beta.6 (2026-12-30)
- Windows 고해상도(`1.5×` DPR) 크로스페이드 확대/축소 버그 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `ok/ui/qt/kit/motion.py`의 `_CrossfadeBlender.prepare()`에서 `eff_dpr`을 유지하고 `motion.py`/`ok/ui/qt/kit/dialogs.py`의 `painter.resetTransform()`을 제거해 Windows `QBackingStore`에서 프레임이 `1.5×` 확대되었다가 종료 시 복원되는 문제를 해결(실제 `windows` QPA `DPR=1.5`에서 `max=0` 검증, `4.44ms/프레임`).

## 4.0.3-beta.5 (2026-12-30)
- 전역 크로스페이드 전환 및 SIMD 가속 불투명 `Dialog` 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `ok/ui/qt/kit/motion.py`의 모든 `AnimatedStackedWidget` 전환을 대칭 무탄성 `260ms smoothstep` 크로스페이드로 통일하고 `cv2.addWeighted` 기반 `_CrossfadeBlender`를 추가(Qt 6 `1.5×` DPR `setOpacity()` 저하 우회, `1200×800@1.5×` `13.67ms → 3.52ms/프레임`, `1920×1080@1.5×` `30.60ms → 7.63ms/프레임`, 폴백/역방향 중단/`12px` 라운드 클립 유지); `ok/ui/qt/kit/dialogs.py`의 모든 `Dialog`(워크숍 포함)를 불투명 이중 프레임 크로스페이드로 개편(`220ms`/`170ms`, 배경 재그리기 및 1px 이동 제거, `1200×800@1.0×` `5.60ms → 0.43ms`, `1.5×` `15.80ms → 3.52ms`); `surface.py`의 `paint_ambient_shadow()` 기본값을 `smooth=False`로 변경(고해상도 그림자 `4.3×` 향상).

## 4.0.3-beta.4 (2026-12-30)
- 워크숍/다이얼로그/팝오버 애니메이션 `4.7×` 고속화 및 캐릭터 코드 페이지 페이드 세밀 조정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `surface.py`/`popover.py`의 `paint_ambient_shadow()`에 `opacity` 인자를 추가해 그림자 캐시 키를 고정(`0/16 -> 15/1` 히트); `dialogs.py`/`tab.py`에서 열기/닫기 애니메이션을 단일 `QPixmap` 스냅샷+`setMask`로 전환하고 테이블에 `setUpdatesEnabled(False)` 적용(50행 워크숍 16프레임 `307.85ms -> 65.23ms`); `motion.py`는 캐릭터 코드 페이지 **진입 시에만** 대칭 `260ms smoothstep` 페이드를 적용하고 다른 페이지로 나갈 때는 기존 슬라이드를 유지.

## 4.0.3-beta.3 (2026-12-30)
- 테스트 버전 업데이트 감지 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `pyappify/versions.py`의 `is_greater_version()`이 `version_tag_key()`(`alpha < beta < rc < release` 및 번호)를 우선 사용하도록 수정해 `4.0.3-beta.2` vs `4.0.3-beta.1` 비교 실패로 최신 버전으로 오인되는 문제를 해결; `ok/ui/qt/about/UpdateCard.py` 및 `ok/ui/qt/util/pyappify_startup.py`도 `ok.util.version.compare_versions()`를 우선 사용하며, '테스트 버전 확인' 토글 시 목록을 즉시 다시 불러옵니다.

## 4.0.3-beta.2 (2026-12-30)
- 플로팅 대지도 경량 OpenCV 크래시 수정 및 캐릭터 코드 페이지 무탄성 크로스페이드 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `src/mapoverlay/look.py`에 `HAS_OPTFLOW` 가드를 추가해 `ok-opencv-minimal 5.1.0`에 없는 `OPTFLOW_USE_INITIAL_FLOW`/`calcOpticalFlowPyrLK` 시작 크래시 해결(대지도 본체·기본 8개 경로·워크숍 정상, 기본 꺼짐 화면 커서는 좌우 방향만 표시로 안전 강등); `ok/ui/qt/kit/motion.py` 및 `src/plugins/character_code/tab.py`에서 캐릭터 코드 페이지 전환을 `200ms` `ease-out cubic` 불투명 이중 `QPixmap` 크로스페이드(무탄성·깜빡임/QGraphicsOpacityEffect 없음·중단 가능)로 교체.

## 4.0.3-beta.1 (2026-12-30)
- 듀얼 업스트림 델타 동기화(`okww v4.0.2 → v4.0.3`, `ok-script 3.0.35 → 3.0.37`, `coco-ww v4.0.11 → v4.0.15`) 및 로컬 P1/P2/P3 로그 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `ok-script 3.0.37`(WGC 재오픈/SDR HDR 생략, ADB 분리, 명시적 종료 코드, 자식 세션 재시도, `pointer_lock_mode`, `editor_factory`/`on_form_ready()`)을 `ESC 80ms` 및 Apple-design UI 유지 하에 병합; `okww v4.0.3` 수정 7건과 `MainQuestTask`, `boss_picker`/`TargetEditor`, `guide_targets`, `standard_fusion`, `cloud_restart`, `Mouse Lock Mode`, 5개 언어 `i18n` 증분 추가; `coco-ww v4.0.15`의 S3 매트릭스 대응, 경기장 내 '재도전' 오클릭 방지, 4C 비경 재시작, 플로팅 대지도/경로 워크숍(`mouse.py`를 `src.plugins.axis_recorder`로 어댑트), `_drop_wheel_filter()` 및 로컬 비경 탈출 가드/`is_con_full` 경고 스로틀/`matrix_cards.py` 파싱 수정을 통합.

## v4.0.2 (2026-12-30)
- 정식 릴리스: `4.0.2-beta.1`을 통합하고 워크숍 크래시 수정, 전투불능 팀원 교체 폴백, 내장 모르니 협주 보충 개선을 반영(CI 포터블 패키지 빌드): `src/gui/CharacterCodeTab.py`에 누락된 `import threading`을 복원해 `_open_workshop()`(버튼 영구 비활성화 포함)과 `_import_workshop_code()`의 `NameError`를 해결; `src/task/BaseCombatTask.py`에 `_is_char_portrait_dead()`(`box_char_{i+1}` 내부 영역, `mean_chroma < 4.0 and p90 < 6.0`)를 추가해 `2.0s` 이상 미전환 및 `2`프레임 연속 회색조 시 생존 팀원으로 자동 전환(단독 생존 시 계속 전투)하고 `wait_switch()`에 `10s` 타임아웃 가드를 추가; `src/char/Mornye.py`의 공중 `2s` 협주 보충 루프에서 해방 `R`을 우선 시전; 클라우드 `ESC` `80ms`, 터미널 `X` 닫기 폴백, `Alt` 없는 가이드북 열기, `wait_book()` 임계값 `0.5`, `too many 2` 스팸 제거 및 `TacetTask` 재클릭을 포함합니다.

## 4.0.2-beta.1 (2026-12-30)
- 클라우드 게임 `ESC` / `F2` / 무음 구역 탭 안정성 및 `too many` 로그 폭주 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `BrowserInteraction.back()`을 `down_time=0.08`로 늘려 WebRTC `ESC` 누락을 방지; `BaseWWTask.py`에 터미널 닫기 `X` 폴백(`(0.942, 0.058)`, 최대 `2`회), 클라우드 진단 `mode=browser browser_hwnd=<hwnd>`, `use_stamina()` 잔여량 로그 개선을 추가; `openF2Book()`은 클라우드에서 `Alt+Click`을 제거하고 `_open_book_from_terminal()`(`ESC` → `索拉指南`/다국어 제목 OCR)을 사용하며 PC 타이밍과 좌표 `(0.7745, 0.0471)` 정렬 및 `wait_book()` 임계값 `0.3 -> 0.5` 상향; `_find_best_feature()`로 다중 별칭 `too many 2` 스팸을 제거; `TacetTask.py`에서 `2.5s` 내 스태미나 미감지 시 `gray_book_boss`를 재클릭(폴백 좌표 `(0.04, 0.297)` 수정).

## v4.0.1 (2026-12-29)
- 정식 릴리스: `4.0.1-beta.1`~`4.0.1-beta.3`을 통합하고 **31개 소스 파일**의 3배치 동작 코드 전수 감사 수정을 반영(CI 포터블 패키지 빌드): 코어(`task.py`/`TaskExecutor.py`/`BaseWWTask.py`/`BaseCombatTask.py`/`CombatCheck.py`/`AxisWatch.py`)에서 `reset_scene(check_enabled=False)` 이전 키/마우스 해제, `sys.exit(0)`의 `FinishedException()` 교체, 일시정지 복구 부호 및 타임아웃 수정, 이동/메뉴 `try...finally` 보강(`do_walk_to_box` `Dodge Key` 오해제 수정), 월정액/`ensure_main()`/곰 에코 이중 `esc` 가드/`AxisWatch` 복구성을 강화; 일상/파밍/에코(12개 파일)에서 `try_click_skip`/`GardenTask`/`TacetTask`/`EnhanceEchoTask`/`MergeEchoTask`/`FiveToOneTask`/`FarmEchoTask`/`FarmMapTask` 상한 및 가드 추가, `ChangeEchoTask` `TypeError`/`RedeemCodeTask`/스태미나 가드 수정 및 `DailyTask` 몽키패치 제거; 엔드게임/다중계정/트리거/캐릭터(13개 파일)에서 `TaskDisabledException` 전파 및 `load_chars()`, `MatrixTask`/`WastesTask`/`MultiAccountDailyTask`/`MouseResetTask`(비활성 `4Hz`), `BaseChar`/`Zani`/`Carlotta`/`Changli`/`Augusta`/`Phoebe`/`ShoreKeeper` 입력 고착·무한 루프를 수정; `ensure_main()` 무한 `ESC` 방지 및 HUD 진단, 15초 경고 '다시 표시하지 않음', GitHub 호스트별 라우팅 캐시 및 웹 Releases 폴백을 포함합니다.

## 4.0.1-beta.3 (2026-12-29)
- GitHub 플러그인 웹 Releases 자동 폴백 및 호스트별 라우팅 캐시 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): 전역 `_prefer_direct`를 `_prefer_direct_by_host`로 분리해 `api.github.com`과 `github.com` 경로 간섭을 제거; API가 프록시 `403` 제한 및 직결 타임아웃을 겪을 때 `releases/latest`(`allow_redirects=False`) → `releases/expanded_assets/<tag>`(프리릴리스 `/releases` HTML 폴백 및 대소문자 무시 매칭)로 자동 우회; API/웹 타임아웃을 `(6, 12)`/`(6, 15)`로 단축하고 `10054` 일시 끊김 재시도 및 불필요한 `403` 재시도 생략을 적용(`Ryshcyn/ok-cube-duel` `1.2.5` 실망 검증 완료).

## 4.0.1-beta.2 (2026-12-29)
- 플러그인 설치 UX 및 GitHub 다운로드 연결성 개선 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): 15초 경고 창에 기본 해제 상태의 다국어 '다시 표시하지 않음'을 추가(확인 시에만 `configs/ui_config.json`에 `skip_import_warning` 저장)하고 ZIP/GitHub/업데이트/`.okscript`를 `ImportWarningDialog.confirm_import()`로 통합; `ok/core/plugins.py`에 `User-Agent: ok-ww`와 시스템 프록시↔직결 자동 폴백(`10054` 등 `ConnectionError`/`Timeout`/`SSLError`/`ChunkedEncodingError`/`HTTP 403/429/5xx` 대응 및 성공 경로 캐시)을 추가하고 `PluginTab._job_finished()`에 실패 로그를 기록.

## 4.0.1-beta.1 (2026-12-29)
- `ensure_main()` 무한 `ESC` 반복 방지 및 HUD 진단 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `ESC` 전후로 `esc_setting`(`threshold=0.75`, `variance=0.006`)을 확인해 3D 필드에서 일시정지 메뉴가 열리면 즉시 닫고 `in_team_and_world()`를 재확인(2회 연속 실패 시 메뉴를 닫고 진단 로그/스크린샷과 함께 중단하여 600초간 최대 300회 연타 방지; 메뉴가 열린 상태에서의 시작은 정상 처리). 또한 `64×36` 썸네일 기반 `A ↔ B` 왕복 감지(4회차 전 중단), 정지 화면 4회 시 일시 중지, 최대 12회 상한(클라우드 `BackBrake` 제외, 진행 시 초기화) 및 `_diagnose_main_hud()`(`char_1/2/3_text` 등의 점수·`(dx, dy)` 오프셋·1회 한정 `ensure_main_hud_miss` 캡처)를 추가.

## v3.9.49 (2026-12-28)
- 정식 릴리스: `3.9.49-beta.1`·`3.9.49-beta.2`를 통합하고 테이블 열 너비 축소 및 라이트 모드 상단 테두리 누락을 수정(CI 포터블 패키지 빌드): `style_item_view()`가 `_TableHeader` 교체 시 열별 `resizeMode`/`sectionSize`/숨김 상태 및 헤더 속성을 모두 보존하고 `PICK_COMBO_CHARS = 16`으로 기본 `1200×800` 창에서도 가로 스크롤 없이 표시; 라이트 모드 `*_specular`를 `tokens["border"]`/`border_strong`으로 조정해 버튼/카드/팝오버 상단 테두리를 복원(다크 모드 하이라이트 유지); PC 테두리 없는 2K 자동 적응, 종료 `eventFilter` 재귀 수정, 검은 깜빡임 없는 스냅샷 전환, 단일 지연 `_TouchScrollEventHub`, `LazyPage` 유휴 예열을 포함합니다.

## 3.9.49-beta.2 (2026-12-28)
- 검은 깜빡임 없는 화면 전환 및 심층 UI 성능 최적화 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `AnimatedStackedWidget`을 투명 안전 단일 `QPixmap` 스냅샷 슬라이드(`setMask`로 재그리기 차단, 좌상단 `12px` 둥근 클립, `resizeEvent` 가드)로 개편해 `1.5×` DPI에서 `0.80–0.86 ms/프레임`(`5.3×–8.4×` 향상, 21개 조합 `diff=0.00%`·`flash=(0/0)`) 달성; `touch_scroll.py`를 단일 지연 등록 `_TouchScrollEventHub`로 통합해 데스크톱 마우스 전역 `eventFilter` 호출을 `0`으로 절감; `MainWindow.py`의 `LazyPage` 이중 슬라이드 제거 및 유휴 예열, `window.py` Mica 클리핑, `navigation.py` 아이콘 캐시, `EndgameTab.py` 재계획 지연 및 셀 차분 갱신을 적용.

## 3.9.49-beta.1 (2026-12-28)
- PC 테두리 없는 2K(`2560×1440`) 자동 적응 및 종료 시 `eventFilter` 재귀 오류 수정 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `get_window_frame_size()`(`AdjustWindowRectExForDpi` 사전 추정)·`hide_title_bar()`(원본 스타일 저장 및 `WS_POPUP`, `_to_signed_long()` 오버플로 방지)·`show_title_bar()` 무손실 복원을 추가하고 `try_resize_to(..., borderless_sizes=None)`에서 `2560x1440` 또는 `--resize` 지정 시 창 테두리만 화면을 넘으면 자동으로 중앙 테두리 없음 모드로 전환(실패 시 창 모드 폴백, 기본 `Auto` 유지) 및 번역(`70/70`)을 갱신; `touch_scroll.py`/`mouse_buttons.py`의 전역 `eventFilter`를 `destroyed`/`aboutToQuit`에서 해제하고 `closingDown()` 가드 및 `return False` 직반환으로 종료 시 `RuntimeError` 로그 폭주를 제거.

## v3.9.48 (2026-12-27)
- 정식 릴리스: `3.9.47-beta.1`~`3.9.48-beta.6`을 통합하고 **2560×1440(2K) 해상도 지원 및 자동 리사이즈 옵션**, 신규 「其他 → 抽卡记录」 페이지 Apple-design 모션/레이아웃 정제를 반영(CI 포터블 패키지 빌드): 클라우드 해상도·기본 설정 `Auto Resize Resolution`·녹화 프리셋에 2K 추가, `BaseCombatTask.py` `con_full_size` 해상도별 분리(면적법 유지), `OtherTab`/`GachaPanel`/`GachaForecast`/`GachaManual` 스프링·`tnum`·WCAG AA 강조색·곡선 그라데이션·260px 스크롤 적용, `okww v4.0.2`·`ok-script 3.0.35`·`coco-ww` 미리보기(`measure_con_arc` 및 골드 테마 덮어쓰기 제외)와 Apple-design 전면 개편을 포함합니다.

## 3.9.48-beta.6 (2026-12-27)
- 이중 업스트림 동기화 베타(`okww v4.0.1 -> v4.0.2`, `ok-script 3.0.34 -> 3.0.35`, `coco-ww v2.0.10 -> main` 미리보기; 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `AutoLoginTask`(60초 월정액 확인), `CultivationTask`(OpenCC 간번 정규화·조기 개방 확인·2줄 에코·스크롤 `3->6`), `DomainTask`(상자 미도달 재시도), `EchoBoxMixin`(영어 `Valuables`), 함수 단위 `BaseWWTask`/`DailyTask`/`MultiAccountDailyTask`(1440p 보물 아이콘 원본 크기 재시도·선약 방송국 결과 팝업·7일 선물 순차 수령), `MultiAccountConfigDialog`(너비 `1040`)를 이식하고 `BaseCombatTask.py` `#1971` `measure_con_arc`는 계속 제외; `ok-script 3.0.35` 델타(`runtime.quit()`, 하위 세션 DPI 및 서비스 계정 필터, `ContentLayer.hasHeightForWidth()`) 적용; `coco-ww` 키바 백그라운드 표시/Z순서 수정, 「其他 → 抽卡记录」 페이지(`src/gacha/*`, `OtherTab`/`Gacha*`, 테마/로그 경로 적응·골드 테마 덮어쓰기 제외), `EndgameTab` 경고 아이콘, `RecorderTab` 칩 간격을 추가하고 누락된 워크숍 번역 2건(70/70)을 보완.

## 3.9.48-beta.5 (2026-12-27)
- Apple-design 4배치 전면 개선·WCAG AA 대비 보정·키보드 접근성·비동기/반응형 수정 베타(42개 파일; 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `CollapsiblePane` 중간 반전, `Toast` 스프링 복귀·스와이프 닫기, `StatusDot`/`ProgressRing` 백그라운드 정지, `Switch` 픽셀 관성, `motion_changed` 분리, `MainWindow` 멀티모니터 음수 좌표, `child_session_tab` 펼침 수정·미연결 COM 중지, `RecorderTab` 148px 어긋남/키 가드/대칭 드로어, `EndgameTab` 테마 재색칠/배지 대비/`FlowLayout`, `CharacterCodeTab` `hideEvent` 제거/14곳 `deleteLater()`/워크숍 비동기화, `backup.py` 안전 기본 경로·삭제 확인; WCAG AA(≥4.5:1) 보정, 포커스 링·화살표 키, `Popover` 자동 반전, `Dialog` 위험 시 취소 기본값, `smooth_scroll` `reduced_motion`, `MessageWindow` 가변 크기, `RunBar` 동심 `30px`, `LogPage` 2행 툴바, `EditTaskTab`/`MarkUpWindow` `QSplitter`, `TemplateTab` 빈 상태 및 `shiboken6.isValid()` 가드 적용.

## 3.9.48-beta.4 (2026-12-26)
- 팝오버 겹침·패널 검정 깜빡임·연결 팝오버 높이 복원 베타(5개 파일; 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `AxisPicker`/`TeamPicker` 하단 안내와 목록 겹침 수정(`hide() + setParent(None)`, 신규 칩 즉시 `.show()`, `Popover._activate_subtree()`, 유동 높이 목록 — 30가지 테스트 겹침 없음); `CollapsiblePane`의 `grab()`을 투명 `QPixmap` + `render(DrawChildren)`으로 교체해 `#1e1e1e` 검정 깜빡임 제거; `ConnectionPopover`의 `QScrollArea`를 제거해 `3.9.48-beta.2` 전체 높이(`520×624`)로 복원; `OptionGroup.set_options()` 및 미리보기 동적 갱신 보강.

## 3.9.48-beta.3 (2026-12-26)
- 글꼴 복원 및 4배치 UI 모션·반응성·오류 수정 베타(33개 파일; 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): 기존 `FONT_FAMILY`와 `600/700` 굵기로 복원(새 `Switch`·미니맵 수정 유지); `StatusDot`/`ProgressRing`/`smooth_scroll`을 공유 `frame_clock`으로 통합하고 활성 모니터 주사율 반영; `ComboBox` 스프링화·`Dialog` 닫기 스프링/포커스 트랩·`SettingRow` 반응형 폭·`PythonHighlighter` 라이트/다크 대응·`OverlayWidget` 숨김 시 정지·`MarkUpWindow` `_ColorSwatch` 및 `960×600`/`Esc`; 툴박스 `mirror`/`backup` 백그라운드 스레드화(`processEvents()` 제거); `tabular=True` 6곳·`install_smooth_scroll` 10곳 추가; `CollapsiblePane`/`QSplitter`/`ConnectionPopover` 스크롤/`TemplateTab` 40ms 디바운스; 0프레임 닫기 멈춤·`SettingRow` 초기 폭·`self.table` 오타 수정.

## 3.9.48-beta.2 (2026-12-26)
- 글꼴 선명도·`Switch` 스타일·미니맵 오류 수정 베타(6개 파일; 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `Noto Sans SC` 설치 환경에서 최우선 배치 및 `500 Medium` 적용으로 굵은 획 뭉개짐 개선(미설치 시 `Microsoft YaHei UI` + `600` 자동 폴백); `switch.py`를 거친 외곽선 대신 반투명 음각 그라데이션 트랙·`0.75px` 미세 림·`18px` 노브 및 2단 소프트 그림자로 개선; `RecorderTab.py` 축소 페이드 중 `NoneType.adjusted` 예외 수정 및 스프링 트리거를 `paintEvent()` 밖으로 이동.

## 3.9.48-beta.1 (2026-12-26)
- Apple-design 물리 모션·유리 질감·단일 상단 바 리팩터링 베타(26개 파일; 배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `spring.py`(해석적 스프링·유휴 정지 `FrameClock`·전투 백그라운드 자동 회피)와 `surface.py`(상단 하이라이트·9-Patch 그림자 캐시·스크롤 엣지선) 추가; `theme.py`/`qss.py`/`labels.py`/`config.py`(5계층 깊이, 광학 자간, 고정폭 숫자, `fluid`/`reduced` 모드) 업그레이드; `motion.py`/`smooth_scroll.py`/`buttons.py`/`switch.py`/`dialogs.py`/`popover.py`/`feedback.py`/`tabs.py` 촉각 스프링화(`QGraphicsOpacityEffect` 제거, Switch 드래그·Toast 스와이프 닫기); 전체 높이 사이드바 + 단일 `52px` 상단 바 + Dynamic Run Island 및 `160ms` 테마 크로스페이드 적용; `tasks_page.py`, `settings_page.py`, `log_page.py`, `EndgameTab.py`, `RecorderTab.py`, `MultiAccountConfigTab.py`, `character_code/tab.py` 다듬기 및 `FrameClock` 재진입·`StatusDot` 최소화 중지·브랜드 2행화·`RunBar` 잘림 수정(20 스프링 `0.0506 ms/프레임`, 그림자 캐시 `49/50` 히트).

## 3.9.47-beta.1 (2026-12-24)
- UI 성능 및 모션 최적화 베타(배포 패키지 미빌드, 런처 테스트 버전 확인 시 표시): `EndgameTab` 테이블 콤보 재사용 및 `ChainPopover` QSS 분리(6행 재계산 `77.1ms -> 0.7ms`), 팝업 QSS 초기화 한정 및 숨김 모드 포맷팅 생략; `RecorderTab` `max_ends` 이진 탐색·그리기 캐시·`LapStrip` 부분 다시 그리기·`NowPanel` HTML 중복 방지·`export_usage()` 20s 주기화; `MultiAccountConfigTab` 동적 폴링(`1000ms/2000ms`) 및 변경 검사; `table.py` 호버 부분 갱신 및 헤더 경로 캐시; `smooth_scroll.py` `PreciseTimer` 및 주사율 자동 대응; `inputs.py` `OutQuart` 통일 및 popup 가드; `OverlayWidget.py` 유휴 시 불필요한 재그리기 생략.

## v3.9.46 (2026-12-24)
- 시작 후 `ESC` 반복 입력, 선약 방송 보상 팝업(아무 곳이나 눌러 계속) 건너뜀, 무음 구역 처치 후 헛손질 및 종료 `10s` 대기 문제를 수정(`BaseWWTask.py`, `DailyTask.py`, `CombatCheck.py`, `TacetTask.py`).

## v3.9.45 (2026-12-24)
- `coco-ww v2.0.9 -> v2.0.10` 선택 동기화(`LogExport` 및 `ok/ui/qt/` 변경 제외): 청효·스이스이·양양(현령) 에코 시전 추가 및 기본 비활성 플로팅 키 바(`src/keybar/*`, `src.plugins.axis_recorder` 적용 및 `LiveLog.close()` 보완) 통합.
- 엔드게임 실기 수정 포함(`walk_to_marker()` A/D 진동 수정 및 탑/행렬 통일, 연속 팝업 처리 개선, 행렬 편성 대기 단축, `process_feature.py` 4K 선이진화 확장) 및 `config.py` `links.github`를 이 저장소로 변경.

## v3.9.44 (2026-12-23)
- 엔드게임 편성 선택 추가 고속화: `_rank()` 2단계 동등 스크리닝(마스크 없는 `TM_CCORR` 1차＋상위 8명 엄밀 재평가, 59/59 누락 없음), `WastesTask.other_team` 지연 읽기 및 대기 `0.7s` 단축, `set_formation()` 적응형 재확인(`0.25s`＋미변경 시 `0.35s` 추가).

## v3.9.43 (2026-12-23)
- 1080p/1440p/900p/720p에서 시작 마커(`abyss_tower_start_marker`) 인식이 실패해 앞으로 이동해 `F`로 전투를 시작하지 못하던 문제를 수정(`src/task/process_feature.py`에서 4K 원본 템플릿을 먼저 이진화한 뒤 `INTER_AREA`로 축소해 1080p 점수를 `0.702 -> 0.825`로 개선, `src/task/BaseCombatTask.py` 임계값을 `0.70`으로 조정).

## v3.9.42 (2026-12-23)
- 엔드게임 편성 선택 속도 개선(`read_preview()` 중간 크기 `144` 우선 매칭, `set_formation()` 결과 재사용 및 대기 `0.5s` 단축).
- `find_start_marker()` OCR 팝업 검사 `1.5s` 제한, `walk_to_marker()` 프레임별 OCR 제거 및 `WastesTask.wait_arena_or_result()` 조기 `load_chars()` 제거·진단 로그 추가.

## v3.9.41 (2026-12-23)
- 엔드게임 자동 편성에서 미다운로드 워크숍 축보다 로컬 커스텀 축을 우선 사용하도록 변경했습니다(활성 → 로컬 저장 → 유형 순).
- `Lily`, `Qingxiao`, `Suoming`의 중국어 번역을 추가하고 표기를 통일했습니다.

## v3.9.40 (2026-12-23)
- 엔드게임 편성에서 로컬 축이 숨겨지거나 덮어씌워지는 두 가지 문제를 수정했습니다: 고급 축 허용이 꺼져 있어도 로컬 고급 축을 선택 목록에 유지하고, 버전 중복 제거 시 활성 로컬 버전을 미다운로드 워크숍 신버전보다 우선하며 선택 목록에 둘 다 표시합니다.
- 안나(Anna)의 중국어 번역을 추가했습니다.

## v3.9.39 (2026-12-23)
- `okww v3.8.37 -> v4.0.1` 델타 병합 (`GalGameTask`/`RahaiBlocksTask` 유지, `src/user_data_transfer.py` 건너뜀): 클라우드 커서 숨김/가운데 클릭 카메라 유지, 업데이트 대기 및 재시작 재연결, 버전 보상/선약 방송 무료 보상 팝업 확인, 이름없는 탐색자 재도전 확인, 에이메스 2인 파티 개선.
- `ok-script 3.0.29 -> 3.0.34` 비-UI 수정 이식 (WGC 재시작 충돌 방지 `CoIncrementMTAUsage`, WebRTC 비-WGC 지원, `task_exit_code` 전파).
- `coco-ww v2.0.6 -> v2.0.9` 델타 병합 (`MacroKit`/`CustomCharLoader`/`CharacterCodeTab`/`BossBook` 제외): 안나(이중 모드 + 엔드게임 등록), 교체 직후 오인식 수정, 히유키/스이스이/루실라 개선, 엔드게임 수정, `axis_recorder` 경합/충돌 수정.
- 5개 로캘에 6개 번역 항목 추가 및 `.mo` 재컴파일.

## v3.9.38 (2026-12-21)
- 클라우드 게임 캡처/실행 수정: `browser.py`(`ws-failed` 점진적 백오프 `5s→10s→30s` 및 로그 스로틀), `BaseCombatTask.py`(다중 링 시 최대 면적 유지 및 경고 스로틀), `BaseWWTask.py`(보상 이동 제한 `45s`, 스태미나 이상 저값 재확인), `TrayNotifier.py`(시작 알림 중복 제거).
- 메인 업스트림 `okww v3.8.35 -> v3.8.37` 동기화: 클라우드 창 1회 자동 맞춤(`src/cloud_window.py`), 에코 주옵션 치명타/치명타 피해 구분, 육성 재료 재고 재확인, `DailyTask.py` `F4` 우선·제목/레벨 검증·비시즌 팝업 건너뛰기.
- 생태 업스트림 `coco-ww v2.0.3 -> v2.0.6` 증분 이식(`MacroKit`, `dialogs.py`, 미출시 `v2.0.7` 제외): 내장 OpenCC 번체→간체 표(`ok/third_party/opencc_t2s.py`), 자동 엔드게임(매트릭스/탑/폐허 적 분석·목표 점수 중단·기대치 재도전·1번 슬롯 복귀·결과화면 정지·토큰 최적화) 통합.

## v3.9.37 (2026-12-20)
- 일일 임무 선약 방송국 열기 수정(`src/task/DailyTask.py`): `F4`를 먼저 시도하고 실패 시 `Alt+클릭`으로 폴백(`try/finally`로 `Alt` 해제 보장), 업스트림 `v3.8.35` 화면 확인 및 건너뜀 알림 통합.
- 클라우드 WebRTC 압축 환경에서 협주 고리 오판 수정(`src/task/BaseCombatTask.py`): `is_browser()`일 때만 `CLOUD_CON_COLOR_RELAX = 15` 및 `5x5` 닫기 커널 적용(PC 동작 불변).
- 업스트림 `okww v3.8.31 -> v3.8.35` 변경 및 `ok-script 3.0.29` 비 UI 수정(`ok/ui/` 미변경) 동기화: 클라우드 게임 비활성화 스위치, 번체 OCR 로그인 인식, 부활 탐색 보호, 악몽의 둥지 재시도 제한, 육성 재료 행 지정, 에코 강화 대체 부옵션, 4C 재도전 검증, 클라우드 해상도 확인, PC 중복 실행 방지, 로그 오류 격리.

## v3.9.36 (2026-12-18)
- `Dialog.open()` / `_fit()`가 하위 클래스의 `panel.setFixedWidth(...)` 설정을 기본 `440px`로 되돌리던 문제를 수정했습니다 (`ok/ui/qt/kit/dialogs.py`).
- 캐릭터 코드 「팀 공방」 가져오기 대화상자(`src/plugins/character_code/tab.py`)를 폭 `1140px`, 최대 높이 `700px`로 확장하고 작업 열 폭(`108px`)을 조정해 기본 `1200x800` 창 모드에서도 마지막 「가져오기」 칸까지 잘림 없이 모두 표시되도록 했습니다.

## v3.9.35 (2026-12-17)
- 연결 패널의 「게임 창 / 캡처 방식 / 상호작용 선택」 드롭다운이 비는 문제 수정: `ok/util/win32_window.py`가 `EnumWindows` 중 사라진 창(`GetClassName`/`GetWindowText`의 pywintypes 1400)을 건너뛰어, 전체 장치 스캔이 중단되어 `device_dict`가 비는 것을 방지.

## v3.9.34 (2026-12-17)
- **okww v3.8.31 기능 수정 동기화(패키징/클라우드 링크 변경은 건너뜀)**: 클라우드 호환 모드(1080p/900p/720p 브라우저 해상도 선택 및 메인 화면 복귀 시 ESC 입력 제한)와 클라우드 입력 스로틀링.
- **계정 전환 안정성 향상**: 전환 후보를 클릭하기 전에 연결 프롬프트 확인, ESC 메뉴 열기 재시도, 월간 카드 및 "아무 곳이나 탭하여 계속" 팝업 닫기, 로그아웃 전 확인.
- 6개 언어 모두 i18n 추가. 이 프로젝트의 자체 패키징, pyappify, 의존성 고정, 릴리스 노트 및 self-use 마커는 변경하지 않음.

## v3.9.33 (2026-12-15)
- **coco-ww v2.0.2 → v2.0.3 동기화(자동 파밍 「전자동 분석(테스트)」)**: 추천 편성 카드에 모드별 전술 드롭다운 추가. 전자동 분석은 수동 선택을 무시하며, 심층탑은 층별 심경 간섭을 읽어 편성하고, 행렬은 점수 모델로 적을 읽어 순서를 정하고 부진 시 재도전·편성 교체 및 피해 구성으로 증폭 회로를 고르고, 해허는 편성과 신물을 자동 선택. `src/endgame/{damage_profile,matrix_cards,matrix_model}.py`와 행렬 재도전 횟수 설정 추가.
- **축 기록과 게임 로그 연결**: `src/plugins/axis_recorder/gamelog.py` 추가. 매 판 종료 후 명조 `Client.log`에서 스킬, 미발동 기술, 궁극기 연출, 협주, 교대, 보스 상태를 추출해 `<판>.game.json`으로 저장. 기록 탭에 「게임」 레인, 「지금 · 게임 안」, 메뉴 수동 로그 연결을 추가하고 구 기록 형식 호환 유지.
- **공방·편성 UI 연동**: 캐릭터 코드 탭에서 공방을 열 때 자동 파밍용 공방 캐시도 갱신; 편성 호버 카드가 프로젝트 재설계 UI에 맞춰 구조화된 상세를 표시하며 로컬 편성 우선 가산, `yamadafz` 오프라인 미러, 기존 의존성 잠금 등 자체 패치를 유지.

## v3.9.32 (2026-12-14)
- **검은 깜빡임 없는 고속 페이지 전환 (`ok/ui/qt/kit/motion.py`)**: `AnimatedStackedWidget`에서 `QGraphicsOpacityEffect` 및 매 프레임 `setGeometry()`를 제거하고 순수 `page.move()` 이동 + `OutQuart` (`160 ms` / `16 px`)로 교체했습니다.
- **적응형 부드러운 스크롤 적용 (`ok/ui/qt/kit/smooth_scroll.py`)**: `QElapsedTimer` 기반 2차 감속 보간(터치패드 `pixelDelta` 및 중첩 경계 통과 유지)을 `Tab`, 내비게이션, 작업, 설정, 정보, 플러그인, 예약 페이지에 적용했습니다.
- **모션 커브 및 레이아웃 다듬기**: 내비게이션, 스위치, 대화상자, 팝오버, 토스트 애니메이션을 `OutQuart`로 통일하고 `SettingRow` (`ok/ui/qt/kit/cards.py`)의 동일 너비 `Resize` `heightForWidth()` 중복 계산을 제거했습니다.

## v3.9.31 (2026-12-14)
- `v3.9.29`/`v3.9.30`의 실험적 UI 변경 사항(`_TransitionOverlay` 픽스맵 합성, `TaskDetail` `takeWidget()` 폼 캐싱, `PluginTab` 지연 로딩 등)을 `v3.9.28` 안정 렌더링 기준선으로 되돌려 화면 전환 검은 깜빡임과 임시 창 현상을 제거했습니다.
- `v3.9.28` 기준선 위에 렌더링 위험이 없는 보수적 성능 최적화만 유지:
  - `ThemeManager` 색상·스타일시트·팔레트 캐시 및 단일 갱신 `set_all()`, `ok/ui/qt/kit/icons.py` SVG/틴트 아이콘 캐시.
  - `Button`/`RunBar`/`ConnectionPill`/`TaskRow`/`TaskDetail` 중복 스타일·상태 갱신 제거 및 최소화 시 타이머 생략.
  - `NavItem` 블렌드 이미지 사전 변환, 페이지 전환 시간·거리 조정(`180 ms` / `16 px`), `AxisRecorderTab` 표시 시점 지연 로드.

## v3.9.30 (2026-12-14)
- `AnimatedStackedWidget` 페이지 전환 시 검은 화면이 번쩍이던 문제 수정(`ok/ui/qt/kit/motion.py`): `WA_OpaquePaintEvent`를 사용하고 스냅샷 합성 전 상위 `Card`/창의 불투명 배경색으로 먼저 채우도록 개선했습니다.
- `TaskDetail`에서 작업 전환 시 바탕화면에 임시 창이 깜빡이며 나타났던 문제 수정(`ok/ui/qt/tasks/tasks_page.py`): 분리·캐시된 `ConfigForm`의 부모 위젯을 유지하고 `setWidget()` 후 `show()`를 호출하도록 수정했습니다.
- 지연 로딩된 플러그인 페이지 사이드바 번역(`QCoreApplication.translate("PluginTab", "Plugins")`)을 복구했습니다(`ok/ui/qt/MainWindow.py`).

## v3.9.29 (2026-12-14)
- **UI 반응성 및 애니메이션 성능 대폭 개선**:
  - `AnimatedStackedWidget` 페이지 전환을 매 프레임 `QGraphicsOpacityEffect` 및 자식 레이아웃 재계산 방식에서 픽스맵 스냅샷 합성 오버레이(`OutQuart` 180 ms, 프레임당 렌더링 약 7.6배 향상)로 교체하고, `NavItem` 아이콘 블렌딩 사전 변환 및 다이얼로그/팝오버/토스트 `OutQuart` 이징을 적용했습니다.
  - `ThemeManager`에 색상·강조색·스타일시트·팔레트 캐시와 일괄 갱신 `set_all()`을 추가하고, `ok/ui/qt/kit/icons.py`에 SVG/틴트 아이콘 `@lru_cache`를 적용했습니다.
  - `Button`, `RunBar`, `ConnectionPill`, `TaskRow`, `TaskDetail`의 중복 타이머/스타일 갱신을 제거하고 `TaskDetail` 작업별 `ConfigForm` 캐싱, `PluginTab` `LazyPage` 지연 로딩, `AxisRecorderTab` 표시 시점 지연 로드 및 숨김 시 타이머 정지를 적용했습니다.
- **무음 런타임 위생 계층 (`src/runtime_guard.py`, 기본 활성화·UI 없음)**:
  - 로그 민감 정보 마스킹, `PROCESS_QUERY_LIMITED_INFORMATION` Win32 프로세스 조회, OpenVINO GA4 텔레메트리 비활성화, `DeleteDC` 0.5초 타임아웃 보호 및 `BlockInput` 무효화를 포함했습니다.

## v3.9.28 (2026-12-14)
- 런처 없이 직접 실행할 때 업데이트 확인 실패 및 버전이 `dev`로 표시되던 문제 수정:
  - `.gitignore`에 남아 있던 `pyappify` 무시 규칙을 제거(`update/`도 `/update/`로 제한)하여 런처 동기화 시 `working/pyappify/` 및 `ok/update/`가 정상 갱신되도록 수정했습니다.
  - `pyappify/__init__.py`에서 `PYAPPIFY_VERSION`이 비어 있으면 `ok-ww.exe` 존재 여부와 무관하게 `detect_app_checkout()`으로 실제 버전 태그를 감지하여, 직접 실행 시에도 정상 버전 표시와 원격 업데이트 확인이 동작합니다.

## v3.9.27 (2026-12-14)
- pyappify_version: None 업데이트 확인 오류 수정(런처 exe 는 있지만 런처로 시작하지 않은 경우 standalone 으로 폴백).

## v3.9.26 (2026-12-14)
- 페이지 시작 속도, 편집기 반응성, 백그라운드 폴링 및 메모리 사용량 최적화:
  - 「자동 공략」: 기본 접힘 상태에서 61개 캐릭터 타일 생성을 첫 펼침 시점으로 지연하고 유휴 시 타이머 주기를 `2000ms`로 자동 완화. `axis_catalog.local_entries()`에 파일 `(size, mtime_ns)` 캐시 적용.
  - 「캐릭터 코드」: 입력 중 전체 파일 diff 강조 계산에 150ms 디바운스 타이머 적용.
  - 「로그」: `LogBuffer` 소문자 검색 캐시, 숨김 상태 테마 재강조 지연 및 필터 재구성 시 중복 페인트 억제 추가.
  - 「도구 상자 -> 팀 백업」: SHA256 증분 캐시 및 백그라운드 스레드 실행으로 UI 멈춤 현상 제거.
  - 「사이클 기록」: `media.py` 링 버퍼 상한을 320MB에서 192MB로, 종료 후 유지 시간을 60초에서 30초로 축소.

## v3.9.25 (2026-12-14)
- 「캐릭터 코드」 탭에서 팀을 전환할 때 오른쪽 멤버 전환 바·프리셋 개수·초상화가 갱신되지 않거나 겹치던 오류를 수정하고, 캐릭터 초상화를 `assets/char_heads/` 의 완전한 `128×128` 이미지로 교체했습니다.
- 「자동 공략」 화면의 캐릭터 선택 패널을 기본 접힘 상태로 변경했습니다(클릭 시 펼침).
- 사용자 정의 교환 코드 작업(`RedeemCodeTask`)의 설명·실행 상태·로그 출력을 중국어로 번역했습니다.

## v3.9.24 (2026-12-14)
- 도구 상자 및 다중 계정 설정 UI 재설계: 도구 상자에 고정 헤더 `TabStrip('pill')` + `AnimatedStackedWidget` 전환을 적용하고 캐시 KPI 카드·`SettingGroup`/`Switch`·진행 막대 추가, 백업 표를 Kit `Table` + 상태 필 배지로 개편하며 정상 권한 카드는 자동 접힘 처리. 다중 계정 카드에 순서 배지·상태 배지·위아래 이동을 추가하고 대화상자 모드의 중복 헤더 제거 및 너비 축소 버그를 수정.
- 정보/업데이트·로그·게임 단축키·작업·예약 작업·진단 및 오버레이 모션 개선: 브랜드/업데이트 카드를 2단 구조로 재구성하고 로그 페이지에 필 레벨 필터·WARN/ERROR 카운트 배지·하단 최신 이동 버튼 배치. 게임 단축키를 3개 그룹과 키캡 스타일로 정리하고 다중 선택 설정을 둥근 칩으로 전환, 예약 작업 대화상자의 기본 시간/체크박스 교체, 진단 페이지 휠 확대 및 `ShotDelegate` 적용, Kit `Dialog`/`Popover`/`Toast` 에 경량 페이드 전환을 추가.

## v3.9.23 (2026-12-14)
- 「캐릭터 코드」 탭 및 워크숍/가져오기 대화상자 UI 재구성: 왼쪽 팀 목록을 Kit Card·실시간 검색·통합 더보기 메뉴(내보내기/업로드/삭제)로 정리하고, 오른쪽을 둥근 초상화(`char_heads` 폴백), 3인 `TabStrip` 전환 바, 코드 상태 필 배지, 파일명·변경 줄 수를 표시하는 인셋 에디터로 업그레이드했으며 워크숍 표 격자선을 제거해 톤을 통일.

## v3.9.22 (2026-12-14)
- 「자동 공략」 탭 UI 재설계: 상단에 시작/중지 기본 버튼과 실시간 상태 표시줄을 갖춘 콕핏 카드를 추가하고, 캐릭터 목록을 접이식 경량 도감 카드(공유 공명 체인 팝오버 + 접었을 때 아바타 미리보기)로 개편. 편성 표를 6열로 간소화하고 해허 층 선택 칩 및 네이티브 `SettingGroup` / `Switch` 실행 설정을 적용.
- 「사이클 복기(跑轴复盘)」 시네마 뷰 및 타임라인 개선: 타임라인과 랩 바를 앱의 라이트/다크 테마 토큰에 맞추고 둥근 이벤트 블록, 스크롤 그라데이션, 재생 헤드 캡을 추가. 「지금(此刻)」 패널을 카드 구조로 정리하고 하단 서랍 전환기를 `TabStrip` + `AnimatedStackedWidget`로 업그레이드.

## v3.9.21 (2026-12-14)
- 자식 위젯에 전파되는 인라인 스타일을 제거해 도구 상자 탭의 카드/버튼 테두리를 복원.

## v3.9.20 (2026-12-14)
- 도구 상자 탭의 어두운 배경을 수정(QTabWidget 대신 앱 자체 TabStrip 과 투명 컨테이너 사용).

## v3.9.19 (2026-12-14)
- 교환 코드 설정 페이지 레이아웃 수정(좁은 창에서 설명이 세로로 쌓이던 문제).
- 워크숍 오프라인 미러와 팀 백업을 하나의 도구 상자 탭으로 통합, 자동 엔드게임을 실행 섹션으로, 캐릭터 설정을 설정 페이지로 통합.
- Windows 트레이 알림을 진단 로그와 트레이 아이콘 대체로 강화.

## v3.9.18 (2026-12-14)
- 플레이어 설정 교환 코드 작업 추가: 작업 설정에 자신의 코드를 공백으로 구분해 입력하면 계정별로 한 번 교환하고 선택적으로 메일 보상을 수령합니다.
- 내장 ok-script 를 3.0.27b2 로 업그레이드: 클라우드 게임 캡처를 Playwright 에서 DevTools Protocol 로 변경하고 OpenCV/OpenVINO 를 미니멀 빌드로. Edge 우선은 유지.
- Rahai Blocks 보상 팝업 재시도 수정과 coco-ww 자동 엔드게임 파티 개선을 동기화.
- 포크 고유 기능은 모두 유지. coco-ww 팀 내보내기 카드 UI 는 보류.

## v3.9.17 (2026-12-12)
- 업스트림 v3.8.21 → v3.8.26의 핵심 수정을 반영하고 내장 ok-script를 3.0.19에서 3.0.26으로 업그레이드했습니다: RDP 세션 GPU 드라이버 후처리 검사 건너뛰기 및 비동기 실행, WGC 캡처 폴백 경합 수정, 직접 시작한 Windows 하위 세션만 로그아웃, 긴 탭 이름 말줄임표 및 호버 툴팁 지원.
- 에코 YOLO 감지의 DirectML 설정 및 OpenVINO 폴백, 스킬 쿨타임 어두운 숫자 OCR 폴백, 육성 목표 누락/충족 행 건너뛰기, 일일 임무 재로그인 시 도메인 퇴장, 펜리코 도메인 파밍 텔레포트 건너뛰기, 3.8 GalGame 여정 진입 재시도 수정을 함수 단위로 이식했습니다(면적 기반 협주 감지, 캐릭터 코드 핫스왑, 트레이 알림은 유지).
- README.md를 업데이트해 독립 프로젝트로 정리하고 coco-ww 및 기존 업스트림 프로젝트에 대한 감사를 명시했습니다.

## v3.9.16 (2026-12-10)
- 캐릭터 초상화 리소스를 복원했습니다(기본 58장, 스킨/여성 로버 12장, 카드 3장). 자동 파밍 페이지의 초상화와 게임 내 캐릭터 목록 인식이 정상화됩니다.
- 「자동 파밍」 팀 선택에 「로컬 팀」 행을 추가했습니다. 선택 시 해당 로컬 축도 고정되어 공방의 높은 점수 축으로 바뀌지 않습니다.
- 릴리스: v* 태그를 푸시하면 포터블 7z를 GitHub Releases에 자동 빌드·게시합니다. Python 없이 설치할 수 있습니다.

## v3.9.15 (2026-12-10)
- 자동 파밍이 보유한 로컬 코드를 우선합니다(로컬 저장 +10, 현재 적용 중인 커스텀 팀 +20). 공방 축이 한 단계 높을 때만 교체합니다.
- 공방 축 다운로드에 실패하면 같은 팀의 다른 로컬 축 또는 내장 코드로 대체하고 로그에 남깁니다.

## v3.9.14 (2026-12-10)
- 자동 파밍이 역할 코드 공방 캐시(yamadafz/ok-ww-char-code, okww-toolbox 오프라인 미러)를 두 번째 소스로 읽습니다. 축 목록이 39개에서 118개로 늘어납니다.
- 이미 미러된 축은 네트워크 없이 설치되며 「로컬 미러」로 표시됩니다.

## v3.9.13 (2026-12-10)
- coco-ww의 자동 팀 구성과 자동 엔드게임을 이식했습니다. 「자동 파밍」 페이지에서 심연 탑, 해허, 매트릭스를 지원합니다.
- 캐릭터 목록(공명 체인), 추천 팀, 수동 지정, 모드별 옵션, 원클릭 시작을 포함합니다. 팀 코드는 재시작 없이 전환됩니다.
- 팀 코드는 공방, 로컬 커스텀 팀, 내장 코드에서 가져올 수 있습니다.

## v3.9.12 (2026-12-10)
- 축 기록기를 내장했습니다(coco-ww v2.0.0): HUD 인식 전환 타이밍 진단, A/B 비교, 배속·슬로우·이벤트 점프·랩 바가 있는 리플레이, 녹화 품질 조절.
- 구버전(0.4 이전) 기록도 읽을 수 있습니다.

## v3.9.11 (2026-12-07)
- 업스트림 v3.8.18 → v3.8.21을 동기화하고 내장 ok-script를 3.0.19로 업그레이드했습니다.
- 재잠금 대기, 스킬 쿨다운 OCR 슬롯 경계, 월 카드 임계값, 활동 진행도 100 초과, 사망 후 재진입, 타이틀 화면 계정 패널을 수정했습니다.

## v3.9.10 (2026-11-28)
- 트레이 알림 설정 그룹의 12개 문자열을 5개 언어로 번역했습니다. 중국어 UI에 영어가 남지 않습니다.

## v3.9.9 (2026-11-28)
- .gitignore가 내장 ok-script 파일 16개를 숨기던 문제를 수정했습니다. v3.9.6~v3.9.8 새 설치가 시작되지 않았고, v3.9.6의 WebRTC 클라우드 캡처도 실제로 적용되지 않았습니다.

## v3.9.8 (2026-11-28)
- 拉海洛 블록을 클라우드 게임에서 CDP로 실행합니다. PC 창이나 전면 표시가 필요 없습니다.

## v3.9.7 (2026-11-28)
- 작업 시작·완료·중단 시 트레이 알림을 추가했습니다(이벤트별 스위치 포함).
- 초대 출행 무한 반복을 수정했습니다. 호감도 상한 후 버튼이 남아 있으면 잠김으로 처리하고 건너뜁니다.

## v3.9.6 (2026-11-28)
- 내장 ok-script를 3.0.15b2로 업그레이드하고 WebRTC 클라우드 게임 캡처를 켰습니다. 브라우저를 최소화해도 동작합니다.

## v3.9.5 (2026-11-28)
- 업스트림 v3.8.13 → v3.8.18 동기화: 캐릭터·작업 수정, 에코 상자 템플릿 12종, 자식 세션과 브라우저 캡처 설정.

## v3.9.4 (2026-11-23)
- 업스트림 v3.8.5 → v3.8.13 동기화: 수도와 GalGame 작업 추가, 일일·에코·拉海洛 블록 수정.

## v3.9.3 (2026-11-20)
- 업스트림 v3.8.5 병합: 拉海洛 블록 작업, 지도 아이콘 중복 시 경유지 재시도, 6개 언어 기록과 문구.

## v3.9.2 (2026-11-18)
- 캐릭터 코드 화면의 중국어 문구 113개를 복원하고 카탈로그를 다시 컴파일했습니다.

## v3.9.1 (2026-11-18)
- 게시되지 않은 ok-script==3.0.6 고정을 제거했습니다. pip 실패로 런처가 v3.8.3으로 롤백되던 문제를 고쳤습니다.

## v3.8.26 (2026-12-11)
- ok-script를 3.0.26로 업데이트했습니다. ok-ww를 종료할 때 ok-ww가 직접 시작한 Windows 하위 세션에서만 로그아웃하므로, OK-Manager와 함께 쓰는 하위 세션과 그 안에서 실행 중인 게임을 더 이상 종료하지 않습니다. 공간이 부족한 탭 이름(영어 UI의 작업 필터 탭 등)은 잘리지 않고 말줄임표로 줄여 표시되며, 마우스를 올리면 전체 이름이 표시됩니다.
- README 및 문서: ok-ww 다운로드와 관리에 OK-Manager를 권장하고, 현재 UI의 애니메이션 데모를 추가했습니다.

## v3.8.25 (2026-12-10)
- ok-script를 3.0.24로 업데이트했습니다. RDP 세션에서는 GPU 드라이버 후처리 검사를 건너뛰고 비동기로 실행하며, 창 클래스 전환 시 WGC 캡처 폴백 경합 문제를 수정했습니다.
- 일일 임무: 재로그인 후 캐릭터가 비경/도메인 안에 남아 있는 경우 일일 화면을 열기 전에 먼저 퇴장하도록 수정해, 도메인 내부에서 시작할 때 발생하는 오류를 방지했습니다.
- 스킬 쿨타임 OCR: 쿨타임 숫자가 어두워 인식되지 않을 때 어두운 텍스트 임계값으로 폴백해 재인식하도록 개선하고, 폴백 재인식 중 슬롯 경계를 넘어 오인식되는 문제를 수정했습니다.

## v3.8.24 (2026-12-09)
- 3.8 GalGame: 이벤트 로비를 벗어날 때까지 여정 진입을 최대 3회 재시도해, 첫 클릭이 반영되지 않을 때 보상 화면을 반복 클릭하거나 로비 복귀 오류로 중단되는 문제를 방지했습니다.
- 4C 에코 파밍: 도메인 내부에서 펜리코를 파밍할 때 오픈월드 보스 텔레포트 분기를 건너뛰어 도메인 연속 재도전이 정상 진행되도록 수정했습니다.
- 육성 목표: 스킬 업그레이드 재료가 이미 목표를 달성해 목록에 표시되지 않거나 수량이 충족된 경우 건너뛰어, 해당 행 누락이나 주간 횟수 미인식으로 중단되지 않도록 했습니다.
- 에코 YOLO 감지: `use_openvino`가 꺼져 있고 `onnxruntime`이 설치되어 있지 않으면 경고 로그와 함께 OpenVINO로 폴백하며, `OnnxYolo8Detect`의 DirectML 세션 설정과 float32 전처리를 보완했습니다.

## v3.8.21 (2026-12-07)
- ok-script를 3.0.19로 업데이트했습니다. 내보낸 로그는 최근 1일 및 20 MB 이내로 제한되며, 로그 출력이 호출 스레드 외부에서 처리됩니다.
- 적 재조준 시 락온 키를 누른 뒤 잠시 기다려 새 프레임으로 판정하도록 수정해, 락온/해제 반복과 월정액 확인 재귀를 방지했습니다.
- 스킬 쿨타임 OCR 텍스트가 공명 스킬, 에코, 공명 해방 슬롯 경계에 걸칠 때 다른 슬롯으로 잘못 할당되는 문제를 수정했습니다.

## v3.8.20 (2026-12-04)
- ok-script를 3.0.18로 업데이트했습니다. Windows 자식 세션에서 비밀번호 없는 로그인을 지원하고, Pynput 입력을 사용하며, 게임 창을 항상 맨 위에 유지합니다.
- 작업 설명 대화상자의 레이아웃, 긴 텍스트 스크롤, 테마에 맞춘 서식 있는 텍스트 및 링크 표시를 개선했습니다.

## v3.8.19 (2026-12-01)
- 오픈 월드 에코 파밍이 파티 부활 후 재개됩니다. 자동 대화는 파밍 작업이 부활을 처리할 수 있도록 부활 확인 창을 그대로 둡니다.
- 일일 임무가 100을 초과하는 활약도를 인식합니다. 육성 목표를 선택했을 때 앱 언어가 중국어 간체가 아니면 무음 구역 파밍으로 전환합니다.
- 다중 계정 설정에서 게임 타이틀 화면의 계정 패널을 열 수 있습니다.
- 게임 내 우편 화면을 월정액 팝업으로 잘못 인식하던 문제를 수정했습니다.
- ok-script를 3.0.17로 업데이트했습니다. 오버레이가 가끔 표시되지 않는 문제를 수정하고, Windows 자식 세션이 중첩되지 않도록 했으며, 실행 중에 `--resize`로 지정한 창 크기를 유지합니다.

## v3.8.18 (2026-11-27)
- 일일 작업: 일일 활동도가 100 미만일 때 가방의 에코 상자 1개를 사용하고 일일 보상을 수령하는 선택 옵션 ‘에코 상자로 일일 임무용 에코 획득’(기본값 꺼짐)을 추가했습니다(간체 중국어, 번체 중국어, 영어 게임 UI 지원).
- 자동 전투: Lily의 수면 상태 교대 시 멈춤과 전투 종료 후 수면 중인 Lily로 다시 교대되는 문제를 수정하고, 두 가지 강공격 형태와 재입력 복구를 지원하며, 교대 중 협주 오인식 및 이전 전투 검사로 인한 멈춤을 수정했습니다.
- ‘3.8 拉海洛方块·逆转’: 4트레이 스테이지의 수 탐색에 상태 제한과 3초 시간 상한을 추가해 배치 계산 중 장시간 멈추지 않도록 개선했습니다.

## v3.8.17 (2026-11-27)
- 자식 세션: 게임 화면이 팝업과 툴팁을 가리는 문제를 수정하고, 재연결을 더 안정적으로 만들었으며, 창이 백그라운드에 있을 때 게임을 음소거합니다 (ok-script 3.0.15b2).

## v3.8.16 (2026-11-26)
- 새 옵션: PC 게임을 Windows 자식 세션에서 실행해 작업이 사용자의 마우스와 키보드를 움직이지 않습니다 (ok-script 3.0.15b1, 베타).
- 설치 프로그램과 포터블 압축 파일의 크기가 줄었습니다.

## v3.8.15 (2026-11-25)
- 번체 중국어 인터페이스에서 OCR 오류가 반복되는 문제를 수정하고, 인식한 텍스트를 간체 중국어로 변환하는 기능을 복구했습니다.
- 게임 로그인 시간이 초과되면 예약 실행을 종료합니다. 부활 후에는 비콘으로 이동이 끝날 때까지 더 오래 기다립니다.
- 던전 재도전 후 다음 라운드 시작 안내가 나타나지 않으면 가이드에서 다시 입장해 파밍을 이어갈 수 있습니다.
- 자동 전투에서 협주 게이지를 더 정확하게 읽고, 스킬이 발동하지 않을 때의 대기와 지원 캐릭터 간 교대를 줄였습니다. Suisui의 공명 스킬 사용 후 불필요하게 한 번 더 교대하는 문제도 수정했습니다.
- 자동 전투가 교대 대상을 고를 때 Lily의 수면 지속 시간을 고려하며, OCR로 단축키를 감지할 때도 사용자 지정 마우스 버튼 설정을 유지합니다.

## v3.8.14 (2026-11-24)

- 클라우드 게임: 브라우저 창 대신 게임 영상 스트림에서 직접 화면을 읽어, 브라우저를 최소화해도 캡처가 계속됩니다(ok-script 3.0.13).
- 클라우드 게임: 브라우저 실행에 실패한 뒤에도 ok-ww를 다시 시작하지 않고 다시 시작할 수 있습니다(ok-script 3.0.12).
- 작업이 오류로 멈추면 대기 직후에 난 오류라도 스크린샷을 저장하며, `screenshots/error/`에 `error_DailyTask_CannotFindException` 같은 이름으로 저장합니다(ok-script 3.0.11).
- ‘3.8 拉海洛方块·逆转’: 배치 미리보기가 맞지 않을 때마다 스크린샷을 저장하지 않습니다. 재시도와 경고 로그는 그대로입니다.

## v3.8.13 (2026-11-23)

- ‘3.8 拉海洛方块·逆转’: 예측보다 많은 블록이 지워지는 스테이지(폭파 블록, 고장 블록)에서 더 이상 중단되지 않습니다.
- ‘3.8 拉海洛方块·逆转’: 새 스테이지에서 보드를 가리는 기믹 설명을 닫고, 블록 칸이 4개인 보드를 인식합니다.
- ‘3.8 拉海洛方块·逆转’: 보드 위쪽 테두리가 몇 픽셀 위아래로 어긋나도 인식합니다.

## v3.8.12 (2026-11-22)

- 일일 작업을 작업 목록 맨 위로 다시 옮겼습니다.
- 명령줄 안내를 목록 번호 대신 작업 클래스 이름으로 실행하는 방식(예: `-t DailyTask -e`)으로 바꾸고, 자주 쓰는 작업의 클래스 이름 목록을 추가했습니다.

## v3.8.11 (2026-11-22)

- 아래 v3.8.10 변경 사항을 배포합니다(v3.8.10은 정식 배포되지 않았습니다). 추가로 사용자에게 보이는 변경은 없습니다.

## v3.8.10 (2026-11-22)

- 수동 작업 「육성 재료 파밍」을 추가했습니다. 가이드북 육성 목표에 따라 에코 세트 악몽 둥지를 정리하고(결정 파편 소모 없음), 공명자 돌파 재료와 스킬 재료를 먼저 파밍한 뒤(스킬 재료 주 3회 수령 제한 준수), 남은 결정 파편으로 에코 세트 무음 구역을 파밍합니다. 중국어 간체 게임 UI와 16:9만 지원합니다.
- 「📅 일일 작업」의 「파밍 대상」에 「육성 목표」 옵션을 추가했습니다. 「육성 재료 파밍」 작업 설정으로 파밍합니다.
- 로그 탭에 「로그 내보내기」 버튼을 추가했습니다(ok-script 3.0.10).

## v3.8.9 (2026-11-20)

- ‘3.8 GalGame’ 작업이 추가 최초 튜토리얼에서 멈추던 문제를 수정했습니다(‘点击【档案存储】’ 안내, ‘疲劳’ 여러 페이지 도움말 팝업, 일정 탭 전환 시 나타나는 특별 의뢰 튜토리얼 대응).

## v3.8.8 (2026-11-20)

- ‘3.8 GalGame’ 작업이 최초 일정 휴식 튜토리얼(‘执行【休息】类行为后，会【减少】疲劳’)에서 멈추던 문제를 수정하고, 이벤트 보상 페이지를 열 때 ‘档案管理’ 화면이 가로막으면 먼저 닫고 재시도하도록 개선했습니다.

## v3.8.7 (2026-11-20)

- ‘3.8 GalGame’ 작업에서 메뉴 전환 애니메이션 중 이벤트 보상 페이지를 열거나 돌아오지 못하던 문제를 수정했습니다.
- 일일 작업 순서를 변경하여 스태미나 소모 후 악몽의 둥지를 실행하도록 했으며, 무음 구역 보상을 수령한 경우 먼저 일일 보상을 수령한 뒤 악몽의 둥지를 진행합니다.
- 무음 구역 파밍을 개선하여 전투가 계속 진행 중이라 보상을 받을 수 없을 때 같은 구역에서 전투를 재개하고, 문자 인식으로 ‘재도전’ 버튼을 찾도록 했습니다(인식 실패 시 기본 좌표 사용).

## v3.8.6 (2026-11-20)

- 중국어 간체 클라이언트의 일일 활동에 ‘3.8 GalGame’ 작업을 추가했습니다. ‘第二索拉：未名之梦’ 이벤트 페이지에서 시작하면 학기를 진행하고 받을 수 있는 이벤트 보상을 수령합니다.

## v3.8.5 (2026-11-20)

- 일일 활동 목록 맨 위에 Windows PC판 중국어 간체 전용 작업 ‘3.8 拉海洛方块·逆转’을 추가했습니다. 이벤트 스테이지 목록을 열고 게임 창을 전면에 유지하세요. 잠금이 해제된 미완료 난이도에 도전하고, 클리어할 때마다 목록으로 돌아갑니다.
- 모서리에 고정된 회색 블록이 있는 4500점 스테이지를 포함해 트레이가 2개 또는 3개인 보드를 지원합니다. 각 블록을 놓기 전에 배치 미리보기를 확인합니다.
- 지도 아이콘이 겹칠 때 부활 후 순간이동이 중단되는 문제를 수정했습니다. 가장 가까운 순간이동 지점을 사용할 수 없으면 주변의 다른 지점을 시도합니다.

## v3.8.5-beta.2 (2026-11-18)

- 유지보수 릴리스: GitHub 릴리스 노트 생성 방식을 업데이트했습니다. 사용자 대상 추가 변경 사항은 없습니다.

## v3.8.4 (2026-11-18)

- 1080p 브라우저 클라우드 게임 지원을 복원했습니다. Edge를 우선 사용하며 HDR 디스플레이에서 캡처 색상을 수정했습니다.
- 클라우드 게임 전투 중 대상과 체력 바 인식을 개선했습니다. 긴 액션 바와 압축의 영향을 받은 낮은 체력 바도 지원합니다.
- 클라우드 게임 연결 끊김 대화상자(오류 1020 및 4012) 복구 처리를 추가했습니다.

## v3.8.3 (2026-11-15)

- 선택 가능한 입력 방식으로 Pynput을 추가했습니다. 기본값은 PostMessage로 유지됩니다.

## v3.8.2 (2026-11-15)

- 문자 인식을 PP-OCRv6 small 모델로 업데이트했습니다.

## v3.8.1 (2026-11-14)

- 명령줄(`-t`/`-e`)로 시작한 작업이 게임 실행 후 실행되지 않던 문제 수정.
- 드롭다운 메뉴와 작업 목록 필터링이 더 부드러워짐.

## v3.8.0-beta.1 (2026-11-12)

- Lily 자동 전투 추가.
- 히유키의 대체 스킨 인식 추가.
- 심연 재도전 시 표시될 수 있는 캐릭터 소개를 자동으로 닫습니다.
- 업데이트 내역을 선택한 UI 언어로 표시하며 번역이 없으면 영어로 표시합니다.
- 독립형 PyAppify 업데이트 관리자 추가.

## v3.7.20 (2026-11-11)

- 포터블 앱 압축 파일 추가.
- 업데이트 저장소에 최신 30개 버전만 유지합니다.
- 통합 다중 계정 UI의 개별 설정 추가.
- 젠니 자동 전투 관련 문제 수정.
- 편성 화면에서 도전 시작 관련 문제 수정.
- 포터블 버전을 설치 프로그램과 코드 서명 없이 배포합니다.

## v3.7.20-beta.8 (2026-11-11)

- 포터블 버전을 설치 프로그램과 코드 서명 없이 배포합니다.

## v3.7.20-beta.7 (2026-11-11)

- 중국 서버 포터블 압축 파일을 MirrorChyan을 통해 배포합니다.

## v3.7.20-beta.6 (2026-11-11)

- 통합 다중 계정 UI의 개별 설정 추가.
- 젠니 자동 전투 관련 문제 수정.
- 편성 화면에서 도전 시작 관련 문제 수정.

## v3.7.20-beta.5 (2026-11-10)

- 업데이트 저장소에 최신 30개 버전만 유지합니다.

## v3.7.20-beta.4 (2026-11-10)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.20-beta.3 (2026-11-10)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.20-beta.2 (2026-11-10)

- 포터블 앱 압축 파일 추가.

## v3.7.20-beta.1 (2026-11-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.19 (2026-11-05)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.18 (2026-11-04)

- 게임 종료 후에만 앱 업데이트를 확인합니다.

## v3.7.17 (2026-11-04)

- 기존 다중 계정 설정 탭 제거.
- 후원 링크 제거.

## v3.7.16 (2026-11-04)

- UI의 다운로드 및 커뮤니티 링크 제거.
- 소스 설치 안내 업데이트.

## v3.7.15 (2026-11-04)

- 기존 캐릭터 코드 탭 제거.

## v3.7.14 (2026-11-04)

- 캐릭터 자동 전투 개선.
- 캐릭터 인식 개선.
- 자동 수집 중 심장 열쇠 오작동 방지 관련 문제 수정.
- 다운로드 링크 업데이트.
- 작업 그룹 및 테마 게임 아이콘이 적용된 Qt UI 추가.
- 대화 건너뛰기 아이콘 업데이트.

## v3.7.14-beta.7 (2026-11-03)

- 대화 건너뛰기 아이콘 업데이트.

## v3.7.14-beta.6 (2026-11-03)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.14-beta.5 (2026-11-03)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.14-beta.4 (2026-11-03)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.14-beta.3 (2026-11-03)

- 작업 그룹 및 테마 게임 아이콘이 적용된 Qt UI 추가.

## v3.7.14-beta.2 (2026-11-01)

- 다운로드 링크 업데이트.

## v3.7.14-beta.1 (2026-11-01)

- 캐릭터 자동 전투 개선.
- 캐릭터 인식 개선.
- 자동 수집 중 심장 열쇠 오작동 방지 관련 문제 수정.

## v3.7.13 (2026-10-30)

- 무음 소거 선행 완료 후 최종 도전 및 점수 갱신 추가.
- 시작 안내 소멸 후 심연 전투 감지 관련 문제 수정.

## v3.7.13-beta.1 (2026-10-29)

- 시작 안내 소멸 후 심연 전투 감지 관련 문제 수정.

## v3.7.12 (2026-10-28)

- 무음 소거 자동화 추가.
- 울트라와이드 화면의 수이수이 HUD 인식 관련 문제 수정.
- 일회성 전투 작업 재시작 전 상태 초기화 관련 문제 수정.
- 자동 수집 중 심장 열쇠 오작동 방지 관련 문제 수정.
- 가져온 후 팀 설명 보기 추가.
- 현재 팀 감지 및 내보내기 추가.
- 로코코 자동 전투 개선.

## v3.7.12-beta.2 (2026-10-28)

- 일회성 전투 작업 재시작 전 상태 초기화 관련 문제 수정.
- 자동 수집 중 심장 열쇠 오작동 방지 관련 문제 수정.
- 가져온 후 팀 설명 보기 추가.
- 현재 팀 감지 및 내보내기 추가.
- 로코코 자동 전투 개선.

## v3.7.12-beta.1 (2026-10-27)

- 무음 소거 자동화 추가.
- 울트라와이드 화면의 수이수이 HUD 인식 관련 문제 수정.

## v3.7.11 (2026-10-25)

- 게임 리소스 품질 자동 감지 추가.
- 힐러 2명 편성에서 주력 딜러 선택 관련 문제 수정.
- 계정별 작업 설정 추가.
- 능양, 알토, 루미, 양양 자동 전투 추가.
- 색조가 있는 건너뛰기 아이콘 및 울트라와이드 임무 확인 관련 문제 수정.

## v3.7.11-beta.3 (2026-10-25)

- 색조가 있는 건너뛰기 아이콘 및 울트라와이드 임무 확인 관련 문제 수정.

## v3.7.11-beta.2 (2026-10-24)

- 계정별 작업 설정 추가.
- 능양, 알토, 루미, 양양 자동 전투 추가.

## v3.7.11-beta.1 (2026-10-23)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.10 (2026-10-23)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.9 (2026-10-23)

- 워크숍 접근 오류 및 오래된 다운로드 링크 관련 문제 수정.

## v3.7.8 (2026-10-23)

- 커스텀 팀 워크숍 업데이트.

## v3.7.7 (2026-10-22)

- Suoming 자동 전투 추가.

## v3.7.6 (2026-10-21)

- HDR 및 Auto HDR 캡처 방식 추가.
- 점괘 게이지에 따른 복령 강화 강공격 해제 개선.
- 비활성화 또는 재시작 후 자동 전투 상태 초기화 관련 문제 수정.
- 캐릭터 및 작업 이름 번역 업데이트.
- 힐러 출전 시간 및 교체 우선순위 개선.
- 긴 팀 설명 스크롤 추가.

## v3.7.5 (2026-10-08)

- 에코 수집 이동 전 카메라 방향 정렬 개선.
- 서포터 2명 편성에서 변주 없이 에이메스 출전 관련 문제 수정.
- 모니에 비행 상태를 넉백으로 잘못 감지 관련 문제 수정.
- 전투 타겟 지정, 쿨타임 검사 및 교체 개선.
- Hsin 자동 전투 개선.

## v3.7.4 (2026-10-05)

- 코스트 4 보스 에코 파밍 관련 문제 수정.
- 방랑자 전도 형태 자동 전투 추가.
- 일일 작업 후 시간당 에코 획득 통계 관련 문제 수정.

## v3.7.3 (2026-10-03)

- 에코 일괄 강화 업데이트.
- 캐릭터 사망 후 파밍 재개 관련 문제 수정.
- 특이 악몽 보스로 직접 순간이동 추가.
- 악몽 군락 파밍 관련 문제 수정.

## v3.7.2 (2026-10-03)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.7.1 (2026-10-01)

- 설정된 게임 실행 인수 업데이트.
- 무음구역 파밍 업데이트.
- Hsin 자동 전투 추가.

## v3.7.0 (2026-10-01)

- 게임 3.7 호환성 업데이트.
- 다중 계정 로그인 및 전환 관련 문제 수정.
- 샤콘 자동 전투 관련 문제 수정.
- 가져온 팀 코드와 내장 코드 전환 추가.
- 대화 확인 버튼 감지 관련 문제 수정.
- 워크숍 팀 탐색, 검색 및 가져오기 추가.
- 모든 계정의 일일 작업 완료 후 결과 상태 관련 문제 수정.

## v3.6.9-beta.1 (2026-09-25)

- 대화 확인 버튼 감지 관련 문제 수정.
- 워크숍 팀 탐색, 검색 및 가져오기 추가.
- 모든 계정의 일일 작업 완료 후 결과 상태 관련 문제 수정.

## v3.6.8 (2026-09-11)

- 경연 자동 전투 추가.
- 젠니, 페비, 방랑자 자동 전투 업데이트.

## v3.6.7 (2026-09-06)

- 루시, 레베카, 모니에 자동 전투 개선.
- 솔라 가이드 열기 및 탐색 관련 문제 수정.
- 원치 않는 마우스 이동 방지 개선.
- 능양 자동 전투 추가.
- 캐릭터 인식 추가.
- 자동 로그인 개선.

## v3.6.7-beta.2 (2026-09-05)

- 능양 자동 전투 추가.
- 캐릭터 인식 추가.

## v3.6.7-beta.1 (2026-08-29)

- 루시, 레베카, 모니에 자동 전투 개선.
- 솔라 가이드 열기 및 탐색 관련 문제 수정.
- 원치 않는 마우스 이동 방지 개선.

## v3.6.6 (2026-08-27)

- 워크숍 팀 URL 처리 관련 문제 수정.

## v3.6.6-beta.1 (2026-08-25)

- 워크숍 팀 URL 처리 관련 문제 수정.

## v3.6.5 (2026-08-24)

- 솔라 가이드 열기 및 탐색 관련 문제 수정.
- Qingxiao, 젠니, 페비, 방랑자 자동 전투 개선.

## v3.6.4 (2026-08-21)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.6.3 (2026-08-21)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.6.2 (2026-08-20)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.6.1 (2026-08-20)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.6.0 (2026-08-20)

- 게임 3.6 호환성 업데이트.
- Qingxiao 자동 전투 추가.
- 커스텀 팀 관리 개선.
- 커스텀 팀 삭제 추가.
- 커스텀 팀 폴더 읽기 실패 관련 문제 수정.
- 방랑자 기류 형태 초기화 관련 문제 수정.
- 에코 일괄 합성 업데이트.
- 편성 화면에서 도전 시작 개선.

## v3.5.32 (2026-08-18)

- 커스텀 팀 워크숍 추가.
- 에코 미수집 시 악몽 군락 재시도 추가.
- 다운로드 링크 업데이트.
- 커스텀 팀 관리 개선.
- DLL 누락으로 인한 시작 실패 관련 문제 수정.

## v3.5.32-beta.2 (2026-08-18)

- 커스텀 팀 관리 개선.

## v3.5.32-beta.1 (2026-08-18)

- 커스텀 팀 워크숍 추가.
- 에코 미수집 시 악몽 군락 재시도 추가.
- 다운로드 링크 업데이트.

## v3.5.31 (2026-08-17)

- 런처 업데이트.
- 앱 시작 관련 문제 수정.

## v3.5.30 (2026-08-17)

- 앱 인터페이스 개선.

## v3.5.29 (2026-08-17)

- 구형 런처를 통한 업데이트 확인을 중단합니다.

## v3.5.28 (2026-08-17)

- 90레벨 주간 보스 선택 추가.
- 젠니, 페비, 방랑자 자동 전투 개선.
- 여러 해상도의 에코 강화 추가.
- 21:9 화면 에코 합성 추가.
- 힐러 변주 대기 중 에이메스 멈춤 관련 문제 수정.
- 커스텀 작업 기본 활성화 추가.
- 다운로드 링크 업데이트.
- 소스 설치 안내 업데이트.
- 젠니, 페비 자동 전투 개선.
- 포터블 버전 다운로드 크기 개선.
- 런처의 공식 사이트 링크 추가.

## v3.5.28-beta.9 (2026-08-16)

- 런처의 공식 사이트 링크 추가.

## v3.5.28-beta.8 (2026-08-16)

- 포터블 버전 다운로드 크기 개선.

## v3.5.28-beta.7 (2026-08-16)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.28-beta.6 (2026-08-16)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.28-beta.5 (2026-08-10)

- 젠니, 페비 자동 전투 개선.

## v3.5.28-beta.4 (2026-08-09)

- 커스텀 작업 기본 활성화 추가.
- 다운로드 링크 업데이트.
- 소스 설치 안내 업데이트.

## v3.5.28-beta.3 (2026-08-08)

- 힐러 변주 대기 중 에이메스 멈춤 관련 문제 수정.

## v3.5.28-beta.2 (2026-08-08)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.28-beta.1 (2026-08-08)

- 90레벨 주간 보스 선택 추가.
- 젠니, 페비, 방랑자 자동 전투 개선.
- 여러 해상도의 에코 강화 추가.
- 21:9 화면 에코 합성 추가.

## v3.5.27 (2026-08-06)

- 울트라와이드 화면 낙원 자동화 추가.
- 에이메스, 데니아, 치사 자동 전투 개선.
- 에이메스, 데니아, Suisui 자동 전투 개선.
- 전투 전 힐러로 교체 추가.

## v3.5.27-beta.5 (2026-08-05)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.27-beta.4 (2026-08-05)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.27-beta.3 (2026-08-05)

- 울트라와이드 화면 낙원 자동화 추가.
- 에이메스, 데니아, 치사 자동 전투 개선.
- 에이메스, 데니아, Suisui 자동 전투 개선.
- 전투 전 힐러로 교체 추가.

## v3.5.26-beta.1 (2026-08-04)

- 울트라와이드 화면 낙원 자동화 추가.
- 에이메스, 데니아, 치사 자동 전투 개선.

## v3.5.25 (2026-08-03)

- Suisui 자동 전투 개선.
- 21:9 화면 지원 추가.
- 21:9 화면 지원 개선.
- 21:9 화면 로그인 추가.
- 교체 키 길게 누르기로 인한 에이메스 강공격 반복 관련 문제 수정.
- 양양 신규 형태 자동 전투 개선.
- 앱 인터페이스 개선.

## v3.5.25-beta.11 (2026-08-02)

- 양양 신규 형태 자동 전투 개선.

## v3.5.25-beta.10 (2026-08-02)

- 교체 키 길게 누르기로 인한 에이메스 강공격 반복 관련 문제 수정.

## v3.5.25-beta.9 (2026-08-02)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.25-beta.8 (2026-08-02)

- 21:9 화면 로그인 추가.

## v3.5.25-beta.7 (2026-08-01)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.25-beta.6 (2026-08-01)

- 21:9 화면 지원 개선.

## v3.5.25-beta.5 (2026-07-31)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.25-beta.4 (2026-07-31)

- Suisui 자동 전투 개선.
- 21:9 화면 지원 추가.

## v3.5.24-beta.3 (2026-07-31)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.24-beta.2 (2026-07-31)

- 21:9 화면 지원 추가.

## v3.5.24-beta.1 (2026-07-30)

- Suisui 자동 전투 개선.

## v3.5.23 (2026-07-30)

- Suisui 자동 전투 개선.
- 양양 신규 형태 자동 전투 개선.

## v3.5.22 (2026-07-30)

- 무음구역 파밍 관련 문제 수정.

## v3.5.21 (2026-07-30)

- 양양 신규 형태 자동 전투 관련 문제 수정.
- Suisui 자동 전투 추가.
- Suisui 자동 전투 개선.
- 악몽 둥지 파밍 개선.

## v3.5.20 (2026-07-29)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.19 (2026-07-27)

- 도전 진입을 막는 팝업 관련 문제 수정.
- 잘못된 일일 작업 설정 안내 추가.
- 주간 낙원 작업 관련 문제 수정.
- 기존 자동 로그라이크 작업 제거.

## v3.5.19-beta.1 (2026-07-26)

- 도전 진입을 막는 팝업 관련 문제 수정.
- 잘못된 일일 작업 설정 안내 추가.

## v3.5.18 (2026-07-26)

- 런처 업데이트.
- 일일 작업 실행 개선.

## v3.5.17 (2026-07-25)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.5.16 (2026-07-25)

- 앱 최초 실행 시 게임 시작 추가.

## v3.5.15 (2026-07-25)

- 일일 작업 후 코스트 4 보스 파밍 추가.
- 일일 스태미나 소모 전에 악몽 둥지를 먼저 진행합니다.
- 악몽 둥지 파밍 관련 문제 수정.

## v3.5.15-beta.2 (2026-07-24)

- 일일 스태미나 소모 전에 악몽 둥지를 먼저 진행합니다.

## v3.5.15-beta.1 (2026-07-24)

- 일일 작업 후 코스트 4 보스 파밍 추가.

## v3.5.14 (2026-07-24)

- 폐기 지정 에코 1,000개 초과 시 자동 합성 추가.

## v3.5.13 (2026-07-24)

- 런처의 앱 아이콘 관련 문제 수정.

## v3.5.12 (2026-07-23)

- 런처의 앱 아이콘 추가.

## v3.5.11 (2026-07-23)

- 일일 에코 목표 달성 후 악몽 던전 퇴장 개선.
- 페비, 젠니 자동 전투 관련 문제 수정.
- 캐릭터 형태 및 변형 이름 업데이트.
- 대화 및 임무 건너뛰기 관련 문제 수정.
- 스태미나 240 미만일 때 일일 파밍 관련 문제 수정.
- 앱 인터페이스 개선.
- 캐릭터 형태 및 변형 이름 관련 문제 수정.
- 주간 낙원 작업 개선.

## v3.5.11-beta.3 (2026-07-22)

- 일일 에코 목표 달성 후 악몽 던전 퇴장 개선.
- 페비, 젠니 자동 전투 관련 문제 수정.
- 캐릭터 형태 및 변형 이름 업데이트.
- 대화 및 임무 건너뛰기 관련 문제 수정.
- 스태미나 240 미만일 때 일일 파밍 관련 문제 수정.
- 앱 인터페이스 개선.

## v3.5.10-beta.2 (2026-07-22)

- 대화 및 임무 건너뛰기 관련 문제 수정.
- 스태미나 240 미만일 때 일일 파밍 관련 문제 수정.

## v3.5.10-beta.1 (2026-07-20)

- 일일 에코 목표 달성 후 악몽 던전 퇴장 개선.
- 페비, 젠니 자동 전투 관련 문제 수정.
- 캐릭터 형태 및 변형 이름 업데이트.

## v3.5.9 (2026-07-18)

- 젠니, 페비, 파수인 자동 전투 개선.

## v3.5.8 (2026-07-17)

- 선택한 코스트 4 보스로 직접 순간이동 개선.
- 악몽 둥지 파밍 개선.

## v3.5.7 (2026-07-14)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.5.6 (2026-07-14)

- 악몽 둥지 파밍 업데이트.
- 악몽 군락 파밍 업데이트.

## v3.5.5 (2026-07-12)

- 편성 화면에서 도전 시작 개선.

## v3.5.4 (2026-07-12)

- 게임 3.5 신규 캐릭터 스킨 인식 추가.

## v3.5.3 (2026-07-12)

- 서명된 Windows 실행 파일 추가.

## v3.5.2 (2026-07-11)

- 솔라 가이드 열기 및 탐색 개선.
- 편성 화면에서 도전 시작 개선.
- 캐릭터 인식 관련 문제 수정.

## v3.5.1 (2026-07-11)

- 악몽 둥지 파밍 업데이트.
- 캐릭터 및 작업 이름 번역 업데이트.
- 자동 로그인 개선.

## v3.5.0 (2026-07-10)

- 양양 신규 형태 자동 전투 추가.
- 무음구역 파밍 업데이트.
- 예비 스태미나 사용 관련 문제 수정.
- 낙원 도전 실패 후 복귀 개선.
- 캐릭터 교체 개선.

## v3.4.18-beta.1 (2026-07-07)

- 낙원 도전 실패 후 복귀 개선.
- 캐릭터 교체 개선.

## v3.4.17 (2026-07-01)

- 히유키, 루실라, 벨리나, 루시, 레베카 자동 전투 개선.
- 젠니, 페비 자동 전투 관련 문제 수정.
- 주간 낙원 작업 관련 문제 수정.

## v3.4.16 (2026-06-30)

- 일일 작업 이동 개선.
- 주간 낙원 작업 개선.

## v3.4.15 (2026-06-28)

- 다중 계정 로그인 및 전환 관련 문제 수정.
- 히유키, 루실라 자동 전투 개선.

## v3.4.14 (2026-06-26)

- 레베카 자동 전투 관련 문제 수정.
- 벨리나 자동 전투 개선.

## v3.4.13 (2026-06-25)

- 등반 중 잘못된 전투 감지 관련 문제 수정.
- 주간 낙원 작업 개선.

## v3.4.12 (2026-06-25)

- 린네 자동 전투 관련 문제 수정.
- 히유키, 루실라 자동 전투 개선.
- 낙원 보상 선택 관련 문제 수정.

## v3.4.11 (2026-06-24)

- 주간 낙원 작업 개선.
- 부활 순간이동 전 지도 열기 개선.
- 린네, 복링 자동 전투 개선.
- 캐릭터 및 작업 이름 번역 업데이트.

## v3.4.10 (2026-06-22)

- 레베카 자동 전투 추가.
- 루시, 루실라 자동 전투 개선.
- 캐릭터 유틸리티 단축키 설정 관련 문제 수정.

## v3.4.10-beta.1 (2026-06-21)

- 레베카 자동 전투 추가.
- 루시, 루실라 자동 전투 개선.

## v3.4.9 (2026-06-21)

- 전투 상태 감지 관련 문제 수정.
- 캐릭터 및 작업 이름 번역 업데이트.

## v3.4.8 (2026-06-19)

- 루실라 자동 전투 개선.
- 캐릭터 교체 개선.
- 루실라, 히유키 자동 전투 개선.
- 솔라 가이드 단축키 설정 추가.
- 악몽 둥지 파밍 관련 문제 수정.
- 주간 낙원 작업 관련 문제 수정.
- 부활 순간이동 전 지도 열기 관련 문제 수정.
- 루시 자동 전투 추가.
- 캐릭터 자동 전투 개선.
- 캐릭터 인식 관련 문제 수정.

## v3.4.8-beta.4 (2026-06-18)

- 주간 낙원 작업 관련 문제 수정.
- 부활 순간이동 전 지도 열기 관련 문제 수정.

## v3.4.8-beta.3 (2026-06-18)

- 솔라 가이드 단축키 설정 추가.
- 악몽 둥지 파밍 관련 문제 수정.

## v3.4.8-beta.2 (2026-06-18)

- 캐릭터 교체 개선.
- 루실라, 히유키 자동 전투 개선.

## v3.4.8-beta.1 (2026-06-18)

- 루실라 자동 전투 개선.

## v3.4.7 (2026-06-16)

- 무음구역 파밍 관련 문제 수정.
- 일일 작업 실행 관련 문제 수정.
- 루실라 자동 전투 추가.
- 캐릭터 사망 후 파밍 재개 관련 문제 수정.
- 솔라 가이드 열기 및 탐색 관련 문제 수정.
- 주간 낙원 작업 추가.
- 게임 내 메시지 건너뛰기 업데이트.
- 선택한 캐릭터 코드 모드 저장 추가.
- 에이메스, 히유키 자동 전투 개선.
- 플로로, 파수인 자동 전투 개선.
- 루실라 자동 전투 추가.
- 벨리나, 카르티시아, 린네 자동 전투 개선.
- 일일 작업 후 남은 스태미나 소모 추가.

## v3.4.7-beta.9 (2026-06-16)

- 일일 작업 후 남은 스태미나 소모 추가.

## v3.4.7-beta.8 (2026-06-16)

- 루실라 자동 전투 추가.
- 벨리나, 카르티시아, 린네 자동 전투 개선.

## v3.4.7-beta.7 (2026-06-15)

- 주간 낙원 작업 추가.
- 플로로, 파수인 자동 전투 개선.

## v3.4.7-beta.6 (2026-06-15)

- 게임 내 메시지 건너뛰기 업데이트.
- 선택한 캐릭터 코드 모드 저장 추가.
- 에이메스, 히유키 자동 전투 개선.

## v3.4.7-beta.5 (2026-06-14)

- 주간 낙원 작업 개선.

## v3.4.7-beta.4 (2026-06-14)

- 주간 낙원 작업 추가.

## v3.4.7-beta.3 (2026-06-14)

- 솔라 가이드 열기 및 탐색 관련 문제 수정.

## v3.4.7-beta.2 (2026-06-14)

- 루실라 자동 전투 추가.
- 캐릭터 사망 후 파밍 재개 관련 문제 수정.

## v3.4.7-beta.1 (2026-06-12)

- 무음구역 파밍 관련 문제 수정.
- 일일 작업 실행 관련 문제 수정.

## v3.4.6 (2026-06-11)

- 앱 시작 후 런처를 자동으로 닫습니다.

## v3.4.5-beta.2 (2026-06-11)

- 앱 시작 후 런처를 자동으로 닫습니다.

## v3.4.5-beta.1 (2026-06-11)

- 앱 시작 후 런처를 자동으로 닫습니다.

## v3.4.4 (2026-06-10)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.4.3 (2026-06-10)

- 일일 작업 실행 관련 문제 수정.

## v3.4.2 (2026-06-09)

- 일일 활동 보상 수령 관련 문제 수정.

## v3.4.1 (2026-06-09)

- 일일 작업 실행 관련 문제 수정.
- 도전 순간이동 관련 문제 수정.
- 솔라 가이드 열기 및 탐색 업데이트.

## v3.4.0 (2026-06-09)

- 게임 3.4 호환성 업데이트.
- 솔라 가이드 열기 및 탐색 업데이트.
- 글로벌 서버 로그인 창 관련 문제 수정.

## v3.3.81-beta.1 (2026-06-06)

- 글로벌 서버 로그인 창 관련 문제 수정.

## v3.3.80 (2026-06-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.79 (2026-06-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.78 (2026-06-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.77 (2026-06-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.76 (2026-06-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.75 (2026-06-06)

- 글로벌 서버 로그인 창 관련 문제 수정.
- 일일 작업 실행 관련 문제 수정.
- 런처 업데이트.
- 커스텀 캐릭터 코드 편집기 개선.
- 캐릭터 및 작업 이름 번역 개선.
- 보상 2배 이벤트 중 순간이동 관련 문제 수정.
- PATH 환경 변수가 없을 때 시작 관련 문제 수정.

## v3.3.75-beta.6 (2026-06-05)

- PATH 환경 변수가 없을 때 시작 관련 문제 수정.

## v3.3.75-beta.5 (2026-06-05)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.75-beta.4 (2026-06-05)

- 커스텀 캐릭터 코드 편집기 개선.
- 캐릭터 및 작업 이름 번역 개선.
- 보상 2배 이벤트 중 순간이동 관련 문제 수정.

## v3.3.75-beta.3 (2026-06-05)

- 런처 업데이트.

## v3.3.75-beta.2 (2026-06-05)

- 일일 작업 실행 관련 문제 수정.

## v3.3.75-beta.1 (2026-06-05)

- 글로벌 서버 로그인 창 관련 문제 수정.

## v3.3.74 (2026-06-05)

- 서명된 Windows 실행 파일 업데이트.

## v3.3.73 (2026-06-04)

- 서명된 Windows 실행 파일 추가.

## v3.3.72 (2026-06-03)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.71 (2026-06-03)

- 커스텀 캐릭터 코드 편집기 추가.

## v3.3.70 (2026-06-03)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.69 (2026-06-01)

- 치사 자동 전투 개선.
- 앱 인터페이스 개선.

## v3.3.68 (2026-06-01)

- 반자동 로그라이크 작업 관련 문제 수정.

## v3.3.67 (2026-06-01)

- 자동 로그인 관련 문제 수정.
- 일일 작업 실행 개선.

## v3.3.66 (2026-05-31)

- 월정액 보상 처리 관련 문제 수정.
- 자동 로그인 관련 문제 수정.

## v3.3.65 (2026-05-30)

- 히유키 자동 전투 관련 문제 수정.
- 코스트 4 보스 에코 파밍 개선.

## v3.3.64 (2026-05-30)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.63 (2026-05-30)

- 런처 업데이트.

## v3.3.62 (2026-05-30)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.61 (2026-05-30)

- 업데이트 내역 표시 추가.

## v3.3.60 (2026-05-30)

- 일일 작업 이동 관련 문제 수정.
- 유노 자동 전투 개선.
- 일일 작업 완료 후 종료 관련 문제 수정.

## v3.3.59 (2026-05-28)

- 린네 자동 전투 개선.

## v3.3.58 (2026-05-28)

- 플로로 자동 전투 관련 문제 수정.

## v3.3.57 (2026-05-28)

- 캐릭터 교체 관련 문제 수정.
- 전투 타겟 지정, 쿨타임 검사 및 교체 개선.

## v3.3.56 (2026-05-26)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.55 (2026-05-26)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.54 (2026-05-26)

- 플로로 자동 전투 개선.

## v3.3.53 (2026-05-26)

- 앱 시작 관련 문제 수정.

## v3.3.52 (2026-05-26)

- 설정에서 게임 UID 숨기기 추가.

## v3.3.51 (2026-05-25)

- NVIDIA 그래픽 설정 안내 업데이트.
- 악몽 둥지 파밍 관련 문제 수정.

## v3.3.50 (2026-05-24)

- NVIDIA 그래픽 설정 안내 업데이트.
- 캐릭터 자동 전투 개선.

## v3.3.49 (2026-05-24)

- 캐릭터 자동 전투 개선.
- 이름 없는 탐구자 파밍 관련 문제 수정.

## v3.3.48 (2026-05-24)

- 선택한 코스트 4 보스로 직접 순간이동 추가.
- 일일 작업 옵션 그룹화 추가.
- 도전 순간이동 개선.
- 에이메스 자동 전투 개선.
- 에이메스, 데니아, 치사 자동 전투 개선.

## v3.3.47-beta.1 (2026-05-23)

- 선택한 코스트 4 보스로 직접 순간이동 추가.
- 일일 작업 옵션 그룹화 추가.
- 도전 순간이동 개선.
- 에이메스 자동 전투 개선.

## v3.3.46 (2026-05-22)

- 캐릭터 자동 전투 관련 문제 수정.

## v3.3.45 (2026-05-22)

- 캐릭터 자동 전투 개선.
- 캐릭터 사망 후 파밍 재개 추가.

## v3.3.44 (2026-05-22)

- 캐릭터 자동 전투 관련 문제 수정.

## v3.3.43 (2026-05-21)

- 캐릭터 자동 전투 관련 문제 수정.

## v3.3.42 (2026-05-21)

- 캐릭터 교체 업데이트.

## v3.3.41 (2026-05-21)

- 데니아 자동 전투 추가.

## v3.3.40 (2026-05-21)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.39 (2026-05-21)

- 일시 정지 작업 재개 및 로그 내보내기 관련 문제 수정.

## v3.3.38 (2026-05-20)

- 다중 계정 일일 작업 개선.
- 에코 일괄 강화 개선.

## v3.3.37 (2026-05-20)

- 다중 계정 로그인 및 전환 추가.
- UI 탐색 및 그래픽 필터 안내 개선.

## v3.3.36 (2026-05-18)

- 다중 계정 일일 작업 개선.

## v3.3.35 (2026-05-18)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.34 (2026-05-18)

- 에코 일괄 강화 관련 문제 수정.

## v3.3.33 (2026-05-17)

- 원치 않는 마우스 이동 방지 관련 문제 수정.

## v3.3.32 (2026-05-17)

- 다중 계정 로그인 및 전환 관련 문제 수정.

## v3.3.31 (2026-05-17)

- 인식 템플릿 누락 관련 문제 수정.

## v3.3.30 (2026-05-17)

- 다중 계정 일일 작업 개선.

## v3.3.29 (2026-05-17)

- 다중 계정 일일 작업 관련 문제 수정.
- 게임 내 메시지 건너뛰기 업데이트.

## v3.3.28 (2026-05-16)

- 다중 계정 일일 작업 관련 문제 수정.

## v3.3.27 (2026-05-15)

- 솔라 가이드 열기 및 탐색 개선.

## v3.3.26 (2026-05-14)

- 예비 스태미나 사용 관련 문제 수정.
- 보상 2배 이벤트 중 순간이동 업데이트.

## v3.3.25 (2026-05-13)

- 캐릭터 사망 후 파밍 재개 관련 문제 수정.
- 페비, 로코코 자동 전투 개선.

## v3.3.23 (2026-05-09)

- 이름 없는 탐구자 파밍 관련 문제 수정.

## v3.3.22 (2026-05-09)

- 예비 스태미나 사용 관련 문제 수정.

## v3.3.21 (2026-05-08)

- 에코 강화 성공 후 일시 정지 추가.
- 보스 전투 후 힐러로 교체 추가.

## v3.3.20 (2026-05-08)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.19 (2026-05-08)

- 카르티시아 자동 전투 개선.

## v3.3.18 (2026-05-07)

- 다중 계정 일일 작업 개선.
- 모니에, 히유키, 시그리카 자동 전투 개선.
- 다운로드 링크 업데이트.

## v3.3.17 (2026-05-06)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.3.16 (2026-05-06)

- 일일 작업 실행 관련 문제 수정.
- 도전 순간이동 관련 문제 수정.

## v3.3.15 (2026-05-06)

- 모니에의 대체 스킨 인식 추가.

## v3.3.14 (2026-05-04)

- 캐릭터 강공격 관련 문제 수정.

## v3.3.13 (2026-05-04)

- 히유키 자동 전투 개선.

## v3.3.12 (2026-05-04)

- 히유키 자동 전투 추가.
- GPU 문자 인식용 그래픽 드라이버 검사 추가.

## v3.3.11 (2026-05-03)

- 전투 후 에코 수집을 위한 캐릭터 교체 관련 문제 수정.

## v3.3.10 (2026-05-03)

- 악몽 둥지 파밍 업데이트.

## v3.3.9 (2026-05-03)

- 에코 일괄 강화 업데이트.

## v3.3.8 (2026-05-03)

- 문자 인식 관련 문제 수정.

## v3.3.7 (2026-05-03)

- 대화 및 임무 건너뛰기 업데이트.
- 월정액 보상 처리 관련 문제 수정.

## v3.3.6 (2026-05-02)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.5 (2026-05-02)

- 에코 일괄 합성 관련 문제 수정.

## v3.3.4 (2026-05-02)

- 다중 계정 로그인 및 전환 관련 문제 수정.

## v3.3.3 (2026-04-30)

- 캐릭터 강공격 관련 문제 수정.

## v3.3.2 (2026-04-30)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.3.1 (2026-04-30)

- 게임 3.3 호환성 업데이트.

## v3.2.12 (2026-04-25)

- 다운로드 링크 업데이트.

## v3.2.11 (2026-04-23)

- NPU 문자 인식 개선.

## v3.2.10 (2026-04-21)

- 시그리카 자동 전투 개선.

## v3.2.9 (2026-04-21)

- 다중 계정 로그인 및 전환 관련 문제 수정.

## v3.2.8 (2026-04-14)

- 게임 내 메시지 건너뛰기 개선.
- 한국어 UI 번역 업데이트.

## v3.2.7 (2026-04-12)

- NPU 드라이버 업데이트 안내 추가.

## v3.2.6 (2026-04-12)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.2.5 (2026-04-09)

- 게임 내 메시지 건너뛰기 추가.

## v3.2.4 (2026-04-08)

- 대화 및 임무 건너뛰기 관련 문제 수정.

## v3.2.3 (2026-04-08)

- 에코 일괄 합성 개선.
- 번체 중국어 에코 합성 추가.

## v3.2.2 (2026-04-07)

- 트리거 작업 활성화 스위치 관련 문제 수정.

## v3.2.1 (2026-04-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.2.0 (2026-04-06)

- 캐릭터 인식 개선.

## v3.1.94 (2026-04-04)

- 클라우드 게임 지원 제거.
- 도전 순간이동 관련 문제 수정.
- 에이메스, 린네, 모니에 자동 전투 개선.

## v3.1.93 (2026-04-01)

- 다중 계정 로그인 및 전환 개선.
- 루크 · 헤르센 자동 전투 개선.

## v3.1.92 (2026-03-30)

- 시그리카 자동 전투 관련 문제 수정.

## v3.1.91 (2026-03-30)

- 게임 업데이트 후 재시작 대기 개선.
- 모니에 자동 전투 개선.

## v3.1.90 (2026-03-26)

- 일일 작업 완료 후 종료 추가.
- 계정별 작업 설정 추가.
- 자동 로그인 개선.

## v3.1.89 (2026-03-24)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.88 (2026-03-24)

- 자동 로그인 관련 문제 수정.
- 다중 계정 로그인 및 전환 추가.

## v3.1.87 (2026-03-24)

- 전투 상태 감지 관련 문제 수정.
- 무음구역 보상 수령 개선.
- 전투 타겟 지정, 쿨타임 검사 및 교체 개선.

## v3.1.86 (2026-03-23)

- 캐릭터 자동 전투 관련 문제 수정.

## v3.1.85 (2026-03-23)

- Bilibili 클라이언트 로그인 추가.

## v3.1.84 (2026-03-22)

- 중국 서버 로그인 창 조작 추가.

## v3.1.83 (2026-03-21)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.1.82 (2026-03-20)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.81 (2026-03-20)

- 무음구역 파밍 관련 문제 수정.

## v3.1.80 (2026-03-20)

- 시그리카 자동 전투 추가.

## v3.1.79 (2026-03-20)

- 무음구역 파밍 관련 문제 수정.
- 예약 작업 실행 추가.
- 일일 활동 보상 수령 관련 문제 수정.

## v3.1.78 (2026-03-18)

- 다운로드 링크 업데이트.

## v3.1.77 (2026-03-18)

- 아우구스타 자동 전투 개선.

## v3.1.76 (2026-03-18)

- 이름 없는 탐구자 파밍 추가.
- 자동 로그인 개선.
- 도전 순간이동 개선.

## v3.1.75 (2026-03-17)

- 에코 옵션 인식 및 필터링 관련 문제 수정.

## v3.1.74 (2026-03-17)

- 에코 옵션 인식 및 필터링 관련 문제 수정.

## v3.1.73 (2026-03-17)

- 에코 일괄 강화 개선.
- 무음구역 보상 수령 관련 문제 수정.
- 월정액 보상 처리 관련 문제 수정.

## v3.1.72 (2026-03-16)

- 전투 후 에코 수집을 위한 캐릭터 교체 관련 문제 수정.
- 대화 및 임무 건너뛰기 개선.

## v3.1.71 (2026-03-14)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.1.70 (2026-03-13)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.69 (2026-03-13)

- 에이메스, 린네 자동 전투 개선.

## v3.1.68 (2026-03-13)

- 에이메스, 린네 자동 전투 개선.

## v3.1.67 (2026-03-13)

- 월정액 보상 처리 업데이트.

## v3.1.66 (2026-03-13)

- 월정액 보상 처리 업데이트.
- 게임 창 변경 중 캡처 오류 관련 문제 수정.

## v3.1.65 (2026-03-11)

- NPU 문자 인식 개선.
- 에코 일괄 강화 관련 문제 수정.

## v3.1.63 (2026-03-10)

- NPU 문자 인식 개선.

## v3.1.62 (2026-03-09)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.61 (2026-03-09)

- 예약 작업 실행 추가.
- 캐릭터 및 작업 이름 번역 업데이트.
- 벨리나 자동 전투 개선.

## v3.1.59 (2026-03-09)

- 예약 작업 실행 추가.

## v3.1.58 (2026-03-09)

- Intel Ultra NPU 자동 선택 관련 문제 수정.
- 치사 자동 전투 개선.

## v3.1.57 (2026-03-07)

- NPU 문자 인식 관련 문제 수정.
- 치사 자동 전투 추가.

## v3.1.56 (2026-03-06)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.55 (2026-03-06)

- Intel Ultra NPU 자동 선택 개선.

## v3.1.54 (2026-03-05)

- Intel Ultra NPU 자동 선택 추가.

## v3.1.53 (2026-03-03)

- 에코 강화 작업을 중국어 UI에서만 표시합니다.

## v3.1.52 (2026-03-03)

- 솔라 가이드 열기 및 탐색 개선.

## v3.1.51 (2026-03-02)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.50 (2026-03-02)

- 아우구스타 자동 전투 관련 문제 수정.

## v3.1.49 (2026-03-02)

- 전투 타겟 지정, 쿨타임 검사 및 교체 개선.
- 에이메스 자동 전투 개선.

## v3.1.48 (2026-03-02)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.47 (2026-03-02)

- 전투 타겟 지정, 쿨타임 검사 및 교체 관련 문제 수정.
- 무음구역 파밍 관련 문제 수정.

## v3.1.46 (2026-03-01)

- 전투 중 유틸리티 부유 장치 검사 개선.
- 파수인, 벨리나 자동 전투 관련 문제 수정.

## v3.1.45 (2026-02-28)

- 파수인, 벨리나 자동 전투 개선.

## v3.1.44 (2026-02-28)

- 에코 강화 전 동시 튜닝 활성화 안내 추가.

## v3.1.43 (2026-02-28)

- 일일 작업 실행 관련 문제 수정.
- 코스트 4 보스 에코 파밍 관련 문제 수정.

## v3.1.42 (2026-02-28)

- 일일 작업 실행 개선.
- 자동 로그인 개선.
- 방랑자 자동 전투 개선.

## v3.1.41 (2026-02-27)

- 린네 자동 전투 개선.

## v3.1.40 (2026-02-27)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.39 (2026-02-27)

- 일일 작업이 튜닝 화면에서 멈추는 현상 관련 문제 수정.

## v3.1.38 (2026-02-27)

- 전투 종료 후 일반 공격 지속 관련 문제 수정.

## v3.1.37 (2026-02-27)

- 클라우드 게임 지원 관련 문제 수정.

## v3.1.36 (2026-02-26)

- 에코 옵션 인식 및 필터링 개선.

## v3.1.35 (2026-02-26)

- 에코 치명타 옵션 검사 개선.

## v3.1.34 (2026-02-26)

- 에코 강화 후 인벤토리 화면 유지 관련 문제 수정.

## v3.1.33 (2026-02-26)

- 설정에서 캡처 방식 변경 추가.

## v3.1.32 (2026-02-26)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.31 (2026-02-26)

- 루크 · 헤르센 자동 전투 추가.

## v3.1.30 (2026-02-26)

- 디버그 앱 빌드 추가.

## v3.1.29 (2026-02-25)

- 화면 캡처 개선.

## v3.1.28 (2026-02-25)

- 전투 종료 후 일반 공격 지속 관련 문제 수정.

## v3.1.27 (2026-02-25)

- 캐릭터 인식 개선.

## v3.1.26 (2026-02-25)

- 시작 시간 초과 관련 문제 수정.

## v3.1.25 (2026-02-24)

- 오디오 장치 없이 백그라운드 음소거 상태로 시작 관련 문제 수정.

## v3.1.24 (2026-02-24)

- 시작 시간 초과 관련 문제 수정.
- 대화 및 임무 건너뛰기 개선.

## v3.1.23 (2026-02-24)

- 캐릭터 인식 관련 문제 수정.

## v3.1.22 (2026-02-24)

- 에코 치명타 옵션 검사 개선.

## v3.1.21 (2026-02-24)

- 에코 일괄 합성 개선.
- 에코 옵션 인식 및 필터링 업데이트.
- 전투 종료 후 일반 공격 지속 관련 문제 수정.
- 에코 일괄 강화 관련 문제 수정.

## v3.1.20 (2026-02-23)

- 전투 종료 후 일반 공격 지속 관련 문제 수정.

## v3.1.19 (2026-02-19)

- 모니에 자동 전투 업데이트.
- 일일 작업 실행 관련 문제 수정.

## v3.1.18 (2026-02-18)

- 클라우드 게임 HDR 캡처 추가.

## v3.1.17 (2026-02-18)

- 클라우드 게임 지원 관련 문제 수정.
- 스태미나 인식 및 소모 개선.

## v3.1.16 (2026-02-18)

- 에코 주옵션 일괄 변경 추가.

## v3.1.15 (2026-02-18)

- 강화 중 에코 잠금 유지 관련 문제 수정.

## v3.1.14 (2026-02-18)

- 강화 중 에코 잠금 유지 관련 문제 수정.

## v3.1.13 (2026-02-18)

- 코스트 4 보스 에코 파밍 관련 문제 수정.

## v3.1.12 (2026-02-17)

- 에코 일괄 강화 관련 문제 수정.
- 일일 작업 이동 개선.

## v3.1.11 (2026-02-16)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.1.10 (2026-02-16)

- 힐러 출전 시간 및 교체 우선순위 개선.
- 에이메스 자동 전투 개선.

## v3.1.9 (2026-02-16)

- 에이메스 자동 전투 개선.
- 힐러 출전 시간 및 교체 우선순위 개선.
- 코스트 4 보스 에코 파밍 개선.

## v3.1.8 (2026-02-15)

- 에코 일괄 합성 관련 문제 수정.
- 에이메스 자동 전투 관련 문제 수정.

## v3.1.7 (2026-02-15)

- 에코 일괄 강화 관련 문제 수정.

## v3.1.6 (2026-02-15)

- 에이메스 자동 전투 개선.

## v3.1.5 (2026-02-14)

- 에이메스 자동 전투 개선.
- 모니에 자동 전투 업데이트.

## v3.1.4 (2026-02-13)

- 에이메스 자동 전투 개선.

## v3.1.3 (2026-02-13)

- 에이메스 자동 전투 개선.

## v3.1.2 (2026-02-13)

- 에이메스, 모니에 자동 전투 개선.

## v3.1.1 (2026-02-12)

- 에코 일괄 강화 개선.

## v3.1.0 (2026-02-12)

- 에코 일괄 강화 추가.

## v3.0.35 (2026-02-12)

- 유틸리티 휠 자동 전환 제거.
- 원치 않는 마우스 이동 방지 개선.
- 전투 후 에코 수집을 위한 캐릭터 교체 관련 문제 수정.

## v3.0.34 (2026-02-11)

- 전투 상태 감지 개선.

## v3.0.33 (2026-02-11)

- 앱 시작 개선.
- 전투 후 에코 수집을 위한 캐릭터 교체 개선.
- 악몽 둥지 파밍 개선.

## v3.0.32 (2026-02-11)

- 전투 상태 감지 관련 문제 수정.

## v3.0.31 (2026-02-11)

- 라이트 테마 추가.
- 런처 창 표시 관련 문제 수정.

## v3.0.30 (2026-02-11)

- 클라우드 게임 지원 관련 문제 수정.

## v3.0.29 (2026-02-09)

- 에이메스 자동 전투 개선.

## v3.0.28 (2026-02-08)

- 악몽 둥지 파밍 개선.

## v3.0.27 (2026-02-07)

- 무음구역 파밍 업데이트.
- 린네, 모니에 자동 전투 개선.
- 악몽 둥지 파밍 개선.
- 전투 상태 감지 개선.

## v3.0.26 (2026-02-06)

- 에이메스 자동 전투 추가.
- 치사 자동 전투 개선.
- 창의 자동 16:9 조정 추가.

## v3.0.25 (2026-01-30)

- 구형 Windows의 클라우드 게임 지원 제거.

## v3.0.24 (2026-01-30)

- 창의 자동 16:9 조정 제거.

## v3.0.23 (2026-01-29)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.0.22 (2026-01-29)

- 클라우드 게임 지원 개선.
- 런처 창 표시 관련 문제 수정.

## v3.0.21 (2026-01-21)

- 게임 업데이트 후 재시작 대기 개선.

## v3.0.20 (2026-01-20)

- 전투 중 작업 중지 관련 문제 수정.

## v3.0.19 (2026-01-20)

- 전투 상태 감지 개선.
- 전투 중 상호작용 키 처리 개선.
- 악몽 둥지 파밍 개선.
- 산화, 젠니 자동 전투 개선.
- 공명 해방 사용 타이밍 개선.

## v3.0.18 (2026-01-16)

- 전투 후 에코 수집을 위한 캐릭터 교체 개선.

## v3.0.17 (2026-01-16)

- 모니에 자동 전투 개선.

## v3.0.16 (2026-01-15)

- 모니에 자동 전투 추가.

## v3.0.15 (2026-01-13)

- 전투 후 에코 수집을 위한 캐릭터 교체 개선.

## v3.0.14 (2026-01-11)

- 클라우드 게임 안내 업데이트.

## v3.0.13 (2026-01-10)

- Hyvatia 보스 파밍 추가.
- 스태미나 인식 및 소모 개선.

## v3.0.12 (2026-01-09)

- 루파 자동 전투 개선.

## v3.0.11 (2026-01-08)

- 다중 모니터 창 처리 개선.
- 게임 업데이트 후 자동 재시작 개선.

## v3.0.10 (2026-01-07)

- 게임 업데이트 후 자동 재시작 추가.

## v3.0.9 (2026-01-07)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.0.8 (2026-01-01)

- 전투 중 상호작용 키 처리 개선.
- 일일 작업 실행 개선.

## v3.0.7 (2025-12-29)

- 전투 중 상호작용 키 처리 개선.
- 응소의 영역 15회 도전 추가.

## v3.0.6 (2025-12-29)

- 일일 스태미나 소모 전 악몽 둥지 실행 순서 업데이트.

## v3.0.5 (2025-12-28)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.0.4 (2025-12-28)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.0.3 (2025-12-28)

- 악몽 둥지 파밍 관련 문제 수정.

## v3.0.2 (2025-12-27)

- 유지보수 버전. 추가로 기록된 사용자 대상 변경 사항은 없습니다.

## v3.0.1 (2025-12-27)

- 악몽 둥지 파밍 개선.
- 악몽 군락 파밍 개선.

## v3.0.0 (2025-12-27)

- 일일 작업 그룹의 악몽 둥지 및 군락 분류 업데이트.
- 악몽 둥지 파밍 개선.
- 악몽 군락 파밍 개선.
