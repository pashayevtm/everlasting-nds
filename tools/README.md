# Бесконечное лето для Nintendo DS (порт, в разработке)

Собственный движок визуальной новеллы на C (libnds) + компилятор Ren'Py-сценария в байткод. Верхний экран - фон и персонажи,
нижний - реплики, варианты ответа (кнопки или касание) и меню.

## Сборка ROM в облаке GitHub (ничего ставить не нужно)
1. Создайте на github.com пустой репозиторий (New repository).
2. Распакуйте архив и загрузите ВСЁ содержимое в репозиторий (Add file -> Upload files). Папка `.github` скрытая: если её нет после загрузки,
   создайте файл вручную (Add file -> Create new file) с именем `.github/workflows/build.yml` и вставьте содержимое из архива.
3. Вкладка Actions -> "Build NDS ROM" -> дождаться зелёной галочки (несколько минут). Внизу страницы запуска в Artifacts скачайте `everlasting-nds` (внутри `everlasting.nds`).
4. Если запуск красный: скачайте артефакт `logs` (build.log) или скопируйте текст ошибки из шага "Build ROM" и пришлите.

## Сборка у себя
1. Установить devkitPro (devkitARM, libnds, libfat, libfilesystem, ndstool): https://devkitpro.org/wiki/Getting_Started
2. Переменные окружения: `DEVKITPRO`, `DEVKITARM`. Нужен Python 3 + Pillow (`pip install pillow`).
3. `make data` (один раз, результат уже закоммичен), затем `make` -> `everlasting.nds`. Запуск: melonDS или DeSmuME. Сохранения пишутся в FAT (для эмулятора нужен SD-образ).
4. `make test` - тесты на ПК (компилятор сценария, VM, текст, графика, меню, сохранения; main.c проверяется только на типы).

## Устройство
- `tools/rpy2bin.py` - .rpy -> `script.bin` (байткод ESN1). `tools/mkassets.py` - картинки -> `assets.bin` (палитра + RLE). `tools/mkfont.py` - шрифт (кириллица).
- `engine/vm.c` - интерпретатор; `game.c` - история, прочитанное, сохранения; `gfx.c` - композиция; `text.c` - UTF-8 текст;
  `menu.c`/`app.c`/`menuview.c` - меню и экраны; `audio.c` - чтение и воспроизведение звуков из `nitrofs/audio.bin`.
- `source/main.c` - всё вместе на консоли. Данные из `embed/` вшиваются шаблонным правилом bin2o (`script_bin`, `font_bin`, `assets_bin`); основной пак ресурсов читается из NitroFS (`nitrofs/assets.bin`).
- Имена ресурсов: фон `bg_<имя>`, CG `cg_<имя>`, спрайт `<персонаж>_<атрибуты>` (пробелы -> `_`, не длиннее 23 символов), заглавный фон `bg_title`.

## Управление
Игра: A или касание - дальше; варианты: вверх/вниз + A или касание; Y - авто; R - пропуск прочитанного; X - история; START - пауза.

## Статус
См. `PROGRESS.md` и `HANDOFF.md`. Код для консоли ещё не собирался (нет devkitPro там, где писался). Права на графику и музыку игры принадлежат
их авторам: используйте ресурсы из своей копии игры и проверьте условия распространения.

## Как работать с готовым ROM (без пересборки)
Движок собирается один раз. Всё содержимое игры лежит в файловой системе ROM (NitroFS): `script.bin` (сценарий), `assets.bin` (фоны, CG, спрайты), `font.bin` (шрифт).
- `python3 tools/rom_tool.py list everlasting.nds` - список файлов внутри ROM; `extract` - достать файл; `replace rom.nds out.nds script.bin=новый.bin assets.bin=новый.bin` - подменить.
- `python3 tools/script_edit.py export script.bin строки.tsv` / `import` - править тексты в готовом `script.bin` без компиляции.
- `python3 tools/update_rom.py base.nds out.nds --rpy ... --assets ... --audio ... --config ...` - всё содержимое одной командой.
- `python3 tools/patch_rom.py` - название и значок ROM.
- Пересборка нужна только при изменении кода движка (`engine/`, `source/`).
