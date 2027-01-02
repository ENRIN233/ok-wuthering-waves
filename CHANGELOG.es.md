# Changelog

El historial comienza en v3.0.0.

> v3.9.x es la línea de versiones de este proyecto, posterior a la v3.8.21 upstream.

## 4.0.7-beta.2 (2027-01-02)
- Beta de auditoría completa de escalado/reconocimiento `2K` (`2560x1440`) y correcciones de logs recientes (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): ajusta `to_y` de OCR en `GardenTask` (`0.956→0.925`) para evitar leer glifos decorativos inferiores (3/3 capturas reales correctas); elimina `returning_to_main=True` inválido en `BaseWWTask.py:1132` y cambia `guide_targets`/`NightmareNestTask`/`DailyTask`/`MergeEchoTask` a `_find_best_feature` eliminando los avisos `too many 2`; escala `min_amp` y `min_width` FFT en `Changli`/`Lupa`/`Carlotta`/`Zhezhi`/`Phoebe`/`Ciaccona` (48/48 OK), corrige `Phoebe.confession_ready` (`hcenter=True`) y `Zani` (`257→255`); añade respaldo a resolución completa en `CombatCheck.check_f_break`, guarda post-redimensionado en `FeatureSet`, escalado de `isolate_gua_strokes`/`boss_health_box`/`click_boss_octagon`/tolerancia F2, `round()` en `wastes_run._region`, `fatigue_readers(k)[0]` en `MatrixTask.read_level`, y `get_monitor_rect_for_hwnd()` para multimonitor y `2K` sin bordes en modo `Auto` con validación de área cliente.

## 4.0.7-beta.1 (2026-12-31)
- Beta que corrige la ocultación automática del cursor en la nube cuando la regla oficial `.custom-cursor * !important` la sobrescribía (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/cloud_input.py` eleva `HIDE_CURSOR_JS` (`version: 2`) a `:root:not(#__okww_no_cursor)` (especificidad `1,1,0`, incluyendo `::before`/`::after`), actualiza estilos previos y restaura al desactivar la opción; `_evaluate()` recorre `page.frames` omitiendo iframes sin contexto de ejecución para evitar esperas de 30s.

## v4.0.6 (2026-12-31)
- Lanzamiento formal de corrección urgente: soluciona el cierre inmediato de la ventana del juego en la nube tras abrirse (dispara la compilación CI de paquetes portables): implementa `Page.on(event, handler)` con deduplicación en `ok/device/browser_cdp.py` y despacha los listeners de `'load'` (con aislamiento de excepciones) dentro de `Page._on_lifecycle()` para el frame principal, corrigiendo el `AttributeError` provocado por `self.page.on('load', self._on_page_load)` en `browser.py:354` (bucle de apertura/cierre, esperas de 5s y cierre forzado por `ExitWatchdog`) y restaurando el reinicio de `pointer_lock_epoch`. También incluye las 8 imágenes de `docs/images/` (`481fd24`).

## v4.0.5 (2026-12-31)
- Lanzamiento formal que consolida `4.0.4-beta.1`–`4.0.4-beta.2`, `4.0.5-beta.1`–`4.0.5-beta.7` y el nuevo `README.md` ilustrado (dispara la compilación CI de paquetes portables): sincronización delta dual (`coco-ww v4.0.16` con `算力支援`, 46 tarjetas reales, fatiga 1080p→2K, arrastre de filas, arreglo #18 y `okww #2002/#2006`); Liquid Glass con desenfoque `0.5×+4×` (`2.50ms` reapertura), borde único `snap_hairline`, 2 paletas claras (`Ice Porcelain` / `Wuthering Mist`), `RunBar` y `ConnectionPopover` de `468px` sin encogimiento ni recorte y altura corregida en `ComboBox`; animación elástica continua a `165 Hz` (`ENTER 314.2ms / 160.9 FPS`, `EXIT 148.2ms / 159.6 FPS`, `delta=0.0000`); auditoría Apple Design de 4 lotes, `EndgameTab` Plan A con carga diferida (**`68×`** más rápido), `AxisRecorderTab` de 3 columnas legible en ventanas estrechas, taller con vista previa, pestaña de permisos/restauración segura, UI previa de gacha restaurada y `README.md` renovado con 8 capturas en `docs/images/`.

## 4.0.5-beta.7 (2026-12-31)
- Beta que optimiza de forma simétrica y continua las curvas de apertura y cierre de `Popover` / `ConnectionPopover`, eliminando el parón final y el corte abrupto (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `popover.py` reemplaza el cierre por un resorte con objetivo sobrepasado (`damping=1.0, response=0.30s → -0.22`, corte en `p<=0.015`, `dy=-32px`) y fundido `C¹` `smoothstep` hasta **`0.000`** (`220→148.2ms`, **`159.6 FPS`**); ajusta la apertura a `damping=0.74, response=0.24s, epsilon=0.004, velocity_epsilon=0.08` (**`419.1→314.2ms`**, **`160.9 FPS`**, pico `1.031`) con `smoothstep` `0.52→1.00`; mantiene continuidad exacta en interrupciones (`delta=0.0000`) y conecta `Popover.closing` en `run_bar.py` para girar la flecha al instante.

## 4.0.5-beta.6 (2026-12-31)
- Beta con desenfoque gaussiano translúcido real, borde único en esquinas redondeadas y animación elástica tipo «pañuelo» a `165 Hz` en `Popover` / `ConnectionPopover` (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `glass.py`/`connection.py`/`inputs.py` reajustan `blur_sigma=8.0, wash_alpha=0.60/0.58, sat_boost=1.24` y usan captura `0.5×` + desenfoque `4×` (reapertura **`30.41→2.50ms`**); `paint_glass_rim()` elimina el anillo interior dejando una sola línea `snap_hairline` (verificado a `4×`); `popover.py` añade `_PopoverRevealOverlay` (`damping=0.76, response=0.28s`, rebote `~2.5%`, inversión en vuelo y desenfoque desde el fotograma 0) recortando el área repintada en **`-79.5%`** hasta **`168.6 FPS` (mediana `5.93ms`, apertura `10.39ms`)**.

## 4.0.5-beta.5 (2026-12-31)
- Beta con `RunBar` y `ConnectionPopover` Liquid Glass de igual ancho (`468px`, Plan 1), corrección del encogimiento `-200px` y recorte derecho al hacer clic, escarchado lechoso limpio y 2 paletas claras seleccionables (`Ice Porcelain` / `Wuthering Mist`; sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `theme.py`/`config.py`/`MainWindow.py`/`settings_page.py` añaden `LIGHT_PALETTES` con jerarquía de 4 niveles (`porcelain` predeterminada / `wuthering`, modo oscuro intacto) y selector persistente en Ajustes; `glass.py` ajusta el desenfoque a `blur_sigma=14.0, sat_boost=1.06, wash_alpha=0.89` eliminando manchas y reforzando el borde y la sombra en modo claro; `run_bar.py` sube a `HEIGHT=42` con cápsula de espera de `468px` alineada (`edge_dx=(0,0)`); `connection.py` actualiza la selección en el sitio con `_option_sig` y bloquea el ancho del `viewport` eliminando el encogimiento y la barra de desplazamiento forzada, con contenedor hundido, fila activa elevada (`3px` barra lateral) y esquinas de `18px`.

## 4.0.5-beta.4 (2026-12-31)
- Beta con `RunBar` Liquid Glass estático, `ConnectionPopover` compacto esmerilado (corrige recorte derecho) y `ComboBox` con desenfoque gaussiano (corrige el fallo de 1 solo elemento y mejora la animación; sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): añade `ok/ui/qt/kit/glass.py` (sin `QGraphics*Effect`, sin captura de escritorio, desenfoque `2×` con caché y respaldo `reduced_transparency`); actualiza `RunBar` a Liquid Glass estático Plan A sin cajas anidadas; fija el ancho de `scroll_content` en `ConnectionPopover` eliminando el recorte derecho y agrupa la captura en lista continua e interacción en 2 columnas; recalcula la altura de `ComboBox` (`≤10` ítems sin scroll) con desenfoque de fondo, despliegue anclado y píldora deslizante al pasar el cursor.

## 4.0.5-beta.3 (2026-12-31)
- Beta de sincronización delta dual (`coco-ww v4.0.15 → v4.0.16` y commits `#2002` / `#2006` de `okww` tras `v4.0.3`) integrada en la arquitectura Plan A de `EndgameTab` (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): soporte `算力支援` en matriz automática (`MatrixAidDialog` / `AidPickDialog` + vista de 3 avatares), mejora del modelo de puntuación (filtrado de partidas fallidas, suelo `25,000` para 6 cadenas, prioridad a equipos listos, contadores separados y ejecución según tabla), reintentos 3× con registro, protección del botón inferior de reintento y primer plano automático al iniciar; 46 tarjetas reales, composición `CARD_BACK`, ampliación OCR de fatiga 1080p→2K y paradas tempranas; arrastre de filas `TableRowDrag` adaptado al listado sin bordes y corrección `WinError 5` de carpetas de solo lectura en `TeamVariants` (#18); `WaitFailedException` en `BaseWWTask.walk_to_treasure` y avisos diferenciados en `DailyTask` (i18n incremental en 5 idiomas). Se omiten `CustomCharLoader.py`, `config.py`, `HomeTab.py` y `tests/*`.

## 4.0.5-beta.2 (2026-12-31)
- Beta que mejora la legibilidad de `AxisRecorderTab` en ventanas pequeñas y restaura el estilo UI previo de gacha (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/plugins/axis_recorder/RecorderTab.py` eleva `SIDEBAR_AUTO_COLLAPSE_W` a `1280` y fija `220px` mínimos al abrir (`0` al plegar), mueve `0.00s` al encabezado de `读屏` para evitar truncar `此刻 | 诊断 18 | 原图` (mín. `260px`), compacta botones `<820px` y envuelve el contador de fotogramas `<720px`, y sube `LapStrip` a `28px`; `src/gui/GachaPanel.py`, `GachaForecast.py` y `GachaManual.py` regresan a la UI de `4.0.4-beta.2` (`4df621d`) conservando únicamente los arreglos invisibles (`theme.changed`, caché LRU de armas y debounce `250ms`).

## 4.0.5-beta.1 (2026-12-31)
- Beta de auditoría y rediseño integral Apple Design en 4 lotes sobre 79 archivos (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): Lote 1 corrige fallos P0, fugas `theme.changed` y rutas críticas (`OtherTab`, caché y debounce `250ms` en `Gacha*`, LRU en `Base.small()`, `MapRoutePicture` parcial, `EndgameTab` compatibilidad/AA/limpieza, `character_code` preajustes/taller con debounce `150ms` y delegate, `BackupTab` delegate, `RecorderTab` atajos/contraste/cabezal dinámico, y `MirrorChyan`/`PluginTab`/`TemplateTab`/`ModifyListDialog`/`StartLoadingDialog`/`LogPage`/`ScheduleTaskTab`/`MarkUpWindow`/`ConnectionPopover`); Lote 2 actualiza `ok/ui/qt/kit/` (AA dual `accent_text`/`primary_bg`, accesibilidad Windows, `theme.install()` sin duplicados, radios concéntricos, iconos `more`/`save`/`archive`, `snap_hairline`/parches de esquina, `FrameClock` `60↔165Hz` y ahorro en indicadores, cola/fundido `Toast`, sombra en `ComboBox`, tono `info` unificado y 4 componentes reutilizables); Lote 3 rediseña cabecera única/`RunBar`/`TasksPage`/`SettingsPage`/`AboutTab`/`PluginTab`/`DiagnosisPage`/multicuenta/`GuideTargetPicker`/gacha/mapa/`KeyBar`/`MapOverlay`/`win32_gdi.py`/código de personaje; Lote 4 incorpora inicio diferido en `EndgameTab` (**`593.30ms → 8.69ms`**, `68×` más rápido) con teclado/menú/resaltado en vivo, mesa Pro de 3 columnas en `AxisRecorderTab`, vista previa lateral `>=880px` en taller y pestaña de permisos más restauración segura con respaldo previo en `ToolboxTab`.

## 4.0.4-beta.2 (2026-12-30)
- Rediseño Plan A de `EndgameTab` y centrado vertical de la barra de herramientas (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/gui/EndgameTab.py` integra `TabStrip('pill')` en la cabecera de cristal, unifica el botón Iniciar/Detener y añade un panel plegable de personajes (`gap=0` plegado, primera apertura `1254×715`); reemplaza la tabla de 6 columnas con `setCellWidget()` por una lista sin bordes de 4 columnas y 2 líneas con `PlanRowDelegate` y `OptionPopover` (`cellWidget=0`, `FLASHES=0`, sin scroll horizontal a `860px`); añade `_CenteredFlowLayout` para centrar verticalmente las casillas y el botón de recarga respecto al desplegable (desviación `≤ 1px`); elimina el botón Iniciar duplicado y agrupa opciones avanzadas/depuración en un panel plegable (`-564px` en matriz, `-306px` en desechos); conserva el fundido cruzado SIMD `260ms smoothstep` (`mean=0.0000`, `24/24` cambios sin deriva) y reduce `_settle_scroll_layout()` a **`2.98ms`** de mediana.

## 4.0.4-beta.1 (2026-12-30)
- Beta de correcciones tras la auditoría cruzada de `v4.0.3` (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/gui/EndgameTab.py` vuelve a usar `removeCellWidget()` en `CopiedRow` y `plain` `BUFF_COLUMN` para evitar que `updateEditorGeometries()` resucite widgets ocultos (`flashes=0`), conecta `horizontalScrollBar().rangeChanged` para recalcular la altura de la tabla usando `max(header.height(), header.sizeHint().height())`, llama a `updateGeometries()` y vacía `LayoutRequest` de abajo arriba en `_settle_scroll_layout()` eliminando el inflado de `row_host`/`wastes_box` y el salto `dy=56/66px` en `matrix` (`18/18` cambios en `1200`/`1000`/`860` con `Δy=0, Δh=0, Δview_h=0, CLIPPED=False`), y marca `snapshot_dirty` en `_set_status()`/`_set_busy()`; `src/plugins/axis_recorder/RecorderTab.py` añade `_cold_gen` para evitar la condición de carrera en `340ms` (`forced=1`) y omite recargar la misma partida; `src/mapoverlay/look.py` omite `picture()` y detección de esquinas cuando `HAS_OPTFLOW=False`; `src/plugins/character_code/tab.py` resincroniza el resaltado diff al redimensionar `editor.viewport()` o cambiar el tema (`34 → 45`).

## v4.0.3 (2026-12-30)
- Lanzamiento formal que consolida `4.0.3-beta.1`–`4.0.3-beta.9` y corrige el salto expandir→encoger de `plan_table` en `EndgameTab` (dispara la compilación CI): sincronización delta dual (`okww v4.0.3`, `ok-script 3.0.37`, `coco-ww v4.0.15`) y correcciones locales, guarda de flujo óptico para `ok-opencv-minimal`, comparación de versiones de prueba (con recarga automática), caché fija de sombras y `Dialog`/talleres acelerados por SIMD, fundido cruzado adaptativo `260ms`/`320ms` (corrigiendo escala `1.5×` DPR en Windows), `FrameClock` a `165 Hz`, animaciones divididas y diff de viewport en código de personaje (`3,000` líneas en `4.64ms`), caché/precalentamiento/`setRowHidden()`/sin ventanas emergentes/`hero_summary` sin recorte/fundido en 3 modos/`_fit_plan_table_height()`+`_settle_scroll_layout()` (`Δy=0, Δh=0`) en `EndgameTab`, y fundido de carga inicial/cambio de registro en `AxisRecorderTab`.

## 4.0.3-beta.9 (2026-12-30)
- Beta de corrección de recorte en `hero_summary` y fundido cruzado en los 3 modos de `EndgameTab` y carga inicial/cambio de registro en `AxisRecorderTab` (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/gui/EndgameTab.py` añade margen vertical y altura mínima en `hero_summary` (`2px → 7px` inferior a `1.5×` DPR); `motion.py` añade `_RegionCrossfadeOverlay` reutilizable (evita auto-oclusión y alinea redondeo); `EndgameTab` aplica fundido de `260ms` bajo `mode_tabs` (`top_y` par, `mean=0.1244`, `flashes=0`); `RecorderTab.py` difiere el primer `refresh(force=True)` a `340ms` con fundido de `260ms` y aplica `220ms` al cambiar de registro.

## 4.0.3-beta.8 (2026-12-30)
- Beta de corrección de ventanas emergentes breves en `EndgameTab`, fundido adaptativo de `320ms` en páginas pesadas y límite de `FrameClock` a `165 Hz` (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/gui/EndgameTab.py` ahora llama a `setCellWidget()` antes de `.show()` solo en widgets existentes ocultos (`TOP_LEVEL_FLASH_COUNT=0`); `ok/ui/qt/kit/motion.py` añade `PAGE_HEAVY_FADE_DURATION = 320` ms (manteniendo `260ms` en páginas ligeras); `ok/ui/qt/kit/spring.py` eleva el tope de `_FrameClock` de `120 Hz` (`8ms`) a `165 Hz` (`6ms`).

## 4.0.3-beta.7 (2026-12-30)
- Beta de animaciones divididas en código de personaje, diff de viewport y caché/precalentamiento/ocultación de filas en EndgameTab (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/plugins/character_code/tab.py` restaura el indicador `150ms RectSpring` en la lista izquierda, añade fundido SIMD `220ms smoothstep` en `editor_frame`, caché de diff y resaltado solo en líneas visibles (`3,000` líneas en `4.64ms`); `motion.py`/`MainWindow.py`/`EndgameTab.py` añaden caché LRU opt-in con precalentamiento inactivo (`154.0ms → 45.1ms` primera vez, `14.9ms` repetida), `setRowHidden()` (`matrix → tower` `162.94ms → 28.18ms`), `excluded_table` diferida y `_deferred_replan` a `320ms`.

## 4.0.3-beta.6 (2026-12-30)
- Beta de corrección de escala en fundidos cruzados con alto DPI (`1.5×`) en Windows (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `_CrossfadeBlender.prepare()` en `ok/ui/qt/kit/motion.py` ahora conserva `eff_dpr` y se eliminó `painter.resetTransform()` en `motion.py` y `ok/ui/qt/kit/dialogs.py`, corrigiendo el efecto donde los fotogramas se dibujaban `1.5×` más grandes y volvían a su tamaño al finalizar (verificado en `windows` QPA real `DPR=1.5` con `max=0`, `4.44ms/fotograma`).

## 4.0.3-beta.5 (2026-12-30)
- Beta de fundido cruzado global y `Dialog` opaco acelerado por SIMD (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `ok/ui/qt/kit/motion.py` unifica todas las transiciones de `AnimatedStackedWidget` en un fundido cruzado `260ms smoothstep` sin rebote e incorpora `_CrossfadeBlender` con `cv2.addWeighted` (evita la caída de `setOpacity()` en Qt 6 a `1.5×` DPR: `1200×800@1.5×` `13.67ms → 3.52ms/fotograma`, `1920×1080@1.5×` `30.60ms → 7.63ms/fotograma`, con respaldo Qt, reversión continua y recorte redondeado de `12px`); `ok/ui/qt/kit/dialogs.py` convierte todos los `Dialog` (incl. talleres) a fundido opaco precompuesto (`220ms`/`170ms`, sin redibujar el fondo ni pasos de 1px: `1200×800@1.0×` `5.60ms → 0.43ms`, `1.5×` `15.80ms → 3.52ms`); `surface.py` cambia `paint_ambient_shadow(smooth=False)` por defecto (`4.3×` más rápido en alto DPI).

## 4.0.3-beta.4 (2026-12-30)
- Beta de aceleración `4.7×` en taller/diálogos/popovers y ajuste del fundido cruzado en códigos de personaje (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `surface.py` y `popover.py` añaden `opacity` a `paint_ambient_shadow()` fijando la clave de caché en `alpha` completo (`0/16 -> 15/1` aciertos); `dialogs.py` y `tab.py` animan apertura/cierre con instantánea `QPixmap` + `setMask` y envuelven la tabla del taller con `setUpdatesEnabled(False)` (`307.85ms -> 65.23ms` en 16 fotogramas); `motion.py` limita el fundido `smoothstep` de `260ms` solo al **entrar** en la página de códigos de personaje, conservando el deslizamiento al salir.

## 4.0.3-beta.3 (2026-12-30)
- Beta de corrección de detección de actualizaciones de prueba (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `is_greater_version()` en `pyappify/versions.py` ahora prioriza `version_tag_key()` (`alpha < beta < rc < release` y sufijos numéricos), corrigiendo el fallo al comparar `4.0.3-beta.2` vs `4.0.3-beta.1` que mostraba erróneamente «sin actualizaciones»; `ok/ui/qt/about/UpdateCard.py` y `ok/ui/qt/util/pyappify_startup.py` priorizan `ok.util.version.compare_versions()` y activan recarga automática al alternar «Comprobar versión de prueba».

## 4.0.3-beta.2 (2026-12-30)
- Beta de corrección del cierre del mapa flotante con OpenCV mínimo y fundido cruzado sin rebote en la página de códigos de personaje (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `src/mapoverlay/look.py` añade `HAS_OPTFLOW` para evitar el `AttributeError` por ausencia de `OPTFLOW_USE_INITIAL_FLOW`/`calcOpticalFlowPyrLK` en `ok-opencv-minimal 5.1.0` (mapa, 8 rutas integradas y taller operativos; cursor experimental desactivado por defecto degradado a solo dirección horizontal); `ok/ui/qt/kit/motion.py` y `src/plugins/character_code/tab.py` sustituyen el deslizamiento elástico de `14px` por un fundido cruzado opaco de `200ms` (`ease-out cubic`, doble `QPixmap`, sin rebote, sin parpadeo negro, sin `QGraphicsOpacityEffect` e interrumpible).

## 4.0.3-beta.1 (2026-12-30)
- Beta de sincronización delta dual (`okww v4.0.2 → v4.0.3`, `ok-script 3.0.35 → 3.0.37`, `coco-ww v4.0.11 → v4.0.15`) y correcciones locales P1/P2/P3 (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): integra `ok-script 3.0.37` (reapertura WGC y omisión HDR en SDR, desacople ADB, código de salida explícito, reintento en sesión hija, `pointer_lock_mode`, `editor_factory`/`on_form_ready()`, conservando `ESC 80ms` y UI Apple-design); `okww v4.0.3` (7 correcciones, `MainQuestTask`, `boss_picker`/`TargetEditor`, `guide_targets`, `standard_fusion`, `cloud_restart`, `Mouse Lock Mode` e `i18n` incremental en 5 idiomas); `coco-ww v4.0.15` (adaptación S3 de Matriz, protección anti-reintento en arena, reinicio en dominio 4C, mapa flotante + taller de rutas adaptado a `src.plugins.axis_recorder` y `_drop_wheel_filter()`); y conserva la salida de dominio en `TowerTask`, límite de `5.0s` en `is_con_full`, `matrix_cards.py` y corrección tipográfica en `zh_CN`.

## v4.0.2 (2026-12-30)
- Lanzamiento formal que consolida `4.0.2-beta.1` junto con correcciones del cierre del taller, recuperación al cambiar a un aliado caído y mejoras en Mornye integrada (dispara la compilación CI): `src/gui/CharacterCodeTab.py` restaura `import threading`, corrigiendo el `NameError` en `_open_workshop()` (que dejaba el botón bloqueado) y `_import_workshop_code()`; `src/task/BaseCombatTask.py` añade `_is_char_portrait_dead()` (`box_char_{i+1}` interior, `mean_chroma < 4.0 and p90 < 6.0`) para cambiar automáticamente a un aliado vivo tras `>= 2.0s` y `2` fotogramas en gris (o seguir con el personaje actual si es el único vivo), más guarda de `10s` en `wait_switch()`; `src/char/Mornye.py` prioriza la liberación `R` durante el bucle aéreo de `2s`; incluye `ESC` de `80ms` en la nube, respaldo `X` del menú Terminal, guía sin `Alt+Click`, `wait_book()` `0.5`, eliminación de spam `too many 2` y reintento de pestaña en `TacetTask`.

## 4.0.2-beta.1 (2026-12-30)
- Beta de fiabilidad de `ESC` / `F2` / pestaña de Tacet en juego en la nube y eliminación del spam `too many` (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `BrowserInteraction.back()` ahora mantiene `esc` durante `80ms` (`down_time=0.08`) para evitar pérdidas en WebRTC; `BaseWWTask.py` añade clic de respaldo en la `X` del menú Terminal (`(0.942, 0.058)`, máx. `2` veces), diagnóstico `mode=browser browser_hwnd=<hwnd>` y log claro en `use_stamina()`; `openF2Book()` evita `Alt+Click` en navegador usando `_open_book_from_terminal()` (`ESC` → OCR `索拉指南`/título localizado), ajusta PC a `0.15s`/`0.1s` y `(0.7745, 0.0471)`, y eleva `wait_book()` de `0.3` a `0.5`; `_find_best_feature()` elimina el spam `too many 2` de alias múltiples; `TacetTask.py` reintenta `gray_book_boss` si no detecta energía en `2.5s` (respaldo corregido a `(0.04, 0.297)`).

## v4.0.1 (2026-12-29)
- Lanzamiento formal que consolida `4.0.1-beta.1`–`4.0.1-beta.3` y 3 lotes de correcciones de auditoría completa del código de comportamiento en **31 archivos** (dispara la compilación CI): núcleo (`task.py`/`TaskExecutor.py`/`BaseWWTask.py`/`BaseCombatTask.py`/`CombatCheck.py`/`AxisWatch.py`) con liberación de teclas/ratón antes de `reset_scene(check_enabled=False)`, `FinishedException()` en lugar de `sys.exit(0)`, corrección de signo al reanudar pausas y timeouts, `try...finally` en desplazamientos/menús (incl. `do_walk_to_box` soltando `right`), guardas en tarjeta mensual/`ensure_main()`/doble `esc` del eco oso y resiliencia en `AxisWatch`; tareas diarias/farmeo/ecos (12 archivos) con topes y guardas en `try_click_skip`/`GardenTask`/`TacetTask`/`EnhanceEchoTask`/`MergeEchoTask`/`FiveToOneTask`/`FarmEchoTask`/`FarmMapTask`, corrección del `TypeError` en `ChangeEchoTask`, `RedeemCodeTask`, guardas de resistencia y eliminación del parche obsoleto en `DailyTask`; endgame/multicuenta/triggers/personajes (13 archivos) con propagación de `TaskDisabledException` y `load_chars()`, correcciones en `MatrixTask`/`WastesTask`/`MultiAccountDailyTask`/`MouseResetTask` (`4Hz` en espera) y bloqueos/bucles en `BaseChar`/`Zani`/`Carlotta`/`Changli`/`Augusta`/`Phoebe`/`ShoreKeeper`; incluye protección contra bucles infinitos de `ESC` y diagnóstico HUD, casilla opcional «No volver a mostrar» en el aviso de 15 s, y caché por host con respaldo web de Releases de GitHub.

## 4.0.1-beta.3 (2026-12-29)
- Beta de respaldo por páginas web de Releases de GitHub y caché de ruta por host (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): sustituye `_prefer_direct` global por `_prefer_direct_by_host` para aislar `api.github.com` y `github.com`; cuando la API falla por límite `403` en proxy o timeout directo, conmuta automáticamente a `releases/latest` (`allow_redirects=False`) → `releases/expanded_assets/<tag>` (con respaldo `/releases` HTML para prepublicaciones y búsqueda insensible a mayúsculas); ajusta timeouts API/web a `(6, 12)`/`(6, 15)`, añade reintento único ante `10054` y evita reintentos redundantes de `403` (verificado en vivo con `Ryshcyn/ok-cube-duel` `1.2.5`).

## 4.0.1-beta.2 (2026-12-29)
- Beta de UX de instalación de plugins y fiabilidad de descargas desde GitHub (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): añade la casilla opcional multilingüe «No volver a mostrar» al aviso de 15 s (solo se guarda `skip_import_warning` en `configs/ui_config.json` al confirmar) y unifica ZIP/GitHub/actualización/`.okscript` en `ImportWarningDialog.confirm_import()`; añade `User-Agent: ok-ww` y conmutación automática entre proxy del sistema y conexión directa en `ok/core/plugins.py` ante `ConnectionError` (incluido `10054`), `Timeout`, `SSLError`, `ChunkedEncodingError` o `HTTP 403/429/5xx` (cacheando la ruta funcional), y registra errores en `PluginTab._job_finished()`.

## 4.0.1-beta.1 (2026-12-29)
- Beta de protección contra bucles infinitos de `ESC` en `ensure_main()` y diagnóstico HUD (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): comprueba `esc_setting` (`threshold=0.75`, `variance=0.006`) antes y después de pulsar `ESC`; si se abre el menú de pausa desde el mundo 3D, lo cierra inmediatamente y revalida `in_team_and_world()` (tras 2 fallos seguidos cierra el menú y detiene la tarea con diagnóstico y captura, evitando hasta 300 pulsaciones en `LOGIN_TIMEOUT=600s`; iniciar con el menú abierto cierra con normalidad). Añade detección de vaivén `A ↔ B` con miniaturas `64×36` (aborta antes del 4.º `ESC`), pausa tras 4 pantallas idénticas, límite máximo de `12` pulsaciones (ignorando frenos `BackBrake` en la nube y reiniciando al progresar) y `_diagnose_main_hud()` (puntuaciones, desvío `(dx, dy)` y 1 captura `ensure_main_hud_miss`).

## v3.9.49 (2026-12-28)
- Lanzamiento formal que consolida `3.9.49-beta.1` y `3.9.49-beta.2`, y corrige el colapso de columnas en tablas y la falta de borde superior en modo claro (dispara la compilación CI): `style_item_view()` ahora conserva `resizeMode`, `sectionSize`, visibilidad y opciones de cabecera al instalar `_TableHeader` (junto con `PICK_COMBO_CHARS = 16` para cero desplazamiento horizontal en `1200×800`); los `*_specular` en modo claro pasan a `tokens["border"]`/`border_strong` restaurando el trazo superior de botones/tarjetas/popovers (el modo oscuro conserva su brillo); incluye 2K sin bordes en PC, corrección de `eventFilter` al salir, transiciones por captura sin destellos negros, `_TouchScrollEventHub` perezoso único y precarga de `LazyPage`.

## 3.9.49-beta.2 (2026-12-28)
- Beta de transiciones sin destellos negros y optimización profunda de rendimiento UI (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): `AnimatedStackedWidget` ahora desliza una única captura `QPixmap` segura para transparencias (`setMask` sin repintado de hijos, recorte superior izquierdo de `12px` y guarda ante `resizeEvent`), logrando `0.80–0.86 ms/fotograma` a `1.5×` DPI (`5.3×–8.4×` más rápido, `diff=0.00%` y `flash=(0/0)` en 21 combinaciones); `touch_scroll.py` se unificó en un único `_TouchScrollEventHub` perezoso (costo `0` de `eventFilter` global con ratón); `MainWindow.py` elimina el doble deslizamiento de `LazyPage` y añade precarga en reposo; `window.py` recorta el área Mica, `navigation.py` cachea iconos y `EndgameTab.py` pospone replanificaciones y omite escrituras de celda sin cambios.

## 3.9.49-beta.1 (2026-12-28)
- Beta de adaptación automática a 2K (`2560×1440`) sin bordes en PC y corrección de recursión de `eventFilter` al salir (sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): añadidos `get_window_frame_size()` (`AdjustWindowRectExForDpi` sin parpadeo), `hide_title_bar()` (guarda estilos originales y aplica `WS_POPUP` con `_to_signed_long()`) y restauración sin pérdidas en `show_title_bar()`; actualizado `try_resize_to(..., borderless_sizes=None)` para cambiar automáticamente a modo sin bordes centrado cuando `2560x1440` o `--resize` solo excede la pantalla por el marco (con respaldo a ventana y sin alterar `Auto`), junto con traducciones `zh_CN`/`zh_TW` (`70/70`); y desinstalados los filtros globales de `QApplication` en `touch_scroll.py`/`mouse_buttons.py` en `destroyed`/`aboutToQuit` (más guarda `closingDown()` y `return False`), eliminando el spam de `RuntimeError` al cerrar.

## v3.9.48 (2026-12-27)
- Lanzamiento formal que consolida `3.9.47-beta.1`–`3.9.48-beta.6`, añade **soporte completo 2560×1440 (2K) y opción de auto-redimensionado**, y pule las nuevas páginas «其他 → 抽卡记录» al estándar Apple-design (dispara la compilación CI): añade `2560x1440` en juego en la nube, `Auto Resize Resolution` en opciones básicas y preset `2K 2560×1440` en grabador; corrige `con_full_size` entre resoluciones en `BaseCombatTask.py` (conservando el método por área); añade resortes, cifras `tnum`, contraste WCAG AA, relleno degradado y área desplazable de `260px` en `OtherTab`/`Gacha*`; incluye la sincronización dual (`okww v4.0.2`, `ok-script 3.0.35`, vista previa `coco-ww` sin `measure_con_arc` ni tema dorado) y la renovación Apple-design completa.

## 3.9.48-beta.6 (2026-12-27)
- Beta de sincronización de doble upstream (`okww v4.0.1 -> v4.0.2`, `ok-script 3.0.34 -> 3.0.35`, vista previa `coco-ww v2.0.10 -> main`; sin paquete de lanzamiento, visible en el lanzador con versiones de prueba): portados `AutoLoginTask` (tarjeta mensual 60s), `CultivationTask` (OpenCC `t2s`, aviso de acceso anticipado, ecos de 2 líneas y scroll `3->6`), `DomainTask` (reintento al no alcanzar el cofre), `EchoBoxMixin` (`Valuables` en inglés), `BaseWWTask`/`DailyTask`/`MultiAccountDailyTask` a nivel de función (icono de cofre a tamaño completo en 1440p, cierre del resumen del Pase y reclamo secuencial de regalos de 7 días) y `MultiAccountConfigDialog` (ancho `1040`), manteniendo excluido `measure_con_arc` (`#1971`); delta de `ok-script 3.0.35` (`runtime.quit()`, DPI y filtro de cuenta de servicio en sesión secundaria, `ContentLayer.hasHeightForWidth()`); correcciones de barra flotante de teclas en `coco-ww`, nueva página «其他 → 抽卡记录» (`src/gacha/*`, `OtherTab`/`Gacha*`, adaptada a `plugins.axis_recorder.gamelog`, `text_on()` local y guardas `shiboken6.isValid()`, sin sobrescribir el tema dorado), icono de alerta en `EndgameTab`, espaciado de chips en `RecorderTab` y 2 traducciones faltantes del taller (`70/70`).

## 3.9.48-beta.5 (2026-12-27)
- Beta de mejoras Apple-design en 4 lotes, contraste WCAG AA, accesibilidad por teclado, E/S asíncrona y diseño adaptable (42 archivos; sin compilar paquete de lanzamiento, visible en el lanzador con versiones de prueba): corrección de inversión en `CollapsiblePane`, rebote/descarte con resorte en `Toast`, parada en segundo plano de `StatusDot`/`ProgressRing`, inercia en píxeles de `Switch`, desacople de `motion_changed`, coordenadas negativas multimonitor en `MainWindow`, expansión y parada COM en `child_session_tab`, desfase de 148px/guarda de teclas/cierre simétrico en `RecorderTab`, recoloreado/contraste/`FlowLayout` en `EndgameTab`, eliminación del diálogo en `hideEvent`/14 `deleteLater()`/descarga asíncrona en `CharacterCodeTab`, ruta segura en `backup.py` y confirmaciones de borrado; contraste WCAG AA (≥4.5:1), anillos de foco y flechas, inversión automática de `Popover`, foco en Cancelar para `Dialog` peligroso, `reduced_motion` en `smooth_scroll`, `MessageWindow` adaptable, `RunBar` concéntrico (`30px`), `LogPage` de 2 filas, `QSplitter` en `EditTaskTab`/`MarkUpWindow`, estado vacío en `TemplateTab` y guardas `shiboken6.isValid()`.

## 3.9.48-beta.4 (2026-12-26)
- Beta de corrección de solapamiento de popovers, destello negro y altura de `ConnectionPopover` (5 archivos; sin compilar paquete de lanzamiento, visible en el lanzador con versiones de prueba): corregido el solapamiento del pie en `AxisPicker`/`TeamPicker` (`hide() + setParent(None)`, `.show()` inmediato en chips nuevos, `Popover._activate_subtree()` y lista elástica, 0 solapamientos en 30 combinaciones); sustituido `grab()` en `CollapsiblePane` por `QPixmap` transparente + `render(DrawChildren)` eliminando el destello `#1e1e1e`; restaurada la altura completa de `ConnectionPopover` sin `QScrollArea` (`520×624`); reforzada la actualización en vivo de `OptionGroup.set_options()` y la vista previa.

## 3.9.48-beta.3 (2026-12-26)
- Beta de reversión de fuente y 4 lotes de mejoras de movimiento, diseño y correcciones (33 archivos; sin compilar paquete de lanzamiento, visible en el lanzador con versiones de prueba): restaurados `FONT_FAMILY` y pesos `600/700` (manteniendo el nuevo `Switch` y la corrección del minimapa); `StatusDot`/`ProgressRing`/`smooth_scroll` unificados en `frame_clock` con tasa de refresco activa; `ComboBox` con resorte, salida simétrica y foco atrapado en `Dialog`, `SettingRow` adaptable, `PythonHighlighter` claro/oscuro, `OverlayWidget` en pausa al ocultarse, `_ColorSwatch` y `960×600`/`Esc` en `MarkUpWindow`; `mirror`/`backup` movidos a hilos en segundo plano (sin `processEvents()`); `tabular=True` en 6 puntos e `install_smooth_scroll` en 10; `CollapsiblePane`/`QSplitter`/scroll en `ConnectionPopover`/debounce de `40ms` en `TemplateTab`; corregidos cierres bloqueados en fotograma 0, ancho inicial de `SettingRow` y referencia `self.table`.

## 3.9.48-beta.2 (2026-12-26)
- Beta de claridad tipográfica, rediseño de `Switch` y corrección del minimapa (6 archivos; sin compilar paquete de lanzamiento, visible en el lanzador con versiones de prueba): cuando `Noto Sans SC` está instalada se prioriza con peso `500 Medium` para evitar trazos gruesos empastados (con respaldo automático a `Microsoft YaHei UI` + `600`); `switch.py` pasa a ranura translúcida degradada, borde sutil de `0.75px`, tirador de `18px` y sombra suave de doble capa; corregido el `AttributeError: NoneType.adjusted` al desvanecer el minimapa en `RecorderTab.py` y movido el disparo del resorte fuera de `paintEvent()`.

## 3.9.48-beta.1 (2026-12-26)
- Beta de refactorización UI/movimiento Apple-design, materiales vítreos y barra superior única (26 archivos; sin compilar paquete de lanzamiento, visible en el lanzador con versiones de prueba): añadidos `spring.py` (resortes analíticos, `FrameClock` único con parada en reposo y omitido automático en combate en segundo plano) y `surface.py` (borde especular superior, sombra 9-patch en caché y línea de borde de scroll); actualizados `theme.py`/`qss.py`/`labels.py`/`config.py` (5 capas de profundidad, tracking óptico, cifras tabulares y modo `fluid`/`reduced`); controles táctiles en `motion.py`/`smooth_scroll.py`/`buttons.py`/`switch.py`/`dialogs.py`/`popover.py`/`feedback.py`/`tabs.py` (sin `QGraphicsOpacityEffect`, arrastre en Switch y cierre por deslizamiento en Toast); barra lateral completa + barra superior única de `52px` + Dynamic Run Island y fundido de tema de `160ms`; pulido en `tasks_page.py`, `settings_page.py`, `log_page.py`, `EndgameTab.py`, `RecorderTab.py`, `MultiAccountConfigTab.py` y `character_code/tab.py`; corregidos reentrancia en `FrameClock`, pulso de `StatusDot` al minimizar, cabecera de marca en 2 líneas y recorte en `RunBar` (20 resortes en `0.0506 ms/fotograma`, aciertos caché sombra `49/50`).

## 3.9.47-beta.1 (2026-12-24)
- Beta de optimización de rendimiento y animaciones de UI (sin compilar paquete de lanzamiento; visible en el lanzador con versiones de prueba): reutilización de combos en `EndgameTab` y aislamiento QSS en `ChainPopover` (replan de 6 filas `77.1ms -> 0.7ms`); en `RecorderTab`, búsqueda binaria con `max_ends`, caché de recorte/fuentes, redibujado parcial en `LapStrip`, deduplicación HTML en `NowPanel` y `export_usage()` cada `20s`; sondeo adaptativo (`1000ms/2000ms`) y comprobación de cambios en `MultiAccountConfigTab`; redibujado parcial de hover y caché de cabecera en `table.py`; `PreciseTimer` adaptado a la frecuencia de pantalla en `smooth_scroll.py`; curva `OutQuart` y guarda de popup en `inputs.py`; omisión de repintado inactivo en `OverlayWidget.py`.

## v3.9.46 (2026-12-24)
- Se corrigieron el bucle de `ESC` al iniciar, el bloqueo por superposición «pulsa para continuar» en el Pase de Batalla y los ataques al aire / espera final de `10s` en Campo Tácito (`BaseWWTask.py`, `DailyTask.py`, `CombatCheck.py`, `TacetTask.py`).

## v3.9.45 (2026-12-24)
- Sincronización selectiva `coco-ww v2.0.9 -> v2.0.10` (sin `LogExport` ni cambios en `ok/ui/qt/`): uso de Eco para Qingxiao/Suisui/YangYangSp y barra flotante de teclas opcional (`src/keybar/*`, desactivada por defecto, adaptada a `src.plugins.axis_recorder` con `LiveLog.close()`).
- Incluye las correcciones de endgame (`walk_to_marker()` sin oscilación A/D unificado en Torre/Matriz, reinicio de `_last_dismiss_at`, esperas adaptativas en Matriz y prebinarización 4K en `process_feature.py`) y actualiza `links.github` en `config.py` a este repositorio.

## v3.9.44 (2026-12-23)
- Se aceleró aún más la selección de equipo en endgame: filtrado en dos etapas exactas en `_rank()` (sin máscara `TM_CCORR` + reevaluación exacta de los 8 mejores, 59/59 sin pérdidas), carga diferida de `other_team` en `WastesTask` (espera `0.7s`) y lectura adaptativa `0.25s` (+`0.35s` si no cambió) en `set_formation()`.

## v3.9.43 (2026-12-23)
- Se corrigió la detección del marcador de inicio (`abyss_tower_start_marker`) en 1080p/1440p/900p/720p que impedía avanzar y pulsar `F` para iniciar el combate (`src/task/process_feature.py` binariza la plantilla 4K antes de redimensionar con `INTER_AREA`, subiendo en 1080p de `0.702` a `0.825`; umbral ajustado a `0.70` en `src/task/BaseCombatTask.py`).

## v3.9.42 (2026-12-23)
- Se aceleró la selección de equipo en endgame (`read_preview()` evalúa primero el tamaño central `144`, `set_formation()` reutiliza la vista previa posterior al clic y reduce la espera a `0.5s`).
- Se limitó el OCR de `find_start_marker()` a cada `1.5s`, se omitió el OCR por fotograma en `walk_to_marker()`, se eliminó la llamada temprana a `in_combat()` en `WastesTask.wait_arena_or_result()` y se añadieron registros de diagnóstico.

## v3.9.41 (2026-12-23)
- La selección automática de endgame ahora prioriza los ejes personalizados locales frente a los ejes del taller no descargados (activo → archivado local → tipo).
- Se añadió la traducción al chino de `Lily`, `Qingxiao` y `Suoming` y se unificó la grafía de `Suoming`.

## v3.9.40 (2026-12-23)
- Se corrigieron dos casos en los que el planificador de endgame ocultaba ejes locales: los ejes avanzados locales siguen visibles aunque «permitir avanzados» esté desactivado, y la versión local activa tiene prioridad sobre versiones más nuevas del taller no descargadas manteniendo ambas en el selector manual.
- Se añadió la traducción al chino para Anna (`Anna -> 安娜`).

## v3.9.39 (2026-12-23)
- Cambios de `okww v3.8.37 -> v4.0.1` (se conservan `GalGameTask`/`RahaiBlocksTask`, se omite `src/user_data_transfer.py`): ocultar cursor y clic central sin mover en la nube, espera de actualizaciones con reconexión, recompensas de versión y confirmación del pase gratuito, verificación de reintento del Explorador sin nombre y ajuste de Aemeath con sanador único.
- Correcciones no-UI de `ok-script 3.0.29 -> 3.0.34` (`CoIncrementMTAUsage` para evitar cierres al reiniciar WGC, soporte WebRTC sin WGC y propagación de `task_exit_code`).
- Cambios de `coco-ww v2.0.6 -> v2.0.9` (sin `MacroKit`/`CustomCharLoader`/`CharacterCodeTab`/`BossBook`): Anna de doble modo con registro de endgame, menor confusión al cambiar personajes, mejoras de Hiyuki/Suisui/Lucilla, correcciones de endgame y arreglos de concurrencia en `axis_recorder`.
- Se añadieron 6 cadenas de traducción en 5 idiomas y se recompilaron los `.mo`.

## v3.9.38 (2026-12-21)
- Correcciones de captura y ejecución en la nube: `browser.py` (retroceso progresivo `5s→10s→30s` en `ws-failed` y registros limitados), `BaseCombatTask.py` (mantener el área máxima ante múltiples anillos con aviso limitado), `BaseWWTask.py` (`45s` de espera al premio y relectura de estamina baja), `TrayNotifier.py` (sin notificaciones duplicadas de inicio).
- Sincronización `okww v3.8.35 -> v3.8.37`: ajuste único de la ventana en la nube (`src/cloud_window.py`), distinción entre prob. crítico y daño crítico en Ecos, verificación de inventario en Cultivo y fusión de `DailyTask.py` (`F4` primero, verificación de título/nivel del pase y omisión rápida fuera de temporada).
- Integración incremental `coco-ww v2.0.3 -> v2.0.6` (sin `MacroKit`, `dialogs.py` ni `v2.0.7` sin publicar): tabla integrada OpenCC tradicional→simplificado (`ok/third_party/opencc_t2s.py`) y mejoras de endgame automático (lectura de enemigos/afijos, parada por puntuación objetivo, reintentos, vuelta al puesto 1, parada en pantalla de resultados y tokens).

## v3.9.37 (2026-12-20)
- Se corrigió la apertura del pase de batalla en `DailyTask` (`src/task/DailyTask.py`): primero pulsa `F4` y recurre a `Alt+clic` solo como alternativa (`try/finally` para soltar `Alt`), integrado con la verificación y aviso de omisión de `v3.8.35`.
- Se corrigió la detección del anillo de concierto en compresión WebRTC en la nube (`src/task/BaseCombatTask.py`): `CLOUD_CON_COLOR_RELAX = 15` y kernel de cierre `5x5` solo cuando `is_browser()` es verdadero.
- Se sincronizaron los deltas `okww v3.8.31 -> v3.8.35` y las correcciones no UI de `ok-script 3.0.29` (sin tocar `ok/ui/`): desactivar juego en la nube, inicio de sesión en chino tradicional OCR, protección de navegación tras revivir, límites de reintento en Nido de Pesadilla, selección de fila en Cultivo, segundo grupo alternativo de subestadísticas, verificación de redescarga 4C, resolución de página en la nube, control de doble lanzamiento en PC y tolerancia a fallos de entrega de logs UI.

## v3.9.36 (2026-12-18)
- Se corrigió que `Dialog.open()` / `_fit()` redujera al valor predeterminado de `440px` el ancho personalizado fijado por subclases mediante `panel.setFixedWidth(...)` (`ok/ui/qt/kit/dialogs.py`).
- Se amplió el diálogo de importación del Taller de equipos (`src/plugins/character_code/tab.py`) a `1140px` de ancho y hasta `700px` de alto adaptativo con ancho de `108px` en la columna de acción, de modo que en ventana `1200x800` quepa completa hasta la última celda «Importar».

## v3.9.35 (2026-12-17)
- Se corrigió que el panel de conexión perdiera los menús de ventana de juego, método de captura e interacción: `ok/util/win32_window.py` ahora omite una ventana que desaparece durante `EnumWindows` (error 1400 de pywintypes en `GetClassName`/`GetWindowText`) en lugar de abortar el escaneo de dispositivos.

## v3.9.34 (2026-12-17)
- **Sincronización de las correcciones funcionales de okww v3.8.31 (omitidos los cambios de empaquetado/enlaces de disco)**: modo de compatibilidad de nube (resolución 1080p/900p/720p configurable y límite de pulsaciones ESC al volver a la pantalla principal) y limitación de entrada en la nube.
- **Cambio de cuenta más fiable**: exigir el aviso de Conexión antes de pulsar, reintentar abrir el menú ESC, cerrar la tarjeta mensual y los avisos de recompensa, y confirmar el cierre de sesión antes de cambiar.
- Se añadieron las entradas i18n en los 6 idiomas; el empaquetado, pyappify, las dependencias bloqueadas y las notas de lanzamiento propias del fork permanecen intactos.

## v3.9.33 (2026-12-15)
- **Sincronización de coco-ww v2.0.2 → v2.0.3 (modo «Análisis totalmente automático (prueba)» del fin de partida automático)**: selector de estilo por modo en la tarjeta de equipos recomendados; el análisis automático ignora las selecciones manuales, Torre lee las interferencias de cada piso, Matriz usa el modelo de puntuación para leer enemigos y ordenar equipos con reintentos/cambio de equipo y elección de cartas de mejora según el perfil de daño, y Fosa elige equipos y reliquias automáticamente; se añadieron `src/endgame/{damage_profile,matrix_cards,matrix_model}.py` y el ajuste de reintentos de Matriz.
- **Registro de eje con el registro del juego**: nuevo `src/plugins/axis_recorder/gamelog.py` que lee `Client.log` tras cada partida y guarda habilidades, lanzamientos rechazados, ultimates, concierto, cambios y estados de jefes en `<partida>.game.json`; la pestaña de registro añade el carril «Juego», la sección «Ahora · en el juego» y la acción manual de emparejar, manteniendo compatibilidad con registros antiguos.
- **Integración de taller y equipos**: abrir el taller desde la pestaña de códigos de personaje actualiza la caché del taller para el fin de partida automático; las tarjetas de equipo muestran detalles estructurados sobre la interfaz rediseñada del fork, conservando los parches propios (bonus a equipos locales, espejo offline `yamadafz`, dependencias bloqueadas sin cambios).

## v3.9.32 (2026-12-14)
- **Transiciones sin parpadeo negro (`ok/ui/qt/kit/motion.py`)**: Se reemplazó `QGraphicsOpacityEffect` y `setGeometry()` por fotograma en `AnimatedStackedWidget` por traslación pura con `page.move()` y curva `OutQuart` (`160 ms` / `16 px`).
- **Desplazamiento suave adaptativo (`ok/ui/qt/kit/smooth_scroll.py`)**: Se añadió `SmoothScrollFilter` (`QElapsedTimer`, interpolación cuadrática conservando `pixelDelta` de panel táctil y límites anidados) en `Tab`, navegación, tareas, ajustes, acerca de, complementos y programación.
- **Pulido de curvas y diseño**: Se actualizaron las animaciones de navegación, interruptor, diálogo, popover y toast a `OutQuart` y se deduplicó `heightForWidth()` al mismo ancho en `SettingRow` (`ok/ui/qt/kit/cards.py`).

## v3.9.31 (2026-12-14)
- Se revirtieron los cambios experimentales de interfaz de `v3.9.29`/`v3.9.30` (superposición `_TransitionOverlay`, caché `takeWidget()` en `TaskDetail`, carga diferida de `PluginTab`) a la base de renderizado de `v3.9.28` para eliminar el parpadeo negro y ventanas fugaces.
- Se conservaron únicamente optimizaciones conservadoras sin riesgo visual sobre `v3.9.28`:
  - Caché de colores, hoja de estilos y paleta en `ThemeManager` (`set_all()`) y caché de iconos SVG/tintados en `ok/ui/qt/kit/icons.py`.
  - Deduplicación de estados/estilos y omisión de temporizadores minimizados en `Button`, `RunBar`, `ConnectionPill`, `TaskRow` y `TaskDetail`.
  - Preconversión de degradado en `NavItem`, duración/distancia ajustada (`180 ms` / `16 px`) y carga diferida de `AxisRecorderTab` en `showEvent`/`hideEvent`.

## v3.9.30 (2026-12-14)
- Se corrigió el parpadeo en negro durante las transiciones de `AnimatedStackedWidget` (`ok/ui/qt/kit/motion.py`) rellenando el fondo opaco real (`Card`/`window`) con `WA_OpaquePaintEvent` antes de componer las capturas.
- Se corrigió la aparición fugaz de ventanas sueltas en el escritorio al cambiar de tarea en `TaskDetail` (`ok/ui/qt/tasks/tasks_page.py`) manteniendo el widget padre en `ConfigForm` y adjuntándolo con `setWidget()` antes de llamar a `show()`.
- Se restauró la traducción de la barra lateral para la página de complementos diferida usando `QCoreApplication.translate("PluginTab", "Plugins")` (`ok/ui/qt/MainWindow.py`).

## v3.9.29 (2026-12-14)
- **Fluidez de interfaz y rendimiento de animaciones**:
  - Se reemplazó `QGraphicsOpacityEffect` + relayout por fotograma en `AnimatedStackedWidget` por superposición de capturas pixmap (`OutQuart` 180 ms, ~7.6x más rápido por fotograma), conversión previa del degradado en `NavItem` y curvas `OutQuart` en diálogos, popovers y toasts.
  - Se añadió caché en `ThemeManager` (colores, acento, hoja de estilos, paleta y actualización única `set_all()`) y caché `@lru_cache` de iconos SVG/tintados en `ok/ui/qt/kit/icons.py`.
  - Se eliminó trabajo redundante de estilos/temporizadores en `Button`, `RunBar`, `ConnectionPill`, `TaskRow` y `TaskDetail`, se cacheó `ConfigForm` por tarea, se aplicó carga diferida con `LazyPage` a `PluginTab` y se aplazó la carga y temporizador de `AxisRecorderTab` a `showEvent`/`hideEvent`.
- **Higiene silenciosa en tiempo de ejecución (`src/runtime_guard.py`, activa por defecto, sin UI)**:
  - Sanitización de registros, consulta de procesos con `PROCESS_QUERY_LIMITED_INFORMATION`, silencio de telemetría GA4 de OpenVINO, protección de 0.5 s en `DeleteDC` y `BlockInput` sin efecto.

## v3.9.28 (2026-12-14)
- Se corrigió la comprobación de actualizaciones y la detección de versión al iniciar directamente sin el lanzador PyAppify:
  - Se eliminó la regla heredada `pyappify` (y se acotó `update/` a `/update/`) en `.gitignore` para que `working/pyappify/` y `ok/update/` se actualicen correctamente al sincronizar desde `repo`.
  - Se actualizó `pyappify/__init__.py` para detectar el tag del repositorio con `detect_app_checkout()` cuando `PYAPPIFY_VERSION` no está definido, mostrando la versión real y notas incrementales incluso si `ok-ww.exe` existe en disco.

## v3.9.27 (2026-12-14)
- Fixed the update check error about pyappify_version: None by falling back to the standalone backend when the launcher exe exists but the process was not launched by it.

## v3.9.26 (2026-12-14)
- Optimizaciones de rendimiento en inicio de interfaz, respuesta del editor, sondeo en segundo plano y uso de memoria:
  - «Combate Automático»: carga diferida de las 61 tarjetas de personaje hasta la primera expansión, sondeo adaptativo `500ms`/`2000ms` en reposo y caché incremental `(size, mtime_ns)` en `axis_catalog.local_entries()`.
  - «Código de Personaje»: temporizador antirrebote de 150 ms para el resaltado de diferencias durante la escritura rápida.
  - «Registro»: caché en minúsculas en `LogBuffer` para búsquedas de 50k líneas, resaltado diferido cuando la vista está oculta y supresión de repintados redundantes.
  - «Caja de herramientas -> Respaldo»: caché SHA256 incremental y ejecución asíncrona en hilo secundario para evitar bloqueos de interfaz.
  - «Grabación de rotaciones»: límite de búfer circular reducido de 320 MB a 192 MB y retención tras finalizar reducida de 60s a 30s.

## v3.9.25 (2026-12-14)
- Corregida la sincronización al cambiar de equipo en «Código de Personaje» (reconstrucción de `member_tabs`, conteo de preajustes y eliminación de superposición en `TabStrip.clear()`), cambiando los retratos a los recursos completos `128×128` de `assets/char_heads/`.
- «Combate Automático» ahora inicia con el selector de personajes («用人») plegado por defecto (se expande al hacer clic).
- Completada la localización al chino de la tarea de códigos de canje (`RedeemCodeTask`).

## v3.9.24 (2026-12-14)
- Rediseño de Caja de herramientas y Configuración multicuenta: cabecera fija `TabStrip('pill')` + `AnimatedStackedWidget`, tarjetas KPI y controles `SettingGroup`/`Switch` con barra de progreso para la caché offline, tabla Kit `Table` con insignias de estado y panel de permisos autoplegable en copias de seguridad; insignias de orden, píldoras de estado y botones subir/bajar en tarjetas multicuenta, eliminando cabeceras duplicadas y el ancho comprimido en `MultiAccountConfigDialog`.
- Mejoras en Acerca de/Actualización, Registro, Atajos de juego, Tareas, Tareas programadas, Diagnóstico y transiciones Kit: tarjeta de marca y actualizador reestructurados; filtro por píldoras, contadores WARN/ERROR y botón inferior «Ir al final» en `LogPage`; agrupación y aspecto de tecla en `Game Hotkey`; chips redondeados en selecciones múltiples; reemplazo de `QTimeEdit`/`QCheckBox` en `ScheduleForm`; zoom con rueda y `ShotDelegate` en Diagnóstico; unificación del diálogo de feedback en `RecorderTab`, chip de copia en Endgame y fundido suave en `Dialog`/`Popover`/`Toast`.

## v3.9.23 (2026-12-14)
- Rediseño de la pestaña de Código de Personaje y sus diálogos en `character_code/tab.py`: panel izquierdo convertido en una Kit Card con búsqueda en tiempo real y menú «Más» para acciones secundarias/destructivas; editor derecho mejorado con retrato redondeado, selector segmentado `TabStrip` de 3 miembros, insignia de estado y cabecera con conteo de líneas modificadas; diálogos de taller e importación alineados sin líneas de cuadrícula innecesarias.

## v3.9.22 (2026-12-14)
- Rediseño de la pestaña de Combate Automático (Endgame): se añadió un panel superior con el botón principal Iniciar/Detener siempre accesible y barra de estado en vivo; el selector de personajes ahora es plegable con tarjetas ligeras, menú compartido de cadenas y vista previa compacta al plegarse; tabla de equipos simplificada a 6 columnas con controles integrados, chips de niveles y ajustes nativos `SettingGroup` / `Switch`.
- Mejoras en el reproductor de rotaciones (Axis Recorder): línea de tiempo y barra de vueltas alineadas con los tokens claro/oscuro, bloques redondeados, bordes con degradado al desplazar y cabezal de reproducción; panel lateral organizado en microtarjetas y selector inferior actualizado a `TabStrip` + `AnimatedStackedWidget`.

## v3.9.21 (2026-12-14)
- Restored card/button outlines in the Toolbox tab by removing a cascading inline stylesheet.

## v3.9.20 (2026-12-14)
- Fixed the Toolbox tab dark background by using the app TabStrip with a transparent host instead of QTabWidget.

## v3.9.19 (2026-12-14)
- Fixed the redemption-code settings page layout (description no longer squeezed into a vertical column on narrow windows).
- Merged workshop offline mirror and team backup into one Toolbox tab; moved auto endgame to the Run section; folded character config into Settings.
- Hardened Windows tray notifications with diagnostics and a tray-icon fallback.

## v3.9.18 (2026-12-14)
- Added a player-configured redemption-code task: type your own codes (separated by spaces) in the task settings, redeemed once per account and followed by optional mail reward claim.
- Upgraded the bundled ok-script to 3.0.27b2: browser cloud capture now uses the DevTools Protocol instead of Playwright, and OpenCV/OpenVINO use minimal builds. Keeping Edge as the preferred browser.
- Synced the Rahai Blocks reward-popup retry fix and coco-ww auto endgame team improvements (standard-team priority, higher-chain carry first, matrix fatigue-aware planning).
- Kept all fork-specific features. The coco-ww team-export card UI was deferred.

## v3.9.17 (2026-12-12)
- Se sincronizaron las correcciones upstream de v3.8.21 a v3.8.26 y se actualizó el ok-script integrado de 3.0.19 a 3.0.26: omisión y ejecución asíncrona de comprobaciones GPU en RDP, corrección de carrera en respaldo WGC, cierre de sesión secundaria solo si la inició la app, y truncado con puntos suspensivos y tooltip en pestañas largas.
- Se portaron a nivel de función las correcciones de YOLO DirectML/OpenVINO, respaldo OCR tenue para enfriamientos, omisión de filas ausentes/cumplidas en objetivo de cultivo, salida de dominio tras reinicio de sesión en tareas diarias, omisión de teletransporte para Fenrico en dominio y reintentos de entrada en GalGame 3.8 (manteniendo la detección de concierto por área, el intercambio en caliente de códigos de personaje y TrayNotifier).
- Se actualizó README.md para presentar el repositorio como un proyecto independiente, agradeciendo a coco-ww y a los proyectos upstream originales.

## v3.9.16 (2026-12-10)
- Se restauraron los retratos de personajes (58 cabezas, 12 variantes de aspecto/Rover femenina, 3 cartas). Los avatares de la página de despeje automático y el reconocimiento de la lista de personajes vuelven a funcionar.
- El selector de equipos de «Despeje automático» incluye filas «Equipo local»; al elegirlas también se fija ese eje local, para que no lo sustituya uno del taller con más puntuación.
- Publicación: al subir una etiqueta v* se compila y publica un 7z portátil en GitHub Releases, sin necesidad de instalar Python.

## v3.9.15 (2026-12-10)
- La planificación prioriza el código local: +10 por copia local y +20 más si es el equipo personalizado activo. Un eje del taller solo gana si es una categoría mejor.
- Si un eje del taller no se puede descargar, la planta recurre a otro eje local del mismo equipo o al código integrado, y lo registra en el log.

## v3.9.14 (2026-12-10)
- El despeje automático lee la caché del taller de códigos (yamadafz/ok-ww-char-code y el espejo sin conexión de okww-toolbox) como segunda fuente: el catálogo pasa de 39 a 118 entradas.
- Los ejes ya espejados se instalan sin red y se marcan como «espejo local».

## v3.9.13 (2026-12-10)
- Se portó la formación automática y el endgame automático de coco-ww: nueva página «Despeje automático» para Torre, Marismas y Matriz.
- Incluye lista de personajes con cadenas, equipos recomendados, selección manual, opciones por modo e inicio con un clic; el código de equipo cambia sin reiniciar.
- El código puede venir del taller, de equipos locales o del código integrado.

## v3.9.12 (2026-12-10)
- Grabador de ejes integrado (coco-ww v2.0.0): diagnóstico de tiempos de cambio, comparación A/B, repetición estilo cine con velocidad, cámara lenta, salto de eventos y barras por vuelta, y calidad de grabación ajustable.
- Las grabaciones antiguas (formato anterior a 0.4) siguen siendo legibles.

## v3.9.11 (2026-12-07)
- Sincronizado upstream v3.8.18 → v3.8.21 y ok-script integrado actualizado a 3.0.19.
- Corregidos el rebloqueo sin espera, el OCR de enfriamiento entre ranuras, el umbral de la tarjeta mensual, el progreso de actividad por encima de 100, la reentrada tras morir y el panel de cuenta de la pantalla de título.

## v3.9.10 (2026-11-28)
- Traducidos los 12 textos del grupo de notificaciones de bandeja a los cinco idiomas; ya no queda inglés en la interfaz china.

## v3.9.9 (2026-11-28)
- Corregido .gitignore, que ocultaba 16 archivos integrados de ok-script. Las instalaciones nuevas de v3.9.6-v3.9.8 no arrancaban y la captura WebRTC de v3.9.6 nunca se aplicó.

## v3.9.8 (2026-11-28)
- 拉海洛 Bloques funciona en la nube mediante CDP: sin ventana de PC ni requisito de primer plano.

## v3.9.7 (2026-11-28)
- Notificaciones de bandeja al iniciar, completar o interrumpir tareas, con interruptores por evento.
- Corregido el bucle de invitación de GalGame: una invitación que permanece tras el límite de afinidad se trata como bloqueada.

## v3.9.6 (2026-11-28)
- ok-script integrado actualizado a 3.0.15b2 y captura WebRTC en la nube activada: el navegador puede estar minimizado.

## v3.9.5 (2026-11-28)
- Sincronizado upstream v3.8.13 → v3.8.18: correcciones de personajes y tareas, 12 plantillas de cajas de ecos, ajustes de subsesión y captura del navegador.

## v3.9.4 (2026-11-23)
- Sincronizado upstream v3.8.5 → v3.8.13: nuevas tareas de Cultivo y GalGame, correcciones de diario, ecos y 拉海洛 Bloques.

## v3.9.3 (2026-11-20)
- Fusionado upstream v3.8.5: tarea 拉海洛 Bloques, reintento de puntos de ruta cuando los iconos se solapan, historiales y textos en seis idiomas.

## v3.9.2 (2026-11-18)
- Restaurados los textos chinos de la interfaz de códigos de personaje (113 entradas) y recompilados los catálogos.

## v3.9.1 (2026-11-18)
- Eliminada la fijación ok-script==3.0.6 sin publicar, que hacía fallar pip y devolvía el lanzador a v3.8.3.

## v3.8.26 (2026-12-11)
- Se actualizó ok-script a 3.0.26. Al cerrar ok-ww, ahora solo se cierra la sesión secundaria de Windows si la inició ok-ww, por lo que ya no termina una sesión secundaria compartida con OK-Manager ni el juego que se ejecuta en ella. Las etiquetas de pestañas que no caben, como las pestañas de filtro de tareas en inglés, ahora se acortan con puntos suspensivos y muestran el nombre completo al pasar el ratón, en lugar de cortarse.
- README y documentación: se recomienda OK-Manager para descargar y gestionar ok-ww, y se muestra un recorrido animado de la interfaz actual.

## v3.8.25 (2026-12-10)
- Se actualizó ok-script a 3.0.24. Las comprobaciones de posprocesamiento del controlador de GPU ahora omiten las sesiones RDP y se ejecutan de forma asíncrona, y se corrigió una condición de carrera en el respaldo de captura WGC al cambiar de clase de ventana.
- Tareas diarias: sale correctamente de un dominio tras volver a iniciar sesión antes de abrir la página diaria, evitando fallos cuando el reinicio de sesión deja al personaje dentro de un dominio.
- OCR de tiempo de reutilización de habilidades: recurre a un umbral para texto tenue cuando los dígitos de reutilización no se pueden leer, y corrige la relectura cruzada entre ranuras durante ese respaldo.

## v3.8.24 (2026-12-09)
- 3.8 GalGame: reintenta entrar en el viaje hasta 3 veces hasta salir del vestíbulo del evento, evitando clics repetidos en las páginas de recompensas y falsos errores de regreso al vestíbulo cuando un clic no se registra.
- Farmeo de Ecos 4C: omite la teletransportación al jefe de mundo abierto para Fenrico al farmear dentro de un dominio para que los reinicios continuos funcionen normalmente.
- Objetivo de cultivo: omite las filas ausentes o ya completadas de Materiales de habilidad en lugar de detenerse cuando la fila o los intentos semanales no aparecen.
- Detección YOLO de Ecos: recurre a OpenVINO con una advertencia cuando `onnxruntime` no está disponible con `use_openvino` desactivado, y ajusta las opciones de sesión de DirectML y el preprocesamiento float32 en `OnnxYolo8Detect`.

## v3.8.21 (2026-12-07)
- Se actualizó ok-script a 3.0.19. Los registros exportados ahora se limitan al último día y a 20 MB, y la escritura de registros se ejecuta fuera de los hilos que la invocan.
- Se corrigió el reenfoque de enemigos para esperar brevemente tras pulsar el bloqueo y comprobar un fotograma nuevo antes de reintentar, evitando alternar repetidamente entre bloquear y desbloquear y la recursión de comprobación del pase mensual.
- Se corrigió el OCR del tiempo de reutilización de habilidades cuando el texto detectado cruza los límites entre las ranuras de Habilidad de Resonancia, Eco y Liberación de Resonancia.

## v3.8.20 (2026-12-04)
- Se actualizó ok-script a 3.0.18. Las sesiones secundarias de Windows ahora admiten inicio de sesión sin contraseña, usan entrada Pynput y mantienen la ventana del juego en primer plano.
- Se mejoraron los diálogos de descripción de tareas con un mejor diseño, desplazamiento para textos largos y formato de texto enriquecido y enlaces adaptados al tema.

## v3.8.19 (2026-12-01)
- El farmeo de Ecos en el mundo abierto se reanuda cuando revive el equipo. El diálogo automático deja abierto el aviso de reanimación para que la tarea pueda gestionarlo.
- La Tarea Diaria reconoce valores de actividad superiores a 100. Si seleccionas Objetivo de mejora y la aplicación está en un idioma distinto del chino simplificado, se usará Supresión Tácita.
- La configuración de varias cuentas abre el panel de cuentas desde la pantalla de título del juego.
- Se corrigió un error que confundía el correo del juego con el aviso de la tarjeta mensual.
- Se actualizó ok-script a 3.0.17. Se corrigió un fallo que a veces impedía mostrar la superposición, se evitó abrir sesiones secundarias de Windows dentro de otras y se mantiene el tamaño de ventana indicado por `--resize` durante toda la ejecución.

## v3.8.18 (2026-11-27)
- Tareas diarias: se añadió la opción «Usar cajas de Eco para las actividades diarias» (desactivada por defecto) para usar una caja de Eco de la mochila cuando la actividad diaria siga por debajo de 100 y luego reclamar las recompensas diarias (compatible con interfaces en chino simplificado, chino tradicional e inglés).
- Combate automático: se corrigieron bloqueos al cambiar tras el estado de sueño de Lily, cambios de vuelta a una Lily dormida al terminar el combate, el manejo de ambas formas de ataque cargado y casos límite de picos de Concierto o comprobaciones de combate obsoletas al cambiar de personaje.
- «3.8 拉海洛方块·逆转»: se limitó la búsqueda de jugadas en fases de cuatro bandejas con un tope de 3 segundos para evitar que se quede colgada al elegir movimiento.

## v3.8.17 (2026-11-27)
- Sesión secundaria: se corrigió que la vista del juego tapara ventanas emergentes y descripciones, las reconexiones son más fiables y el juego se silencia cuando la ventana está en segundo plano (ok-script 3.0.15b2).

## v3.8.16 (2026-11-26)
- Nueva opción: ejecutar el juego de PC en una sesión secundaria de Windows, para que las tareas nunca muevan tu propio ratón ni teclado (ok-script 3.0.15b1, beta).
- Los instaladores y los archivos portátiles ocupan menos.

## v3.8.15 (2026-11-25)
- Se corrigieron los errores repetidos de OCR y se restauró la conversión a chino simplificado al usar la interfaz en chino tradicional.
- Las ejecuciones programadas se cierran si se agota el tiempo de inicio de sesión. Tras revivir, se espera más a que termine el viaje a la baliza.
- El farmeo de dominios puede volver a entrar desde la guía si, al repetir el desafío, no aparece el aviso para iniciar la siguiente ronda.
- El combate automático lee con mayor precisión el medidor de Concierto y reduce las esperas al intentar usar habilidades y los cambios entre personajes de apoyo. Se corrigió un cambio adicional después de la habilidad de resonancia de Suisui.
- El combate automático tiene en cuenta la duración del sueño de Lily al elegir a quién cambiar y conserva las asignaciones personalizadas de los botones del ratón al detectar atajos con OCR.

## v3.8.14 (2026-11-24)

- Juego en la nube: los fotogramas se leen directamente del vídeo del juego en lugar de capturar la ventana del navegador, así que la captura sigue funcionando con el navegador minimizado (ok-script 3.0.13).
- Juego en la nube: tras un fallo al abrir el navegador, volver a iniciar funciona sin reiniciar ok-ww (ok-script 3.0.12).
- Cuando una tarea se detiene por un error, la captura se guarda aunque el error ocurra justo después de una espera, en `screenshots/error/` con un nombre como `error_DailyTask_CannotFindException` (ok-script 3.0.11).
- «3.8 拉海洛方块·逆转» ya no guarda una captura cada vez que falla la vista previa de colocación; sigue reintentando y registra una advertencia.

## v3.8.13 (2026-11-23)

- «3.8 拉海洛方块·逆转»: ya no se detiene cuando una fase elimina más bloques de los previstos (bloques explosivos y averiados).
- «3.8 拉海洛方块·逆转»: cierra las explicaciones de mecánicas que aparecen sobre el tablero en las nuevas fases y reconoce tableros con cuatro bandejas de piezas.
- «3.8 拉海洛方块·逆转»: reconoce el tablero aunque su borde superior esté unos píxeles más arriba o más abajo.

## v3.8.12 (2026-11-22)

- La tarea diaria vuelve a estar al principio de la lista de tareas.
- La documentación de la línea de comandos ahora inicia las tareas por nombre de clase (por ejemplo, `-t DailyTask -e`) en lugar de por posición en la lista, e incluye los nombres de clase de las tareas habituales.

## v3.8.11 (2026-11-22)

- Publica los cambios de v3.8.10 indicados abajo; la compilación v3.8.10 no se publicó. Sin otros cambios visibles para el usuario.

## v3.8.10 (2026-11-22)

- Se añadió la tarea manual “Farmeo de recursos de mejora”, que sigue el objetivo de mejora de la Guía: limpia el Nido de Pesadilla del set de ecos (sin gastar Ondaplacas), farmea primero los materiales de ascensión y de habilidad del resonador (respetando los 3 cobros semanales de materiales de habilidad) y luego gasta las Ondaplacas restantes en la Supresión Tacet del set de ecos. Solo admite la interfaz del juego en chino simplificado a 16:9.
- Se añadió “Objetivo de mejora” a la opción “Qué farmear” de “📅 Tarea diaria”; farmea con los ajustes de la tarea Farmeo de recursos de mejora.
- Se añadió un botón Exportar registros a la pestaña de registro (ok-script 3.0.10).

## v3.8.9 (2026-11-20)

- Se corrigió que la tarea «3.8 GalGame» se atascara en otros tutoriales iniciales, incluido el aviso de guardado («点击【档案存储】»), las ventanas de ayuda de varias páginas («疲劳») y el tutorial de encargos especiales que aparece al cambiar de pestaña en la agenda.

## v3.8.8 (2026-11-20)

- Se corrigió que la tarea «3.8 GalGame» se atascara en el tutorial inicial de descanso de la agenda («执行【休息】类行为后，会【减少】疲劳») y ahora cierra la pantalla de gestión de guardados («档案管理») si bloquea la apertura de las páginas de recompensas del evento.

## v3.8.7 (2026-11-20)

- Se corrigió el fallo de la tarea «3.8 GalGame» al abrir o volver desde las páginas de recompensas del evento durante las transiciones de menú.
- Se actualizó la tarea diaria para ejecutar el Nido de Pesadilla después de gastar resistencia, reclamando primero las recompensas diarias si se obtuvieron recompensas de Supresión Tácita.
- Se mejoró Supresión Tácita para reanudar el combate cuando la recompensa aún no está disponible durante una pelea activa, y para localizar el botón Reintentar mediante reconocimiento de texto con posición de respaldo.

## v3.8.6 (2026-11-20)

- Se añadió la tarea «3.8 GalGame» a Actividades diarias para el cliente en chino simplificado. Iníciala desde la página del evento «第二索拉：未名之梦» para avanzar el semestre y reclamar las recompensas disponibles.

## v3.8.5 (2026-11-20)

- Se añadió la tarea «3.8 拉海洛方块·逆转» al inicio de Actividades diarias para el cliente de Windows en chino simplificado. Abre la lista de niveles del evento y mantén el juego en primer plano. La tarea intenta superar las dificultades desbloqueadas y pendientes, y vuelve a la lista después de cada victoria.
- Compatible con tableros de dos y tres bandejas, incluida la fase de 4500 puntos con bloques grises fijos en las esquinas. La tarea comprueba la vista previa antes de soltar cada pieza.
- Se corrigió la interrupción del teletransporte de recuperación cuando se superponen los iconos del mapa. Si el punto más cercano está bloqueado, la tarea prueba otros puntos cercanos.

## v3.8.5-beta.2 (2026-11-18)

- Versión de mantenimiento: se actualizó la generación de notas de lanzamiento en GitHub; sin cambios adicionales para el usuario.

## v3.8.4 (2026-11-18)

- Se ha restablecido el juego en la nube a 1080p, con preferencia por Edge y colores de captura corregidos en pantallas HDR.
- Se ha mejorado la detección de objetivos y barras de salud en el combate en la nube, incluidas las barras de acciones largas y las barras de salud baja afectadas por la compresión.
- Se ha añadido la recuperación ante los avisos de desconexión del juego en la nube (errores 1020 y 4012).

## v3.8.3 (2026-11-15)

- Se añadió Pynput como método de entrada seleccionable; PostMessage sigue siendo el predeterminado.

## v3.8.2 (2026-11-15)

- Se actualizó el reconocimiento de texto al modelo PP-OCRv6 small.

## v3.8.1 (2026-11-14)

- Se corrigió que las tareas iniciadas desde la línea de comandos (`-t`/`-e`) no se ejecutaran tras iniciar el juego.
- Menús desplegables y filtrado de la lista de tareas más fluidos.

## v3.8.0-beta.1 (2026-11-12)

- Se añadió la automatización del combate de Lily.
- Se añadió el reconocimiento del aspecto alternativo de Hiyuki.
- Se cierran automáticamente las introducciones opcionales de personajes al reiniciar un desafío del Abismo.
- Las notas se muestran en el idioma seleccionado de la interfaz, o en inglés si no hay traducción.
- Se añadió el gestor independiente de actualizaciones PyAppify.

## v3.7.20 (2026-11-11)

- Se añadieron los archivos portátiles de la aplicación.
- Se limitan los repositorios de actualización a las 30 versiones más recientes.
- Se añadieron las opciones por cuenta en la interfaz multicuenta integrada.
- Se corrigieron problemas con la automatización del combate de Zani.
- Se corrigieron problemas con el inicio de desafíos desde la pantalla de equipo.
- Las versiones portátiles se distribuyen sin instaladores ni firma de código.

## v3.7.20-beta.8 (2026-11-11)

- Las versiones portátiles se distribuyen sin instaladores ni firma de código.

## v3.7.20-beta.7 (2026-11-11)

- Los archivos portátiles del servidor chino se distribuyen mediante MirrorChyan.

## v3.7.20-beta.6 (2026-11-11)

- Se añadieron las opciones por cuenta en la interfaz multicuenta integrada.
- Se corrigieron problemas con la automatización del combate de Zani.
- Se corrigieron problemas con el inicio de desafíos desde la pantalla de equipo.

## v3.7.20-beta.5 (2026-11-10)

- Se limitan los repositorios de actualización a las 30 versiones más recientes.

## v3.7.20-beta.4 (2026-11-10)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.20-beta.3 (2026-11-10)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.20-beta.2 (2026-11-10)

- Se añadieron los archivos portátiles de la aplicación.

## v3.7.20-beta.1 (2026-11-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.19 (2026-11-05)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.18 (2026-11-04)

- Las actualizaciones de la aplicación se comprueban solo después de cerrar el juego.

## v3.7.17 (2026-11-04)

- Se eliminó la pestaña antigua de configuración multicuenta.
- Se eliminaron los enlaces de patrocinio.

## v3.7.16 (2026-11-04)

- Se eliminaron los enlaces de descarga y comunidad de la interfaz.
- Se actualizaron las instrucciones de instalación desde el código fuente.

## v3.7.15 (2026-11-04)

- Se eliminó la pestaña antigua de código de personajes.

## v3.7.14 (2026-11-04)

- Se mejoró la automatización del combate de personajes.
- Se mejoró el reconocimiento de personajes.
- Se corrigieron problemas con evitar interacciones con Llaves del Corazón al recoger objetos.
- Se actualizaron los enlaces de descarga.
- Se añadió la interfaz Qt con tareas agrupadas e iconos del juego adaptados al tema.
- Se actualizó el icono para omitir diálogos.

## v3.7.14-beta.7 (2026-11-03)

- Se actualizó el icono para omitir diálogos.

## v3.7.14-beta.6 (2026-11-03)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.14-beta.5 (2026-11-03)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.14-beta.4 (2026-11-03)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.14-beta.3 (2026-11-03)

- Se añadió la interfaz Qt con tareas agrupadas e iconos del juego adaptados al tema.

## v3.7.14-beta.2 (2026-11-01)

- Se actualizaron los enlaces de descarga.

## v3.7.14-beta.1 (2026-11-01)

- Se mejoró la automatización del combate de personajes.
- Se mejoró el reconocimiento de personajes.
- Se corrigieron problemas con evitar interacciones con Llaves del Corazón al recoger objetos.

## v3.7.13 (2026-10-30)

- Se añadió el desafío automático de la final de Eliminación Tácita para mejorar la puntuación.
- Se corrigieron problemas con la detección de combate en el Abismo tras desaparecer el aviso inicial.

## v3.7.13-beta.1 (2026-10-29)

- Se corrigieron problemas con la detección de combate en el Abismo tras desaparecer el aviso inicial.

## v3.7.12 (2026-10-28)

- Se añadió la automatización de Eliminación Tácita.
- Se corrigieron problemas con el reconocimiento de la interfaz de Suisui en pantallas ultrapanorámicas.
- Se corrigieron problemas con el reinicio del estado de tareas de combate único antes de repetirlas.
- Se corrigieron problemas con evitar interacciones con Llaves del Corazón al recoger objetos.
- Se añadió la consulta de descripciones de equipos tras importarlos.
- Se añadió la detección y exportación del equipo actual.
- Se mejoró la automatización del combate de Roccia.

## v3.7.12-beta.2 (2026-10-28)

- Se corrigieron problemas con el reinicio del estado de tareas de combate único antes de repetirlas.
- Se corrigieron problemas con evitar interacciones con Llaves del Corazón al recoger objetos.
- Se añadió la consulta de descripciones de equipos tras importarlos.
- Se añadió la detección y exportación del equipo actual.
- Se mejoró la automatización del combate de Roccia.

## v3.7.12-beta.1 (2026-10-27)

- Se añadió la automatización de Eliminación Tácita.
- Se corrigieron problemas con el reconocimiento de la interfaz de Suisui en pantallas ultrapanorámicas.

## v3.7.11 (2026-10-25)

- Se añadió la detección automática de calidad de los recursos del juego.
- Se corrigieron problemas con la selección del atacante principal en equipos con dos sanadores.
- Se añadió la configuración de tareas por cuenta.
- Se añadió la automatización del combate de Lingyang, Aalto, Lumi, Yangyang.
- Se corrigieron problemas con los iconos de salto tintados y las confirmaciones de misiones en pantallas ultrapanorámicas.

## v3.7.11-beta.3 (2026-10-25)

- Se corrigieron problemas con los iconos de salto tintados y las confirmaciones de misiones en pantallas ultrapanorámicas.

## v3.7.11-beta.2 (2026-10-24)

- Se añadió la configuración de tareas por cuenta.
- Se añadió la automatización del combate de Lingyang, Aalto, Lumi, Yangyang.

## v3.7.11-beta.1 (2026-10-23)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.10 (2026-10-23)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.9 (2026-10-23)

- Se corrigieron problemas con los errores de acceso al Taller y los enlaces obsoletos.

## v3.7.8 (2026-10-23)

- Se actualizó el Taller de equipos personalizados.

## v3.7.7 (2026-10-22)

- Se añadió la automatización del combate de Suoming.

## v3.7.6 (2026-10-21)

- Se añadieron los métodos de captura HDR y Auto HDR.
- Se mejoró la liberación del ataque cargado mejorado de Buling según la barra de adivinación.
- Se corrigieron problemas con el reinicio del estado de combate automático al desactivar o reiniciar.
- Se actualizaron las traducciones de personajes y tareas.
- Se mejoró el tiempo en campo y la prioridad de cambio de los sanadores.
- Se añadió el desplazamiento de descripciones largas de equipos.

## v3.7.5 (2026-10-08)

- Se mejoró el centrado de cámara antes de moverse para recoger Ecos.
- Se corrigieron problemas con la entrada de Aemeath sin Intro en equipos con dos apoyos.
- Se corrigieron problemas con la confusión del vuelo de Mornye con un derribo.
- Se mejoró la selección de objetivos, los tiempos de reutilización y los cambios en combate.
- Se mejoró la automatización del combate de Hsin.

## v3.7.4 (2026-10-05)

- Se corrigieron problemas con el farmeo de Ecos de jefes de coste 4.
- Se añadió la automatización del combate de la forma Electro de Rover.
- Se corrigieron problemas con las estadísticas de Ecos por hora tras las tareas diarias.

## v3.7.3 (2026-10-03)

- Se actualizó la mejora de Ecos por lotes.
- Se corrigieron problemas con la reanudación del farmeo tras morir un personaje.
- Se añadió la teleportación directa a jefes de Pesadilla especiales.
- Se corrigieron problemas con el farmeo de asentamientos de Pesadilla.

## v3.7.2 (2026-10-03)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.7.1 (2026-10-01)

- Se actualizaron los argumentos de inicio del juego configurados.
- Se actualizó el farmeo de Campos Tácitos.
- Se añadió la automatización del combate de Hsin.

## v3.7.0 (2026-10-01)

- Se actualizó la compatibilidad con la versión 3.7 del juego.
- Se corrigieron problemas con el inicio de sesión y cambio de varias cuentas.
- Se corrigieron problemas con la automatización del combate de Ciaccona.
- Se añadió el cambio entre código de equipo importado e integrado.
- Se corrigieron problemas con la detección de botones de confirmación.
- Se añadió la exploración, búsqueda e importación de equipos del Taller.
- Se corrigieron problemas con el estado final tras completar las tareas diarias de todas las cuentas.

## v3.6.9-beta.1 (2026-09-25)

- Se corrigieron problemas con la detección de botones de confirmación.
- Se añadió la exploración, búsqueda e importación de equipos del Taller.
- Se corrigieron problemas con el estado final tras completar las tareas diarias de todas las cuentas.

## v3.6.8 (2026-09-11)

- Se añadió la automatización del combate de Jingran.
- Se actualizó la automatización del combate de Zani, Phoebe, Rover.

## v3.6.7 (2026-09-06)

- Se mejoró la automatización del combate de Lucy, Rebecca, Mornye.
- Se corrigieron problemas con la apertura y navegación de la Guía.
- Se mejoró la prevención de movimientos no deseados del ratón.
- Se añadió la automatización del combate de Lingyang.
- Se añadió el reconocimiento de personajes.
- Se mejoró el inicio de sesión automático.

## v3.6.7-beta.2 (2026-09-05)

- Se añadió la automatización del combate de Lingyang.
- Se añadió el reconocimiento de personajes.

## v3.6.7-beta.1 (2026-08-29)

- Se mejoró la automatización del combate de Lucy, Rebecca, Mornye.
- Se corrigieron problemas con la apertura y navegación de la Guía.
- Se mejoró la prevención de movimientos no deseados del ratón.

## v3.6.6 (2026-08-27)

- Se corrigieron problemas con el manejo de enlaces de equipos del Taller.

## v3.6.6-beta.1 (2026-08-25)

- Se corrigieron problemas con el manejo de enlaces de equipos del Taller.

## v3.6.5 (2026-08-24)

- Se corrigieron problemas con la apertura y navegación de la Guía.
- Se mejoró la automatización del combate de Qingxiao, Zani, Phoebe, Rover.

## v3.6.4 (2026-08-21)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.6.3 (2026-08-21)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.6.2 (2026-08-20)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.6.1 (2026-08-20)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.6.0 (2026-08-20)

- Se actualizó la compatibilidad con la versión 3.6 del juego.
- Se añadió la automatización del combate de Qingxiao.
- Se mejoró la gestión de equipos personalizados.
- Se añadió la eliminación de equipos personalizados.
- Se corrigieron problemas con las carpetas ilegibles de equipos personalizados.
- Se corrigieron problemas con la inicialización de la forma Aero de Rover.
- Se actualizó la fusión de Ecos por lotes.
- Se mejoró el inicio de desafíos desde la pantalla de equipo.

## v3.5.32 (2026-08-18)

- Se añadió el Taller de equipos personalizados.
- Se añadió el reintento de asentamientos de Pesadilla si no se recoge el Eco.
- Se actualizaron los enlaces de descarga.
- Se mejoró la gestión de equipos personalizados.
- Se corrigieron problemas con los fallos de inicio por DLL ausentes.

## v3.5.32-beta.2 (2026-08-18)

- Se mejoró la gestión de equipos personalizados.

## v3.5.32-beta.1 (2026-08-18)

- Se añadió el Taller de equipos personalizados.
- Se añadió el reintento de asentamientos de Pesadilla si no se recoge el Eco.
- Se actualizaron los enlaces de descarga.

## v3.5.31 (2026-08-17)

- Se actualizó el lanzador.
- Se corrigieron problemas con el inicio de la aplicación.

## v3.5.30 (2026-08-17)

- Se mejoró la interfaz de la aplicación.

## v3.5.29 (2026-08-17)

- Se dejan de comprobar actualizaciones a través del lanzador antiguo.

## v3.5.28 (2026-08-17)

- Se añadió la selección de jefes semanales de nivel 90.
- Se mejoró la automatización del combate de Zani, Phoebe, Rover.
- Se añadió la mejora de Ecos con varias resoluciones.
- Se añadió la fusión de Ecos en pantallas 21:9.
- Se corrigieron problemas con el bloqueo de Aemeath al esperar la Intro de un sanador.
- Se añadieron las tareas personalizadas activadas por defecto.
- Se actualizaron los enlaces de descarga.
- Se actualizaron las instrucciones de instalación desde el código fuente.
- Se mejoró la automatización del combate de Zani, Phoebe.
- Se mejoró el tamaño de descarga de la versión portátil.
- Se añadió el enlace web del lanzador.

## v3.5.28-beta.9 (2026-08-16)

- Se añadió el enlace web del lanzador.

## v3.5.28-beta.8 (2026-08-16)

- Se mejoró el tamaño de descarga de la versión portátil.

## v3.5.28-beta.7 (2026-08-16)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.28-beta.6 (2026-08-16)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.28-beta.5 (2026-08-10)

- Se mejoró la automatización del combate de Zani, Phoebe.

## v3.5.28-beta.4 (2026-08-09)

- Se añadieron las tareas personalizadas activadas por defecto.
- Se actualizaron los enlaces de descarga.
- Se actualizaron las instrucciones de instalación desde el código fuente.

## v3.5.28-beta.3 (2026-08-08)

- Se corrigieron problemas con el bloqueo de Aemeath al esperar la Intro de un sanador.

## v3.5.28-beta.2 (2026-08-08)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.28-beta.1 (2026-08-08)

- Se añadió la selección de jefes semanales de nivel 90.
- Se mejoró la automatización del combate de Zani, Phoebe, Rover.
- Se añadió la mejora de Ecos con varias resoluciones.
- Se añadió la fusión de Ecos en pantallas 21:9.

## v3.5.27 (2026-08-06)

- Se añadió la automatización del Jardín en pantallas ultrapanorámicas.
- Se mejoró la automatización del combate de Aemeath, Denia, Chisa.
- Se mejoró la automatización del combate de Aemeath, Denia, Suisui.
- Se añadió el cambio a un sanador antes del combate.

## v3.5.27-beta.5 (2026-08-05)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.27-beta.4 (2026-08-05)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.27-beta.3 (2026-08-05)

- Se añadió la automatización del Jardín en pantallas ultrapanorámicas.
- Se mejoró la automatización del combate de Aemeath, Denia, Chisa.
- Se mejoró la automatización del combate de Aemeath, Denia, Suisui.
- Se añadió el cambio a un sanador antes del combate.

## v3.5.26-beta.1 (2026-08-04)

- Se añadió la automatización del Jardín en pantallas ultrapanorámicas.
- Se mejoró la automatización del combate de Aemeath, Denia, Chisa.

## v3.5.25 (2026-08-03)

- Se mejoró la automatización del combate de Suisui.
- Se añadió la compatibilidad con pantallas 21:9.
- Se mejoró la compatibilidad con pantallas 21:9.
- Se añadió el inicio de sesión en pantallas 21:9.
- Se corrigieron problemas con los bucles de ataque cargado de Aemeath por mantener pulsado el cambio.
- Se mejoró la automatización del combate de la nueva forma de Yangyang.
- Se mejoró la interfaz de la aplicación.

## v3.5.25-beta.11 (2026-08-02)

- Se mejoró la automatización del combate de la nueva forma de Yangyang.

## v3.5.25-beta.10 (2026-08-02)

- Se corrigieron problemas con los bucles de ataque cargado de Aemeath por mantener pulsado el cambio.

## v3.5.25-beta.9 (2026-08-02)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.25-beta.8 (2026-08-02)

- Se añadió el inicio de sesión en pantallas 21:9.

## v3.5.25-beta.7 (2026-08-01)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.25-beta.6 (2026-08-01)

- Se mejoró la compatibilidad con pantallas 21:9.

## v3.5.25-beta.5 (2026-07-31)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.25-beta.4 (2026-07-31)

- Se mejoró la automatización del combate de Suisui.
- Se añadió la compatibilidad con pantallas 21:9.

## v3.5.24-beta.3 (2026-07-31)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.24-beta.2 (2026-07-31)

- Se añadió la compatibilidad con pantallas 21:9.

## v3.5.24-beta.1 (2026-07-30)

- Se mejoró la automatización del combate de Suisui.

## v3.5.23 (2026-07-30)

- Se mejoró la automatización del combate de Suisui.
- Se mejoró la automatización del combate de la nueva forma de Yangyang.

## v3.5.22 (2026-07-30)

- Se corrigieron problemas con el farmeo de Campos Tácitos.

## v3.5.21 (2026-07-30)

- Se corrigieron problemas con la automatización del combate de la nueva forma de Yangyang.
- Se añadió la automatización del combate de Suisui.
- Se mejoró la automatización del combate de Suisui.
- Se mejoró el farmeo de Nidos de Pesadilla.

## v3.5.20 (2026-07-29)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.19 (2026-07-27)

- Se corrigieron problemas con las ventanas emergentes que impedían entrar a desafíos.
- Se añadieron los avisos de configuración diaria no válida.
- Se corrigieron problemas con la tarea semanal del Jardín.
- Se eliminó la tarea automática antigua de modo roguelike.

## v3.5.19-beta.1 (2026-07-26)

- Se corrigieron problemas con las ventanas emergentes que impedían entrar a desafíos.
- Se añadieron los avisos de configuración diaria no válida.

## v3.5.18 (2026-07-26)

- Se actualizó el lanzador.
- Se mejoró la ejecución de tareas diarias.

## v3.5.17 (2026-07-25)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.5.16 (2026-07-25)

- Se añadió el inicio del juego al ejecutar la aplicación por primera vez.

## v3.5.15 (2026-07-25)

- Se añadió el farmeo de jefes de coste 4 tras las tareas diarias.
- Los Nidos de Pesadilla se ejecutan antes de gastar la energía diaria.
- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.5.15-beta.2 (2026-07-24)

- Los Nidos de Pesadilla se ejecutan antes de gastar la energía diaria.

## v3.5.15-beta.1 (2026-07-24)

- Se añadió el farmeo de jefes de coste 4 tras las tareas diarias.

## v3.5.14 (2026-07-24)

- Se añadió la fusión automática de más de 1.000 Ecos descartados.

## v3.5.13 (2026-07-24)

- Se corrigieron problemas con el icono de la aplicación en el lanzador.

## v3.5.12 (2026-07-23)

- Se añadió el icono de la aplicación en el lanzador.

## v3.5.11 (2026-07-23)

- Se mejoró la salida de instancias de Pesadilla al cumplir el objetivo diario de Ecos.
- Se corrigieron problemas con la automatización del combate de Phoebe, Zani.
- Se actualizaron los nombres de formas y variantes de personajes.
- Se corrigieron problemas con el salto de diálogos y misiones.
- Se corrigieron problemas con el farmeo diario con menos de 240 de energía.
- Se mejoró la interfaz de la aplicación.
- Se corrigieron problemas con los nombres de formas y variantes de personajes.
- Se mejoró la tarea semanal del Jardín.

## v3.5.11-beta.3 (2026-07-22)

- Se mejoró la salida de instancias de Pesadilla al cumplir el objetivo diario de Ecos.
- Se corrigieron problemas con la automatización del combate de Phoebe, Zani.
- Se actualizaron los nombres de formas y variantes de personajes.
- Se corrigieron problemas con el salto de diálogos y misiones.
- Se corrigieron problemas con el farmeo diario con menos de 240 de energía.
- Se mejoró la interfaz de la aplicación.

## v3.5.10-beta.2 (2026-07-22)

- Se corrigieron problemas con el salto de diálogos y misiones.
- Se corrigieron problemas con el farmeo diario con menos de 240 de energía.

## v3.5.10-beta.1 (2026-07-20)

- Se mejoró la salida de instancias de Pesadilla al cumplir el objetivo diario de Ecos.
- Se corrigieron problemas con la automatización del combate de Phoebe, Zani.
- Se actualizaron los nombres de formas y variantes de personajes.

## v3.5.9 (2026-07-18)

- Se mejoró la automatización del combate de Zani, Phoebe, Shorekeeper.

## v3.5.8 (2026-07-17)

- Se mejoró la teleportación directa a un jefe de coste 4 seleccionado.
- Se mejoró el farmeo de Nidos de Pesadilla.

## v3.5.7 (2026-07-14)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.5.6 (2026-07-14)

- Se actualizó el farmeo de Nidos de Pesadilla.
- Se actualizó el farmeo de asentamientos de Pesadilla.

## v3.5.5 (2026-07-12)

- Se mejoró el inicio de desafíos desde la pantalla de equipo.

## v3.5.4 (2026-07-12)

- Se añadió el reconocimiento de aspectos de personajes del juego 3.5.

## v3.5.3 (2026-07-12)

- Se añadieron los ejecutables de Windows firmados.

## v3.5.2 (2026-07-11)

- Se mejoró la apertura y navegación de la Guía.
- Se mejoró el inicio de desafíos desde la pantalla de equipo.
- Se corrigieron problemas con el reconocimiento de personajes.

## v3.5.1 (2026-07-11)

- Se actualizó el farmeo de Nidos de Pesadilla.
- Se actualizaron las traducciones de personajes y tareas.
- Se mejoró el inicio de sesión automático.

## v3.5.0 (2026-07-10)

- Se añadió la automatización del combate de la nueva forma de Yangyang.
- Se actualizó el farmeo de Campos Tácitos.
- Se corrigieron problemas con el uso de energía almacenada.
- Se mejoró el regreso tras fallar un desafío del Jardín.
- Se mejoró el cambio de personajes.

## v3.4.18-beta.1 (2026-07-07)

- Se mejoró el regreso tras fallar un desafío del Jardín.
- Se mejoró el cambio de personajes.

## v3.4.17 (2026-07-01)

- Se mejoró la automatización del combate de Hiyuki, Lucilla, Verina, Lucy, Rebecca.
- Se corrigieron problemas con la automatización del combate de Zani, Phoebe.
- Se corrigieron problemas con la tarea semanal del Jardín.

## v3.4.16 (2026-06-30)

- Se mejoró la navegación de tareas diarias.
- Se mejoró la tarea semanal del Jardín.

## v3.4.15 (2026-06-28)

- Se corrigieron problemas con el inicio de sesión y cambio de varias cuentas.
- Se mejoró la automatización del combate de Hiyuki, Lucilla.

## v3.4.14 (2026-06-26)

- Se corrigieron problemas con la automatización del combate de Rebecca.
- Se mejoró la automatización del combate de Verina.

## v3.4.13 (2026-06-25)

- Se corrigieron problemas con la detección errónea de combate al escalar.
- Se mejoró la tarea semanal del Jardín.

## v3.4.12 (2026-06-25)

- Se corrigieron problemas con la automatización del combate de Lynae.
- Se mejoró la automatización del combate de Hiyuki, Lucilla.
- Se corrigieron problemas con la selección de recompensas del Jardín.

## v3.4.11 (2026-06-24)

- Se mejoró la tarea semanal del Jardín.
- Se mejoró la apertura del mapa antes de teleportarse para revivir.
- Se mejoró la automatización del combate de Lynae, Buling.
- Se actualizaron las traducciones de personajes y tareas.

## v3.4.10 (2026-06-22)

- Se añadió la automatización del combate de Rebecca.
- Se mejoró la automatización del combate de Lucy, Lucilla.
- Se corrigieron problemas con los ajustes de teclas de utilidad de personajes.

## v3.4.10-beta.1 (2026-06-21)

- Se añadió la automatización del combate de Rebecca.
- Se mejoró la automatización del combate de Lucy, Lucilla.

## v3.4.9 (2026-06-21)

- Se corrigieron problemas con la detección del estado de combate.
- Se actualizaron las traducciones de personajes y tareas.

## v3.4.8 (2026-06-19)

- Se mejoró la automatización del combate de Lucilla.
- Se mejoró el cambio de personajes.
- Se mejoró la automatización del combate de Lucilla, Hiyuki.
- Se añadió una tecla configurable para la Guía.
- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.
- Se corrigieron problemas con la tarea semanal del Jardín.
- Se corrigieron problemas con la apertura del mapa antes de teleportarse para revivir.
- Se añadió la automatización del combate de Lucy.
- Se mejoró la automatización del combate de personajes.
- Se corrigieron problemas con el reconocimiento de personajes.

## v3.4.8-beta.4 (2026-06-18)

- Se corrigieron problemas con la tarea semanal del Jardín.
- Se corrigieron problemas con la apertura del mapa antes de teleportarse para revivir.

## v3.4.8-beta.3 (2026-06-18)

- Se añadió una tecla configurable para la Guía.
- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.4.8-beta.2 (2026-06-18)

- Se mejoró el cambio de personajes.
- Se mejoró la automatización del combate de Lucilla, Hiyuki.

## v3.4.8-beta.1 (2026-06-18)

- Se mejoró la automatización del combate de Lucilla.

## v3.4.7 (2026-06-16)

- Se corrigieron problemas con el farmeo de Campos Tácitos.
- Se corrigieron problemas con la ejecución de tareas diarias.
- Se añadió la automatización del combate de Lucilla.
- Se corrigieron problemas con la reanudación del farmeo tras morir un personaje.
- Se corrigieron problemas con la apertura y navegación de la Guía.
- Se añadió la tarea semanal del Jardín.
- Se actualizó el salto de mensajes del juego.
- Se añadió el guardado del modo de código de personajes seleccionado.
- Se mejoró la automatización del combate de Aemeath, Hiyuki.
- Se mejoró la automatización del combate de Phrolova, Shorekeeper.
- Se añadió la automatización del combate de Lucilla.
- Se mejoró la automatización del combate de Verina, Cartethyia, Lynae.
- Se añadió el gasto de energía restante tras las tareas diarias.

## v3.4.7-beta.9 (2026-06-16)

- Se añadió el gasto de energía restante tras las tareas diarias.

## v3.4.7-beta.8 (2026-06-16)

- Se añadió la automatización del combate de Lucilla.
- Se mejoró la automatización del combate de Verina, Cartethyia, Lynae.

## v3.4.7-beta.7 (2026-06-15)

- Se añadió la tarea semanal del Jardín.
- Se mejoró la automatización del combate de Phrolova, Shorekeeper.

## v3.4.7-beta.6 (2026-06-15)

- Se actualizó el salto de mensajes del juego.
- Se añadió el guardado del modo de código de personajes seleccionado.
- Se mejoró la automatización del combate de Aemeath, Hiyuki.

## v3.4.7-beta.5 (2026-06-14)

- Se mejoró la tarea semanal del Jardín.

## v3.4.7-beta.4 (2026-06-14)

- Se añadió la tarea semanal del Jardín.

## v3.4.7-beta.3 (2026-06-14)

- Se corrigieron problemas con la apertura y navegación de la Guía.

## v3.4.7-beta.2 (2026-06-14)

- Se añadió la automatización del combate de Lucilla.
- Se corrigieron problemas con la reanudación del farmeo tras morir un personaje.

## v3.4.7-beta.1 (2026-06-12)

- Se corrigieron problemas con el farmeo de Campos Tácitos.
- Se corrigieron problemas con la ejecución de tareas diarias.

## v3.4.6 (2026-06-11)

- El lanzador se cierra automáticamente al iniciar la aplicación.

## v3.4.5-beta.2 (2026-06-11)

- El lanzador se cierra automáticamente al iniciar la aplicación.

## v3.4.5-beta.1 (2026-06-11)

- El lanzador se cierra automáticamente al iniciar la aplicación.

## v3.4.4 (2026-06-10)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.4.3 (2026-06-10)

- Se corrigieron problemas con la ejecución de tareas diarias.

## v3.4.2 (2026-06-09)

- Se corrigieron problemas con la recogida de recompensas de actividad diaria.

## v3.4.1 (2026-06-09)

- Se corrigieron problemas con la ejecución de tareas diarias.
- Se corrigieron problemas con la teleportación a desafíos.
- Se actualizó la apertura y navegación de la Guía.

## v3.4.0 (2026-06-09)

- Se actualizó la compatibilidad con la versión 3.4 del juego.
- Se actualizó la apertura y navegación de la Guía.
- Se corrigieron problemas con las ventanas de inicio de sesión del servidor global.

## v3.3.81-beta.1 (2026-06-06)

- Se corrigieron problemas con las ventanas de inicio de sesión del servidor global.

## v3.3.80 (2026-06-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.79 (2026-06-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.78 (2026-06-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.77 (2026-06-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.76 (2026-06-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.75 (2026-06-06)

- Se corrigieron problemas con las ventanas de inicio de sesión del servidor global.
- Se corrigieron problemas con la ejecución de tareas diarias.
- Se actualizó el lanzador.
- Se mejoró el editor de código de personajes personalizados.
- Se mejoraron las traducciones de personajes y tareas.
- Se corrigieron problemas con la teleportación durante eventos de recompensas dobles.
- Se corrigieron problemas con el inicio cuando falta la variable de entorno PATH.

## v3.3.75-beta.6 (2026-06-05)

- Se corrigieron problemas con el inicio cuando falta la variable de entorno PATH.

## v3.3.75-beta.5 (2026-06-05)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.75-beta.4 (2026-06-05)

- Se mejoró el editor de código de personajes personalizados.
- Se mejoraron las traducciones de personajes y tareas.
- Se corrigieron problemas con la teleportación durante eventos de recompensas dobles.

## v3.3.75-beta.3 (2026-06-05)

- Se actualizó el lanzador.

## v3.3.75-beta.2 (2026-06-05)

- Se corrigieron problemas con la ejecución de tareas diarias.

## v3.3.75-beta.1 (2026-06-05)

- Se corrigieron problemas con las ventanas de inicio de sesión del servidor global.

## v3.3.74 (2026-06-05)

- Se actualizaron los ejecutables de Windows firmados.

## v3.3.73 (2026-06-04)

- Se añadieron los ejecutables de Windows firmados.

## v3.3.72 (2026-06-03)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.71 (2026-06-03)

- Se añadió el editor de código de personajes personalizados.

## v3.3.70 (2026-06-03)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.69 (2026-06-01)

- Se mejoró la automatización del combate de Chisa.
- Se mejoró la interfaz de la aplicación.

## v3.3.68 (2026-06-01)

- Se corrigieron problemas con la tarea semiautomática de modo roguelike.

## v3.3.67 (2026-06-01)

- Se corrigieron problemas con el inicio de sesión automático.
- Se mejoró la ejecución de tareas diarias.

## v3.3.66 (2026-05-31)

- Se corrigieron problemas con la gestión de recompensas del pase mensual.
- Se corrigieron problemas con el inicio de sesión automático.

## v3.3.65 (2026-05-30)

- Se corrigieron problemas con la automatización del combate de Hiyuki.
- Se mejoró el farmeo de Ecos de jefes de coste 4.

## v3.3.64 (2026-05-30)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.63 (2026-05-30)

- Se actualizó el lanzador.

## v3.3.62 (2026-05-30)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.61 (2026-05-30)

- Se añadió la visualización de notas de actualización.

## v3.3.60 (2026-05-30)

- Se corrigieron problemas con la navegación de tareas diarias.
- Se mejoró la automatización del combate de Iuno.
- Se corrigieron problemas con el cierre tras terminar las tareas diarias.

## v3.3.59 (2026-05-28)

- Se mejoró la automatización del combate de Lynae.

## v3.3.58 (2026-05-28)

- Se corrigieron problemas con la automatización del combate de Phrolova.

## v3.3.57 (2026-05-28)

- Se corrigieron problemas con el cambio de personajes.
- Se mejoró la selección de objetivos, los tiempos de reutilización y los cambios en combate.

## v3.3.56 (2026-05-26)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.55 (2026-05-26)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.54 (2026-05-26)

- Se mejoró la automatización del combate de Phrolova.

## v3.3.53 (2026-05-26)

- Se corrigieron problemas con el inicio de la aplicación.

## v3.3.52 (2026-05-26)

- Se añadió la ocultación del UID del juego en Ajustes.

## v3.3.51 (2026-05-25)

- Se actualizaron las indicaciones de configuración gráfica NVIDIA.
- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.3.50 (2026-05-24)

- Se actualizaron las indicaciones de configuración gráfica NVIDIA.
- Se mejoró la automatización del combate de personajes.

## v3.3.49 (2026-05-24)

- Se mejoró la automatización del combate de personajes.
- Se corrigieron problemas con el farmeo del Explorador Sin Nombre.

## v3.3.48 (2026-05-24)

- Se añadió la teleportación directa a un jefe de coste 4 seleccionado.
- Se añadieron las opciones agrupadas de tareas diarias.
- Se mejoró la teleportación a desafíos.
- Se mejoró la automatización del combate de Aemeath.
- Se mejoró la automatización del combate de Aemeath, Denia, Chisa.

## v3.3.47-beta.1 (2026-05-23)

- Se añadió la teleportación directa a un jefe de coste 4 seleccionado.
- Se añadieron las opciones agrupadas de tareas diarias.
- Se mejoró la teleportación a desafíos.
- Se mejoró la automatización del combate de Aemeath.

## v3.3.46 (2026-05-22)

- Se corrigieron problemas con la automatización del combate de personajes.

## v3.3.45 (2026-05-22)

- Se mejoró la automatización del combate de personajes.
- Se añadió la reanudación del farmeo tras morir un personaje.

## v3.3.44 (2026-05-22)

- Se corrigieron problemas con la automatización del combate de personajes.

## v3.3.43 (2026-05-21)

- Se corrigieron problemas con la automatización del combate de personajes.

## v3.3.42 (2026-05-21)

- Se actualizó el cambio de personajes.

## v3.3.41 (2026-05-21)

- Se añadió la automatización del combate de Denia.

## v3.3.40 (2026-05-21)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.39 (2026-05-21)

- Se corrigieron problemas con la reanudación de tareas pausadas y la exportación de registros.

## v3.3.38 (2026-05-20)

- Se mejoraron las tareas diarias de varias cuentas.
- Se mejoró la mejora de Ecos por lotes.

## v3.3.37 (2026-05-20)

- Se añadió el inicio de sesión y cambio de varias cuentas.
- Se mejoró la navegación y las indicaciones sobre filtros gráficos.

## v3.3.36 (2026-05-18)

- Se mejoraron las tareas diarias de varias cuentas.

## v3.3.35 (2026-05-18)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.34 (2026-05-18)

- Se corrigieron problemas con la mejora de Ecos por lotes.

## v3.3.33 (2026-05-17)

- Se corrigieron problemas con la prevención de movimientos no deseados del ratón.

## v3.3.32 (2026-05-17)

- Se corrigieron problemas con el inicio de sesión y cambio de varias cuentas.

## v3.3.31 (2026-05-17)

- Se corrigieron problemas con las plantillas de reconocimiento ausentes.

## v3.3.30 (2026-05-17)

- Se mejoraron las tareas diarias de varias cuentas.

## v3.3.29 (2026-05-17)

- Se corrigieron problemas con las tareas diarias de varias cuentas.
- Se actualizó el salto de mensajes del juego.

## v3.3.28 (2026-05-16)

- Se corrigieron problemas con las tareas diarias de varias cuentas.

## v3.3.27 (2026-05-15)

- Se mejoró la apertura y navegación de la Guía.

## v3.3.26 (2026-05-14)

- Se corrigieron problemas con el uso de energía almacenada.
- Se actualizó la teleportación durante eventos de recompensas dobles.

## v3.3.25 (2026-05-13)

- Se corrigieron problemas con la reanudación del farmeo tras morir un personaje.
- Se mejoró la automatización del combate de Phoebe, Roccia.

## v3.3.23 (2026-05-09)

- Se corrigieron problemas con el farmeo del Explorador Sin Nombre.

## v3.3.22 (2026-05-09)

- Se corrigieron problemas con el uso de energía almacenada.

## v3.3.21 (2026-05-08)

- Se añadió la pausa tras mejorar un Eco con éxito.
- Se añadió el cambio a un sanador tras luchar contra un jefe.

## v3.3.20 (2026-05-08)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.19 (2026-05-08)

- Se mejoró la automatización del combate de Cartethyia.

## v3.3.18 (2026-05-07)

- Se mejoraron las tareas diarias de varias cuentas.
- Se mejoró la automatización del combate de Mornye, Hiyuki, Sigrika.
- Se actualizaron los enlaces de descarga.

## v3.3.17 (2026-05-06)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.3.16 (2026-05-06)

- Se corrigieron problemas con la ejecución de tareas diarias.
- Se corrigieron problemas con la teleportación a desafíos.

## v3.3.15 (2026-05-06)

- Se añadió el reconocimiento del aspecto alternativo de Mornye.

## v3.3.14 (2026-05-04)

- Se corrigieron problemas con los ataques cargados de los personajes.

## v3.3.13 (2026-05-04)

- Se mejoró la automatización del combate de Hiyuki.

## v3.3.12 (2026-05-04)

- Se añadió la automatización del combate de Hiyuki.
- Se añadieron las comprobaciones del controlador gráfico para reconocimiento de texto con GPU.

## v3.3.11 (2026-05-03)

- Se corrigieron problemas con el cambio de personaje tras el combate para recoger Ecos.

## v3.3.10 (2026-05-03)

- Se actualizó el farmeo de Nidos de Pesadilla.

## v3.3.9 (2026-05-03)

- Se actualizó la mejora de Ecos por lotes.

## v3.3.8 (2026-05-03)

- Se corrigieron problemas con el reconocimiento de texto.

## v3.3.7 (2026-05-03)

- Se actualizó el salto de diálogos y misiones.
- Se corrigieron problemas con la gestión de recompensas del pase mensual.

## v3.3.6 (2026-05-02)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.5 (2026-05-02)

- Se corrigieron problemas con la fusión de Ecos por lotes.

## v3.3.4 (2026-05-02)

- Se corrigieron problemas con el inicio de sesión y cambio de varias cuentas.

## v3.3.3 (2026-04-30)

- Se corrigieron problemas con los ataques cargados de los personajes.

## v3.3.2 (2026-04-30)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.3.1 (2026-04-30)

- Se actualizó la compatibilidad con la versión 3.3 del juego.

## v3.2.12 (2026-04-25)

- Se actualizaron los enlaces de descarga.

## v3.2.11 (2026-04-23)

- Se mejoró el reconocimiento de texto con NPU.

## v3.2.10 (2026-04-21)

- Se mejoró la automatización del combate de Sigrika.

## v3.2.9 (2026-04-21)

- Se corrigieron problemas con el inicio de sesión y cambio de varias cuentas.

## v3.2.8 (2026-04-14)

- Se mejoró el salto de mensajes del juego.
- Se actualizaron las traducciones de la interfaz al coreano.

## v3.2.7 (2026-04-12)

- Se añadieron las indicaciones para actualizar el controlador NPU.

## v3.2.6 (2026-04-12)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.2.5 (2026-04-09)

- Se añadió el salto de mensajes del juego.

## v3.2.4 (2026-04-08)

- Se corrigieron problemas con el salto de diálogos y misiones.

## v3.2.3 (2026-04-08)

- Se mejoró la fusión de Ecos por lotes.
- Se añadió la fusión de Ecos en chino tradicional.

## v3.2.2 (2026-04-07)

- Se corrigieron problemas con los interruptores de tareas activadas por eventos.

## v3.2.1 (2026-04-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.2.0 (2026-04-06)

- Se mejoró el reconocimiento de personajes.

## v3.1.94 (2026-04-04)

- Se eliminó el soporte de juego en la nube.
- Se corrigieron problemas con la teleportación a desafíos.
- Se mejoró la automatización del combate de Aemeath, Lynae, Mornye.

## v3.1.93 (2026-04-01)

- Se mejoró el inicio de sesión y cambio de varias cuentas.
- Se mejoró la automatización del combate de Luuk Herssen.

## v3.1.92 (2026-03-30)

- Se corrigieron problemas con la automatización del combate de Sigrika.

## v3.1.91 (2026-03-30)

- Se mejoró la espera del reinicio del juego tras actualizarlo.
- Se mejoró la automatización del combate de Mornye.

## v3.1.90 (2026-03-26)

- Se añadió el cierre tras terminar las tareas diarias.
- Se añadió la configuración de tareas por cuenta.
- Se mejoró el inicio de sesión automático.

## v3.1.89 (2026-03-24)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.88 (2026-03-24)

- Se corrigieron problemas con el inicio de sesión automático.
- Se añadió el inicio de sesión y cambio de varias cuentas.

## v3.1.87 (2026-03-24)

- Se corrigieron problemas con la detección del estado de combate.
- Se mejoró la recogida de recompensas de Campos Tácitos.
- Se mejoró la selección de objetivos, los tiempos de reutilización y los cambios en combate.

## v3.1.86 (2026-03-23)

- Se corrigieron problemas con la automatización del combate de personajes.

## v3.1.85 (2026-03-23)

- Se añadió el inicio de sesión del cliente Bilibili.

## v3.1.84 (2026-03-22)

- Se añadió la interacción con la ventana de inicio de sesión del servidor chino.

## v3.1.83 (2026-03-21)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.1.82 (2026-03-20)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.81 (2026-03-20)

- Se corrigieron problemas con el farmeo de Campos Tácitos.

## v3.1.80 (2026-03-20)

- Se añadió la automatización del combate de Sigrika.

## v3.1.79 (2026-03-20)

- Se corrigieron problemas con el farmeo de Campos Tácitos.
- Se añadió la ejecución de tareas programadas.
- Se corrigieron problemas con la recogida de recompensas de actividad diaria.

## v3.1.78 (2026-03-18)

- Se actualizaron los enlaces de descarga.

## v3.1.77 (2026-03-18)

- Se mejoró la automatización del combate de Augusta.

## v3.1.76 (2026-03-18)

- Se añadió el farmeo del Explorador Sin Nombre.
- Se mejoró el inicio de sesión automático.
- Se mejoró la teleportación a desafíos.

## v3.1.75 (2026-03-17)

- Se corrigieron problemas con el reconocimiento y filtrado de atributos de Ecos.

## v3.1.74 (2026-03-17)

- Se corrigieron problemas con el reconocimiento y filtrado de atributos de Ecos.

## v3.1.73 (2026-03-17)

- Se mejoró la mejora de Ecos por lotes.
- Se corrigieron problemas con la recogida de recompensas de Campos Tácitos.
- Se corrigieron problemas con la gestión de recompensas del pase mensual.

## v3.1.72 (2026-03-16)

- Se corrigieron problemas con el cambio de personaje tras el combate para recoger Ecos.
- Se mejoró el salto de diálogos y misiones.

## v3.1.71 (2026-03-14)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.1.70 (2026-03-13)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.69 (2026-03-13)

- Se mejoró la automatización del combate de Aemeath, Lynae.

## v3.1.68 (2026-03-13)

- Se mejoró la automatización del combate de Aemeath, Lynae.

## v3.1.67 (2026-03-13)

- Se actualizó la gestión de recompensas del pase mensual.

## v3.1.66 (2026-03-13)

- Se actualizó la gestión de recompensas del pase mensual.
- Se corrigieron problemas con los errores de captura al cambiar la ventana del juego.

## v3.1.65 (2026-03-11)

- Se mejoró el reconocimiento de texto con NPU.
- Se corrigieron problemas con la mejora de Ecos por lotes.

## v3.1.63 (2026-03-10)

- Se mejoró el reconocimiento de texto con NPU.

## v3.1.62 (2026-03-09)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.61 (2026-03-09)

- Se añadió la ejecución de tareas programadas.
- Se actualizaron las traducciones de personajes y tareas.
- Se mejoró la automatización del combate de Verina.

## v3.1.59 (2026-03-09)

- Se añadió la ejecución de tareas programadas.

## v3.1.58 (2026-03-09)

- Se corrigieron problemas con la selección automática de la NPU Intel Ultra.
- Se mejoró la automatización del combate de Chisa.

## v3.1.57 (2026-03-07)

- Se corrigieron problemas con el reconocimiento de texto con NPU.
- Se añadió la automatización del combate de Chisa.

## v3.1.56 (2026-03-06)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.55 (2026-03-06)

- Se mejoró la selección automática de la NPU Intel Ultra.

## v3.1.54 (2026-03-05)

- Se añadió la selección automática de la NPU Intel Ultra.

## v3.1.53 (2026-03-03)

- La tarea de mejora de Ecos se muestra solo cuando la interfaz está en chino.

## v3.1.52 (2026-03-03)

- Se mejoró la apertura y navegación de la Guía.

## v3.1.51 (2026-03-02)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.50 (2026-03-02)

- Se corrigieron problemas con la automatización del combate de Augusta.

## v3.1.49 (2026-03-02)

- Se mejoró la selección de objetivos, los tiempos de reutilización y los cambios en combate.
- Se mejoró la automatización del combate de Aemeath.

## v3.1.48 (2026-03-02)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.47 (2026-03-02)

- Se corrigieron problemas con la selección de objetivos, los tiempos de reutilización y los cambios en combate.
- Se corrigieron problemas con el farmeo de Campos Tácitos.

## v3.1.46 (2026-03-01)

- Se mejoraron las comprobaciones del Levitador en combate.
- Se corrigieron problemas con la automatización del combate de Shorekeeper, Verina.

## v3.1.45 (2026-02-28)

- Se mejoró la automatización del combate de Shorekeeper, Verina.

## v3.1.44 (2026-02-28)

- Se añadió el aviso de activar la afinación sincronizada antes de mejorar Ecos.

## v3.1.43 (2026-02-28)

- Se corrigieron problemas con la ejecución de tareas diarias.
- Se corrigieron problemas con el farmeo de Ecos de jefes de coste 4.

## v3.1.42 (2026-02-28)

- Se mejoró la ejecución de tareas diarias.
- Se mejoró el inicio de sesión automático.
- Se mejoró la automatización del combate de Rover.

## v3.1.41 (2026-02-27)

- Se mejoró la automatización del combate de Lynae.

## v3.1.40 (2026-02-27)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.39 (2026-02-27)

- Se corrigieron problemas con las tareas diarias atascadas en la pantalla de Convocación.

## v3.1.38 (2026-02-27)

- Se corrigieron problemas con los ataques normales que continuaban tras el combate.

## v3.1.37 (2026-02-27)

- Se corrigieron problemas con el soporte de juego en la nube.

## v3.1.36 (2026-02-26)

- Se mejoró el reconocimiento y filtrado de atributos de Ecos.

## v3.1.35 (2026-02-26)

- Se mejoraron las comprobaciones de atributos críticos de Ecos.

## v3.1.34 (2026-02-26)

- Se corrigieron problemas con la permanencia en el inventario de Ecos tras una mejora.

## v3.1.33 (2026-02-26)

- Se añadió el cambio del método de captura en Ajustes.

## v3.1.32 (2026-02-26)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.31 (2026-02-26)

- Se añadió la automatización del combate de Luuk Herssen.

## v3.1.30 (2026-02-26)

- Se añadió la versión de depuración de la aplicación.

## v3.1.29 (2026-02-25)

- Se mejoró la captura de pantalla.

## v3.1.28 (2026-02-25)

- Se corrigieron problemas con los ataques normales que continuaban tras el combate.

## v3.1.27 (2026-02-25)

- Se mejoró el reconocimiento de personajes.

## v3.1.26 (2026-02-25)

- Se corrigieron problemas con los tiempos de espera al iniciar.

## v3.1.25 (2026-02-24)

- Se corrigieron problemas con el inicio con silencio en segundo plano y sin dispositivo de audio.

## v3.1.24 (2026-02-24)

- Se corrigieron problemas con los tiempos de espera al iniciar.
- Se mejoró el salto de diálogos y misiones.

## v3.1.23 (2026-02-24)

- Se corrigieron problemas con el reconocimiento de personajes.

## v3.1.22 (2026-02-24)

- Se mejoraron las comprobaciones de atributos críticos de Ecos.

## v3.1.21 (2026-02-24)

- Se mejoró la fusión de Ecos por lotes.
- Se actualizó el reconocimiento y filtrado de atributos de Ecos.
- Se corrigieron problemas con los ataques normales que continuaban tras el combate.
- Se corrigieron problemas con la mejora de Ecos por lotes.

## v3.1.20 (2026-02-23)

- Se corrigieron problemas con los ataques normales que continuaban tras el combate.

## v3.1.19 (2026-02-19)

- Se actualizó la automatización del combate de Mornye.
- Se corrigieron problemas con la ejecución de tareas diarias.

## v3.1.18 (2026-02-18)

- Se añadió la captura HDR en juego en la nube.

## v3.1.17 (2026-02-18)

- Se corrigieron problemas con el soporte de juego en la nube.
- Se mejoró el reconocimiento y gasto de energía.

## v3.1.16 (2026-02-18)

- Se añadió el cambio de atributos principales de Ecos por lotes.

## v3.1.15 (2026-02-18)

- Se corrigieron problemas con la conservación del bloqueo de Ecos al mejorarlos.

## v3.1.14 (2026-02-18)

- Se corrigieron problemas con la conservación del bloqueo de Ecos al mejorarlos.

## v3.1.13 (2026-02-18)

- Se corrigieron problemas con el farmeo de Ecos de jefes de coste 4.

## v3.1.12 (2026-02-17)

- Se corrigieron problemas con la mejora de Ecos por lotes.
- Se mejoró la navegación de tareas diarias.

## v3.1.11 (2026-02-16)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.1.10 (2026-02-16)

- Se mejoró el tiempo en campo y la prioridad de cambio de los sanadores.
- Se mejoró la automatización del combate de Aemeath.

## v3.1.9 (2026-02-16)

- Se mejoró la automatización del combate de Aemeath.
- Se mejoró el tiempo en campo y la prioridad de cambio de los sanadores.
- Se mejoró el farmeo de Ecos de jefes de coste 4.

## v3.1.8 (2026-02-15)

- Se corrigieron problemas con la fusión de Ecos por lotes.
- Se corrigieron problemas con la automatización del combate de Aemeath.

## v3.1.7 (2026-02-15)

- Se corrigieron problemas con la mejora de Ecos por lotes.

## v3.1.6 (2026-02-15)

- Se mejoró la automatización del combate de Aemeath.

## v3.1.5 (2026-02-14)

- Se mejoró la automatización del combate de Aemeath.
- Se actualizó la automatización del combate de Mornye.

## v3.1.4 (2026-02-13)

- Se mejoró la automatización del combate de Aemeath.

## v3.1.3 (2026-02-13)

- Se mejoró la automatización del combate de Aemeath.

## v3.1.2 (2026-02-13)

- Se mejoró la automatización del combate de Aemeath, Mornye.

## v3.1.1 (2026-02-12)

- Se mejoró la mejora de Ecos por lotes.

## v3.1.0 (2026-02-12)

- Se añadió la mejora de Ecos por lotes.

## v3.0.35 (2026-02-12)

- Se eliminó el cambio automático de la rueda de utilidades.
- Se mejoró la prevención de movimientos no deseados del ratón.
- Se corrigieron problemas con el cambio de personaje tras el combate para recoger Ecos.

## v3.0.34 (2026-02-11)

- Se mejoró la detección del estado de combate.

## v3.0.33 (2026-02-11)

- Se mejoró el inicio de la aplicación.
- Se mejoró el cambio de personaje tras el combate para recoger Ecos.
- Se mejoró el farmeo de Nidos de Pesadilla.

## v3.0.32 (2026-02-11)

- Se corrigieron problemas con la detección del estado de combate.

## v3.0.31 (2026-02-11)

- Se añadió el tema claro.
- Se corrigieron problemas con la visualización correcta de la ventana del lanzador.

## v3.0.30 (2026-02-11)

- Se corrigieron problemas con el soporte de juego en la nube.

## v3.0.29 (2026-02-09)

- Se mejoró la automatización del combate de Aemeath.

## v3.0.28 (2026-02-08)

- Se mejoró el farmeo de Nidos de Pesadilla.

## v3.0.27 (2026-02-07)

- Se actualizó el farmeo de Campos Tácitos.
- Se mejoró la automatización del combate de Lynae, Mornye.
- Se mejoró el farmeo de Nidos de Pesadilla.
- Se mejoró la detección del estado de combate.

## v3.0.26 (2026-02-06)

- Se añadió la automatización del combate de Aemeath.
- Se mejoró la automatización del combate de Chisa.
- Se añadió el ajuste automático de la ventana a 16:9.

## v3.0.25 (2026-01-30)

- Se eliminó el soporte de juego en la nube en versiones antiguas de Windows.

## v3.0.24 (2026-01-30)

- Se eliminó el ajuste automático de la ventana a 16:9.

## v3.0.23 (2026-01-29)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.0.22 (2026-01-29)

- Se mejoró el soporte de juego en la nube.
- Se corrigieron problemas con la visualización correcta de la ventana del lanzador.

## v3.0.21 (2026-01-21)

- Se mejoró la espera del reinicio del juego tras actualizarlo.

## v3.0.20 (2026-01-20)

- Se corrigieron problemas con la detención de tareas durante el combate.

## v3.0.19 (2026-01-20)

- Se mejoró la detección del estado de combate.
- Se mejoró el manejo de la tecla de interacción en combate.
- Se mejoró el farmeo de Nidos de Pesadilla.
- Se mejoró la automatización del combate de Sanhua, Zani.
- Se mejoró el momento de Liberación de Resonancia.

## v3.0.18 (2026-01-16)

- Se mejoró el cambio de personaje tras el combate para recoger Ecos.

## v3.0.17 (2026-01-16)

- Se mejoró la automatización del combate de Mornye.

## v3.0.16 (2026-01-15)

- Se añadió la automatización del combate de Mornye.

## v3.0.15 (2026-01-13)

- Se mejoró el cambio de personaje tras el combate para recoger Ecos.

## v3.0.14 (2026-01-11)

- Se actualizaron las instrucciones de juego en la nube.

## v3.0.13 (2026-01-10)

- Se añadió el farmeo del jefe Hyvatia.
- Se mejoró el reconocimiento y gasto de energía.

## v3.0.12 (2026-01-09)

- Se mejoró la automatización del combate de Lupa.

## v3.0.11 (2026-01-08)

- Se mejoró el manejo de ventanas con varios monitores.
- Se mejoró el reinicio automático del juego tras actualizarlo.

## v3.0.10 (2026-01-07)

- Se añadió el reinicio automático del juego tras actualizarlo.

## v3.0.9 (2026-01-07)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.0.8 (2026-01-01)

- Se mejoró el manejo de la tecla de interacción en combate.
- Se mejoró la ejecución de tareas diarias.

## v3.0.7 (2025-12-29)

- Se mejoró el manejo de la tecla de interacción en combate.
- Se añadió 15 repeticiones del Desafío de Forja.

## v3.0.6 (2025-12-29)

- Se actualizó ejecutar Nidos de Pesadilla antes de gastar la energía diaria.

## v3.0.5 (2025-12-28)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.0.4 (2025-12-28)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.0.3 (2025-12-28)

- Se corrigieron problemas con el farmeo de Nidos de Pesadilla.

## v3.0.2 (2025-12-27)

- Versión de mantenimiento; no se registraron cambios adicionales visibles para el usuario.

## v3.0.1 (2025-12-27)

- Se mejoró el farmeo de Nidos de Pesadilla.
- Se mejoró el farmeo de asentamientos de Pesadilla.

## v3.0.0 (2025-12-27)

- Se actualizaron los Nidos y asentamientos de Pesadilla en el grupo de tareas diarias.
- Se mejoró el farmeo de Nidos de Pesadilla.
- Se mejoró el farmeo de asentamientos de Pesadilla.
