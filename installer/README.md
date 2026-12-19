# Установщик Angel Launcher

Отдельная маленькая программа со своим окном в стиле лаунчера.
Внутри неё вложен собранный лаунчер.

Что делает:
- ставит лаунчер в `%LOCALAPPDATA%\Programs\Angel Launcher` (права администратора не нужны);
- создаёт ярлык в меню «Пуск» и, по желанию, на рабочем столе;
- добавляет запись в «Параметры → Приложения», чтобы лаунчер удалялся как обычная программа;
- кладёт рядом `uninstall.exe` (копия установщика, запускается с `--uninstall`).
  При удалении можно оставить или стереть сборки, миры и настройки.

Сборка (Windows):
```
cd launcher && npm ci && npx tauri build --no-bundle
cd ../installer && npm ci
set ANGEL_LAUNCHER_EXE=..\launcher\src-tauri\target\release\angel-launcher.exe
npx tauri build --no-bundle
```
Готовый файл: `installer/src-tauri/target/release/angel-setup.exe`.
Без `ANGEL_LAUNCHER_EXE` получится тестовая сборка, в которой нечего устанавливать.
