# Google Play: что загружать и что отвечать

Сборка: `trilogy/sync-games.sh`, потом `definitive/android/build-aab.sh` → `definitive/release/AIProtocol-Trilogy-DE.aab`.

## Файлы

| Где в Play Console | Файл |
|---|---|
| Выпуск → App bundle | `release/AIProtocol-Trilogy-DE.aab` |
| Значок приложения 512×512 | `play/icon-512.png` |
| Графический баннер 1024×500 | `play/feature-graphic-1024x500.jpg` (исходник `feature-graphic.html`) |
| Скриншоты телефона / планшета 7" и 10" (16:9) | `play/screen-ru-*.jpg` (русская страница), `play/screen-en-*.jpg` (английская) |
| Политика конфиденциальности (URL) | `play/privacy.html` (на английском): нужна публичная ссылка |

## Подпись

- AAB подписан **ключом загрузки** (`~/.aiprotocol-upload.jks`, алиас `upload`, пароль в `~/.aiprotocol-upload.jks.pass`). В git их нет.
- При первом выпуске включи **Play App Signing**: ключ подписи приложения хранит Google. Если ключ загрузки потеряется, его можно сбросить через поддержку Play, и приложение останется тем же.
- APK с сайта подписан другим ключом. Версия из Play не встанет поверх него, поэтому сначала удали APK-версию. Прогресс при этом удалится.

## Настройки приложения в Console

- Приложение или игра: **Игра**, категория **Экшен** (или «Приключения»).
- Бесплатно, без рекламы, без встроенных покупок.
- **Безопасность данных**: «Приложение не собирает и не передаёт данные пользователей». Это правда: в манифесте нет даже разрешения INTERNET, всё лежит внутри.
- **Целевая аудитория**: 18+ (или 16–17 и 18+). Не для детей.
- **Возрастной рейтинг (IARC)**. Отвечай честно:
  - насилие: да, реалистичное, с кровью (Gore Zone);
  - опасные действия: да, езда на крышах поездов (с предупреждением);
  - нецензурная лексика, наркотики, азарт, общение пользователей: нет (если в диалогах нет мата).
  - самоубийство и самоповреждение: нет (в трилогии Gore Zone собирается в редакции для Play: самоубийства нет);
  - насилие над детьми: нет (детей и подростков в Gore Zone нельзя ранить или убить, их только сбивает с ног, без крови).

  Ожидаемый рейтинг: PEGI 16–18 / ESRB M.
- **Реклама**: нет. **Доступ к приложению**: без входа, всё доступно.
- **Новостные приложения / медицина / финансы / госприложения**: нет.

## Что изменено в приложении ради Play

- `targetSdkVersion` 36 (Android 16), как требует Play для новых приложений и обновлений.
- «Назад» на Android 13–16 работает через `OnBackInvokedDispatcher`: при target 36 старый `onBackPressed()` не вызывается.
- Картинка заходит под вырез камеры. У `.jpg` правильный MIME, раньше постеры отдавались как `octet-stream`.
- Из сборки убраны service worker и web-манифест. В приложении они не нужны, а старый кэш мог бы мешать обновлениям.
- Название приложения на двух языках: «AI PROTOCOL Трилогия» / «AI PROTOCOL Trilogy».
- Gore Zone внутри трилогии всегда в редакции для Google Play (`window.GZ_PLAY = 1`, вставляет `trilogy/sync-games.sh`).
- Сюжет Зацепера: погибший на Сортировочной — взрослый парень (23 года), а не подросток; в лучшей концовке парень у поручня просто примеривается к зацепу.
- При первом запуске показывается предупреждение: зацепинг смертельно опасен, в игре есть насилие. Это снижает риск отказа по правилам о «опасных действиях».

## Тексты страницы

### Русский

**Название (30):** AI PROTOCOL: Трилогия DE

**Краткое описание (80):** Три игры одной железнодорожной линии: 2014, 2040 и 2041. Одна история.

**Полное описание:**

Одна линия. Три истории. Двадцать семь лет.

AI PROTOCOL: Трилогия · Definitive Edition: три связанные игры о пригородной ветке и о тех, кто на ней катался.

ЧАСТЬ I · ЗАЦЕПЕР (2014–2015)
Пригород, электрички и Лёха в красной олимпийке. Крыши вагонов, прыжки и провод над головой в три тысячи вольт. Семь концовок.

ЧАСТЬ II · КОНЕЧНАЯ (2040–2041)
Заброшенная станция, бесконечная зима и человек, которому некуда идти. Выживание у огня и электричка 23:58, которой нет в расписании.

ЧАСТЬ III · GORE ZONE (2041)
Тест №4471. Оператор: Тестер №0. Физическая песочница, где каждое убийство кормит Порчу.

DEFINITIVE EDITION
• Все три игры в одном приложении. Следующая часть открывается после прохождения предыдущей.
• Настоящие 3D-катсцены между частями на движке игр.
• Русский и английский языки.
• Без рекламы, без покупок, без интернета.

Внимание: это вымысел. Зацепинг смертельно опасен. Никогда не повторяйте это в жизни. Игра содержит сцены насилия и крови.

### English

**Title (30):** AI PROTOCOL: The Trilogy DE

**Short description (80):** Three games on one railway line: 2014, 2040 and 2041. One story.

**Full description:**

One line. Three stories. Twenty-seven years.

AI PROTOCOL: The Trilogy · Definitive Edition: three connected games about a suburban branch line and the people who rode it.

PART I · ZACEPER (2014–2015)
Suburbs, commuter trains and Lyokha in a red track jacket. Train roofs, jumps and a 3,000-volt wire overhead. Seven endings.

PART II · KONECHNAYA (2040–2041)
An abandoned station, an endless winter and a man with nowhere else to go. Survive by the fire and wait for the 23:58 train that is not on any timetable.

PART III · GORE ZONE (2041)
Test #4471. Operator: Tester #0. A physics sandbox where every kill feeds the Rot.

DEFINITIVE EDITION
• All three games in one app. Each part unlocks when you finish the one before it.
• Real-time 3D cutscenes between the parts, made in the game engine.
• Russian and English.
• No ads, no purchases, no internet needed.

Warning: this is fiction. Train surfing kills. Never try it in real life. Contains scenes of violence and blood.
