# CasesMod 2.0, нативный XUi-интерфейс

Переделка окна вскрытия кейса с IMGUI-наложения на нативный XUi (7D2D V3.4).
Сердце мода (логика наград, тиры, джекпот, орда) без изменений, взято из
`src/CasesMod` (v1.4.0). Здесь живёт только новый GUI.

## Статус

Работает полностью: заголовок и тир, числа, шанс джекпота, кнопки
«Забрать» / «Вскрыть ещё», плашка награды, панель шансов, картинка кейса
по тиру, прокрут ленты, масштаб под 1366x768. Собрано, проверки пройдены
(167/0), архив `CasesMod-2.0.zip` собран и проверен.

Путь отрисовки один: нативное XUi-окно. `CaseOverlay` (IMGUI) оставлен
только как запасной. Его `OnGUI` сразу выходит, пока открыто нативное окно
(`if (CaseConfig.NativeUi && CaseUiNative.IsOpenNow()) return;`), поэтому
две ленты больше не накладываются.

## Файлы

- `CaseUiNative.cs` — `CaseUiNative` (открытие/закрытие, Tick) и
  `XUiC_CaseWindow : XUiController`. Значения пишутся в виды напрямую,
  биндингов в XML нет.
- `CaseOverlay.cs` — старый IMGUI-оверлей, теперь только фолбэк (см. выше).
- `ModFiles/Config/XUi_InGame/windows.xml` + `xui.xml` — окно
  `windowCaseOpening`, группа `caseOpening` (`always_update="true"`).
- `ModFiles/UIAtlases/CaseUiAtlas/` — атлас спрайтов + `settings.xml`.
- `ModFiles/Config/Localization.csv` — ключи окна (caseSpinSub,
  caseJackpotChance, caseOdds, caseOddsHint, caseReceived, casePlaced).
- Генераторы: `gen_case_window_xml.py`, `gen_ui_atlas.py`, `preview_case_window.py`.

## Что исправлено (почему предыдущая попытка уходила в зацикл)

1. `XUiC_CaseWindow.Update` зовёт `base.Update(_dt)`. Без этого смена
   спрайта и сдвиг ленты только помечали `isDirty` и никогда не
   применялись: лента стояла на месте.
2. Один путь отрисовки. IMGUI-оверлей и XUi-лента больше не рисуют
   одновременно.
3. `UpdateStrip` считает `frac = pos - FloorToInt(pos)` (было `pos - b`,
   давало 8..9 и склеивало ячейки). Пересборка ячеек только при сдвиге
   на целую позицию (`b != baseIndex`).
4. `StateKey` не включает `baseIndex`: полный пересчёт библиотеки значений
   шёл каждый кадр и был тем самым «зациклом».
5. `Animate` защищён от двойного прохода за кадр (`lastAnimatedFrame ==
   Time.frameCount`), иначе `Tick` + `Update` крутили анимацию дважды.
6. Динамические спрайты (кейс, иконки ленты) ставятся через
   `SetSpriteImmediately` (а не `SpriteName`, который не применяется на
   уже показанном виде).
7. Видимые элементы в `windows.xml` стартуют с `visible="false"`,
   показываются кодом; кнопки и иконки имеют `name`, иначе `Apply` их
   не находит.

## Масштаб под малые экраны

`FitScreen` каждый кадр: `raw = min(w/1920, h/1080)`; `s = (raw>=0.35 &&
raw<0.999) ? raw : 1`. На 1366x768 окно уменьшается до 0.71 и входит в
экран целиком. На 1920x1080 и выше масштаб 1.

## Сборка и развёртывание

```
dotnet build src/CasesMod-2.0/CasesMod.csproj -c Debug
```
Каталог с игрой по умолчанию `E:\7 Days To Die` (ключ
`-p:SevenDaysToDieDir=...`). Скрипты `scripts/deploy_mod.py` и
`scripts/pack_nexus_release.py` настроены на `src/CasesMod-2.0`. Имя
сборки `CasesMod`, ставить 2.0 в игру только вместо 1.4.0.
