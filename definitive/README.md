# Definitive Edition — сборки

Всё приложение — это сайт `trilogy/` (меню + три игры) в своей оболочке. Сначала `trilogy/sync-games.sh`.

| Что | Команда | Результат |
|---|---|---|
| Android | `definitive/android/build-apk.sh` | `definitive/release/AIProtocol-Trilogy-DE.apk` (пакет `com.aiprotocol.trilogy`) |
| Google Play (AAB) | `definitive/android/build-aab.sh` | `definitive/release/AIProtocol-Trilogy-DE.aab`, подпись ключом загрузки; всё для Console — в `definitive/play/README.md` |
| Windows 10/11 | `definitive/windows/build-win.sh` | `definitive/release/AIProtocol-Trilogy-DE-Setup.exe` (~110 МБ, в git не кладётся — больше лимита GitHub) |

- Android: WebView отдаёт файлы из `assets/site` по адресу `https://appassets.androidplatform.net/`, у меню и игр один origin, общий прогресс. «Назад» в игре — как Esc, в меню — свернуть.
- Windows: Electron, сайт открывается как `app://trilogy/`. F11 или Alt+Enter — полный экран. Сохранения в `%APPDATA%\aiprotocol-trilogy`, удаление игры их не трогает.
- Нужны пакеты: `aapt apksigner zipalign dalvik-exchange android-sdk-platform-23 nsis`, JDK 17+, node.
- Ключ подписи APK создаётся один раз в `~/.aiprotocol-trilogy.jks`. Чтобы обновления ставились поверх, собирай тем же ключом (`KEYSTORE=...`).
