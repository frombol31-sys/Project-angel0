# Angel Launcher

Открытый лаунчер Minecraft. Полупрозрачное окно: сквозь него размыто виден рабочий стол. Логотип: белые крылья и золотой нимб (оригинал в `assets/logo.png`).

![Предпросмотр](preview.png)

## Что уже есть
- Полупрозрачное окно: Acrylic на Windows 10/11, Vibrancy на macOS. На Linux окно без размытия, с более плотным фоном.
- Своя строка заголовка (свернуть, закрыть, перетаскивание), вкладки, кнопка входа.
- Список сборок (пока одна, «Обычная игра»), выбор версии для сборки, новости.
- Список версий из официального файла Mojang (если интернета нет, показывается запасной список).

- Вход через Microsoft (код на сайте Microsoft, пароль лаунчер не видит). После входа у кнопки аккаунта ник и голова скина.
- Офлайн-режим: игра по нику для игры без интернета, по локальной сети и на своём сервере.
  Включается в меню аккаунта и доступен, только пока в лаунчер добавлен аккаунт Microsoft с купленной игрой
  (так же устроено в Prism Launcher). UUID считается так же, как в самой игре.
- Установщик со своим окном (папка `installer/`).

## Что будет дальше
1. Скачивание версии и запуск игры.
2. Автообновление.
3. Общая сборка модов и кнопка «Играть на нашем сервере».

## Как включить вход через Microsoft
Лаунчеру нужен свой Client ID в Microsoft. Это бесплатно, делается один раз.

1. Зайдите на [portal.azure.com](https://portal.azure.com) → **App registrations** → **New registration**.
   - Имя: `Angel Launcher`.
   - Supported account types: **Personal Microsoft accounts only**.
   - Redirect URI не нужен.
2. В приложении откройте **Authentication** и включите **Allow public client flows** → Save.
3. Скопируйте **Application (client) ID** со страницы Overview.
4. Подайте заявку Mojang на доступ к Minecraft API с этим Client ID: [aka.ms/mce-reviewappid](https://aka.ms/mce-reviewappid). Пока заявку не одобрили, лаунчер пишет «Mojang ещё не одобрил это приложение».
5. В репозитории на GitHub: **Settings → Secrets and variables → Actions → Variables → New repository variable**, имя `ANGEL_MS_CLIENT_ID`, значение — Client ID. Следующая сборка подхватит его сама.

Для сборки у себя: `ANGEL_MS_CLIENT_ID=... npm run build`.

Вход сохраняется в папке данных лаунчера (`%APPDATA%\io.github.angel-launcher\account.json`, там только refresh-токен). Кнопка «Выйти из аккаунта» удаляет его.

## Как запустить у себя
Нужны [Node.js](https://nodejs.org) (LTS) и [Rust](https://rustup.rs).
На Windows ещё нужны «Microsoft C++ Build Tools» (Rust подскажет при установке).

```
cd launcher
npm install
npm run dev
```

Готовый установщик для Windows собирает GitHub Actions (`.github/workflows/windows.yml`) и выкладывает в релиз «Тестовая сборка». Рядом лежит файл `.sha256`, чтобы проверить, что установщик не подменили.

## Как устроен проект
- `src/` — внешний вид окна: `index.html`, `styles.css`, `main.js`.
- `assets/logo.png` — логотип с прозрачным фоном, `app-icon.png` — из него собраны иконки программы (`npx tauri icon app-icon.png`).
- `src-tauri/` — программа на Rust (Tauri). Сюда добавится скачивание, проверка файлов и запуск игры.
- Шрифты Cormorant Garamond и Nunito Sans лежат локально, лицензия OFL.
