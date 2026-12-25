// Rust-часть лаунчера: окно, вход через Microsoft, запуск игры
// (с Fabric, Forge и NeoForge) и Ангел-строитель.

mod auth;
mod offline;
mod builder;
mod gemini;
mod lang;
mod java;
mod download;
mod game;
mod modrinth;
mod datapack;

use auth::{AccountInfo, AuthError, DeviceCode, Endpoints, Session};
use serde::{Deserialize, Serialize};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Mutex;
use tauri::{AppHandle, Emitter, Manager, State};
use tauri_plugin_opener::OpenerExt;

/// Client ID приложения Angel Launcher в Microsoft Azure (студия AI Protocol).
/// Это не секрет: он виден каждому, кто входит через лаунчер.
/// Для своей сборки можно задать другой переменной окружения ANGEL_MS_CLIENT_ID.
const MS_CLIENT_ID: &str = match option_env!("ANGEL_MS_CLIENT_ID") {
    Some(id) if !id.is_empty() => id,
    _ => "d666e2ee-4bef-4f08-90b6-95a4fd0b26f2",
};

fn client_id() -> Result<&'static str, AuthError> {
    if MS_CLIENT_ID.trim().is_empty() {
        Err(AuthError::NoClientId)
    } else {
        Ok(MS_CLIENT_ID.trim())
    }
}

// ---------- Полупрозрачность ----------

/// Какой эффект стекла удалось включить: "acrylic", "blur", "vibrancy" или "none".
struct Glass(Mutex<&'static str>);

// ---------- Java ----------

/// Готовит Java для версии игры: узнаёт у Mojang, какая нужна, и скачивает,
/// если её ещё нет. Ход скачивания приходит в окно событием "java-progress".
#[tauri::command]
async fn java_ensure(app: AppHandle, version: String) -> Result<java::JavaReady, String> {
    let http = reqwest::Client::builder()
        .connect_timeout(std::time::Duration::from_secs(20))
        .timeout(std::time::Duration::from_secs(10 * 60))
        .build()
        .map_err(|e| e.to_string())?;
    let dir = app
        .path()
        .app_data_dir()
        .map_err(|_| lang::tr("Нет папки данных", "No app data folder"))?
        .join("runtimes");
    let need = java::required(&http, java::VERSION_MANIFEST, &version).await?;
    let progress_app = app.clone();
    java::ensure(&http, java::RUNTIMES, &dir, &need, move |p| {
        let _ = progress_app.emit("java-progress", p);
    })
    .await
}

/// Окно сообщает выбранный язык: на нём приходят ошибки и ответы ИИ.
#[tauri::command]
fn set_language(lang: String) {
    lang::set_english(lang == "en");
}

#[tauri::command]
fn glass_mode(glass: State<Glass>) -> &'static str {
    *glass.0.lock().unwrap()
}

/// Подкрашивает стекло окна под тему. На Windows цвет Acrylic задаётся при включении,
/// поэтому включаем его заново с другим цветом. На macOS и Linux ничего не нужно.
#[tauri::command]
#[allow(unused_variables)]
fn glass_theme(window: tauri::WebviewWindow, glass: State<Glass>, dark: bool) {
    #[cfg(target_os = "windows")]
    {
        let tint = glass_tint(dark);
        match *glass.0.lock().unwrap() {
            "acrylic" => { let _ = window_vibrancy::apply_acrylic(&window, Some(tint)); }
            "blur" => { let _ = window_vibrancy::apply_blur(&window, Some(tint)); }
            _ => {}
        }
    }
}

#[cfg(target_os = "windows")]
fn glass_tint(dark: bool) -> (u8, u8, u8, u8) {
    if dark { (22, 20, 31, 120) } else { (246, 242, 236, 90) }
}

#[allow(unused_variables)]
fn apply_glass(window: &tauri::WebviewWindow) -> &'static str {
    #[cfg(target_os = "windows")]
    {
        // Acrylic: Windows 10 1803+ и Windows 11. Если не вышло, обычное размытие.
        if window_vibrancy::apply_acrylic(window, Some(glass_tint(false))).is_ok() {
            return "acrylic";
        }
        if window_vibrancy::apply_blur(window, Some(glass_tint(false))).is_ok() {
            return "blur";
        }
    }

    #[cfg(target_os = "macos")]
    {
        use window_vibrancy::{NSVisualEffectMaterial, NSVisualEffectState};
        if window_vibrancy::apply_vibrancy(
            window,
            NSVisualEffectMaterial::HudWindow,
            Some(NSVisualEffectState::Active),
            Some(14.0),
        )
        .is_ok()
        {
            return "vibrancy";
        }
    }

    // Linux: системного размытия нет, окно просто полупрозрачное.
    "none"
}

// ---------- Вход ----------

struct Auth {
    http: reqwest::Client,
    endpoints: Endpoints,
    pending: Mutex<Option<DeviceCode>>,
    cancel: AtomicBool,
    session: Mutex<Option<Session>>,
    /// Когда получен токен Minecraft: он живёт 24 часа.
    session_at: Mutex<Option<std::time::Instant>>,
    /// Офлайн-профиль (ник и UUID), если игрок выбрал игру без входа.
    offline: Mutex<Option<AccountInfo>>,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct LoginCode {
    user_code: String,
    verification_uri: String,
    expires_in: u64,
}

/// Файл с refresh-токеном: папка данных лаунчера, только для текущего пользователя.
fn token_file(app: &AppHandle) -> Option<PathBuf> {
    app.path().app_data_dir().ok().map(|d| d.join("account.json"))
}

fn save_refresh_token(app: &AppHandle, token: &str) {
    let Some(path) = token_file(app) else { return };
    if let Some(dir) = path.parent() {
        let _ = std::fs::create_dir_all(dir);
    }
    let body = serde_json::json!({ "refresh_token": token }).to_string();
    if std::fs::write(&path, body).is_ok() {
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let _ = std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o600));
        }
    }
}

fn load_refresh_token(app: &AppHandle) -> Option<String> {
    let text = std::fs::read_to_string(token_file(app)?).ok()?;
    let v: serde_json::Value = serde_json::from_str(&text).ok()?;
    v.get("refresh_token")?.as_str().map(str::to_owned)
}

fn delete_refresh_token(app: &AppHandle) {
    if let Some(path) = token_file(app) {
        let _ = std::fs::remove_file(path);
    }
}

/// Обычный вход: окно со страницей Microsoft. Игрок вводит почту и пароль
/// на сайте Microsoft; лаунчер ловит только возврат с одноразовым кодом.
/// Окно закрыли: вход отменён.
#[tauri::command]
async fn auth_window_login(app: AppHandle, auth: State<'_, Auth>) -> Result<AccountInfo, AuthError> {
    let id = client_id()?;
    // Окно уже открыто: просто показываем его.
    if let Some(w) = app.get_webview_window(LOGIN_WINDOW) {
        let _ = w.set_focus();
        return Err(AuthError::Cancelled);
    }
    let pkce = auth::Pkce::new();
    let url: tauri::Url = auth::authorize_url(&auth.endpoints, id, &pkce).parse().map_err(|_| AuthError::Http(0))?;

    let (tx, mut rx) = tokio::sync::mpsc::unbounded_channel::<Option<String>>();
    let (tx_nav, tx_load) = (tx.clone(), tx.clone());
    let window = tauri::WebviewWindowBuilder::new(&app, LOGIN_WINDOW, tauri::WebviewUrl::External(url))
        .title(lang::tr("Вход в аккаунт Microsoft", "Sign in to Microsoft"))
        .inner_size(480.0, 640.0)
        .min_inner_size(380.0, 480.0)
        .center()
        // Страница Microsoft не получает доступа к командам лаунчера
        // (права в capabilities выданы только окну main).
        .on_navigation(move |u| {
            if auth::is_redirect(u.as_str()) {
                let _ = tx_nav.send(Some(u.to_string()));
                return false;
            }
            u.scheme() == "https"
        })
        .on_page_load(move |_, p| {
            if auth::is_redirect(p.url().as_str()) {
                let _ = tx_load.send(Some(p.url().to_string()));
            }
        })
        .build()
        .map_err(|_| AuthError::Http(0))?;
    window.on_window_event(move |e| {
        if let tauri::WindowEvent::Destroyed = e {
            let _ = tx.send(None);
        }
    });

    let back = rx.recv().await.flatten();
    let _ = window.destroy();
    let back = back.ok_or(AuthError::Cancelled)?;
    let code = auth::code_from_redirect(&back, &pkce)?;
    let tokens = auth::exchange_code(&auth.http, &auth.endpoints, id, &code, &pkce).await?;
    let session = auth::minecraft_login(&auth.http, &auth.endpoints, &tokens.access_token).await?;
    if let Some(rt) = &tokens.refresh_token {
        save_refresh_token(&app, rt);
    }
    let info = AccountInfo::from(&session);
    set_session(&auth, session);
    Ok(info)
}

const LOGIN_WINDOW: &str = "ms-login";

/// Запасной вход по коду: получить код, который игрок введёт на странице Microsoft.
#[tauri::command]
async fn auth_start(auth: State<'_, Auth>) -> Result<LoginCode, AuthError> {
    let id = client_id()?;
    let code = auth::request_device_code(&auth.http, &auth.endpoints, id).await?;
    let out = LoginCode {
        user_code: code.user_code.clone(),
        verification_uri: code.verification_uri.clone(),
        expires_in: code.expires_in,
    };
    auth.cancel.store(false, Ordering::Relaxed);
    *auth.pending.lock().unwrap() = Some(code);
    Ok(out)
}

/// Открыть страницу входа Microsoft в браузере. Открывается только адрес,
/// который прислал сам Microsoft, а не любой адрес из интерфейса.
#[tauri::command]
fn auth_open_page(app: AppHandle, auth: State<'_, Auth>) -> Result<(), String> {
    let uri = auth.pending.lock().unwrap().as_ref().map(|c| c.verification_uri.clone());
    let uri = uri.ok_or(lang::tr("Сначала начните вход", "Start signing in first"))?;
    if !uri.starts_with("https://") {
        return Err(lang::tr("Неожиданный адрес страницы входа", "Unexpected sign-in page address").into());
    }
    app.opener().open_url(uri, None::<&str>).map_err(|e| e.to_string())
}

/// Шаг 2: дождаться ввода кода и пройти всю цепочку до профиля Minecraft.
#[tauri::command]
async fn auth_wait(app: AppHandle, auth: State<'_, Auth>) -> Result<AccountInfo, AuthError> {
    let id = client_id()?;
    let code = auth.pending.lock().unwrap().take().ok_or(AuthError::Cancelled)?;
    let tokens = auth::poll_for_token(&auth.http, &auth.endpoints, id, &code, &auth.cancel).await?;
    let session = auth::minecraft_login(&auth.http, &auth.endpoints, &tokens.access_token).await?;
    if let Some(rt) = &tokens.refresh_token {
        save_refresh_token(&app, rt);
    }
    let info = AccountInfo::from(&session);
    set_session(&auth, session);
    Ok(info)
}

#[tauri::command]
fn auth_cancel(app: AppHandle, auth: State<'_, Auth>) {
    if let Some(w) = app.get_webview_window(LOGIN_WINDOW) {
        let _ = w.destroy();
    }
    auth.cancel.store(true, Ordering::Relaxed);
    auth.pending.lock().unwrap().take();
}

/// Вход по сохранённому refresh-токену. Нет токена: Ok(None).
async fn login_with_saved_token(app: &AppHandle, auth: &Auth) -> Result<Option<Session>, AuthError> {
    let Some(rt) = load_refresh_token(app) else { return Ok(None) };
    let id = client_id()?;
    let tokens = match auth::refresh(&auth.http, &auth.endpoints, id, &rt).await {
        Ok(t) => t,
        Err(AuthError::RefreshFailed) => {
            delete_refresh_token(app);
            return Err(AuthError::RefreshFailed);
        }
        Err(e) => return Err(e),
    };
    let session = auth::minecraft_login(&auth.http, &auth.endpoints, &tokens.access_token).await?;
    if let Some(new_rt) = &tokens.refresh_token {
        save_refresh_token(app, new_rt);
    }
    set_session(auth, session.clone());
    Ok(Some(session))
}

fn set_session(auth: &Auth, session: Session) {
    *auth.session.lock().unwrap() = Some(session);
    *auth.session_at.lock().unwrap() = Some(std::time::Instant::now());
}

/// При запуске: войти по сохранённому refresh-токену, если он есть.
#[tauri::command]
async fn auth_restore(app: AppHandle, auth: State<'_, Auth>) -> Result<Option<AccountInfo>, AuthError> {
    Ok(login_with_saved_token(&app, &auth).await?.as_ref().map(AccountInfo::from))
}

#[tauri::command]
fn auth_logout(app: AppHandle, auth: State<'_, Auth>) {
    delete_refresh_token(&app);
    *auth.session.lock().unwrap() = None;
    *auth.session_at.lock().unwrap() = None;
    // Без аккаунта с игрой офлайн-режим тоже выключается.
    *auth.offline.lock().unwrap() = None;
}

/// Офлайн-режим доступен, пока в лаунчер добавлен аккаунт Microsoft с игрой.
/// Refresh-токен сохраняется только после того, как Mojang подтвердил профиль
/// Minecraft, поэтому его наличие и есть подтверждение. Работает и без интернета.
fn licensed(app: &AppHandle) -> bool {
    load_refresh_token(app).is_some()
}

#[tauri::command]
fn offline_available(app: AppHandle) -> bool {
    licensed(&app)
}

#[tauri::command]
fn offline_login(app: AppHandle, auth: State<'_, Auth>, name: String) -> Result<AccountInfo, String> {
    if !licensed(&app) {
        return Err(lang::tr("Офлайн-режим доступен после входа в аккаунт Microsoft, на котором куплен Minecraft.", "Offline mode is available after you sign in to a Microsoft account that owns Minecraft.").into());
    }
    let name = name.trim().to_string();
    offline::validate_name(&name)?;
    let info = AccountInfo { uuid: offline::offline_uuid(&name), name, skin_url: None };
    *auth.offline.lock().unwrap() = Some(info.clone());
    Ok(info)
}

#[tauri::command]
fn offline_logout(auth: State<'_, Auth>) {
    *auth.offline.lock().unwrap() = None;
}

// ---------- Игра ----------

/// Идёт ли сейчас подготовка или сама игра: второй раз не запускаем.
struct Running(AtomicBool);

/// Снимает флаг «игра идёт», если подготовка оборвалась ошибкой.
struct RunGuard<'a>(&'a AtomicBool, bool);

impl Drop for RunGuard<'_> {
    fn drop(&mut self) {
        if !self.1 {
            self.0.store(false, Ordering::SeqCst);
        }
    }
}

fn data_dir(app: &AppHandle) -> Result<PathBuf, String> {
    app.path().app_data_dir().map_err(|_| lang::tr("Нет папки данных", "No app data folder").into())
}

/// Папка сборки: только простые символы, чтобы имя не вывело за пределы папки лаунчера.
fn instance_dir(app: &AppHandle, instance: &str) -> Result<PathBuf, String> {
    let ok = !instance.is_empty()
        && instance.len() <= 64
        && instance.chars().all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_');
    if !ok {
        return Err(lang::tr("Странное имя сборки.", "Unexpected instance name.").into());
    }
    Ok(data_dir(app)?.join("instances").join(instance))
}

/// Кто играет: офлайн-профиль, если он выбран, иначе аккаунт Microsoft
/// со свежим токеном (токен Minecraft живёт сутки, обновляем раз в час).
async fn current_player(app: &AppHandle, auth: &Auth) -> Result<game::Player, String> {
    if let Some(p) = auth.offline.lock().unwrap().clone() {
        return Ok(game::Player { name: p.name, uuid: p.uuid, token: "0".into(), online: false });
    }
    let fresh = auth.session_at.lock().unwrap().is_some_and(|t| t.elapsed().as_secs() < 3600);
    let session = match auth.session.lock().unwrap().clone() {
        Some(s) if fresh => Some(s),
        _ => None,
    };
    let session = match session {
        Some(s) => s,
        None => login_with_saved_token(app, auth).await.map_err(|e| e.to_string())?.ok_or_else(|| {
            lang::tr("Сначала войдите в аккаунт Microsoft.", "Sign in to your Microsoft account first.")
        })?,
    };
    Ok(game::Player { name: session.name, uuid: session.uuid, token: session.access_token, online: true })
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Launched {
    version_id: String,
    java: u32,
}

/// Готовит и запускает игру: Java, сама игра, загрузчик модов, библиотеки,
/// ресурсы. Ход приходит событиями "java-progress" и "game-progress",
/// конец игры событием "game-exit" (код выхода).
#[tauri::command]
async fn game_launch(
    app: AppHandle,
    auth: State<'_, Auth>,
    running: State<'_, Running>,
    instance: String,
    version: String,
    loader: game::Loader,
) -> Result<Launched, String> {
    if running.0.swap(true, Ordering::SeqCst) {
        return Err(lang::tr("Игра уже запущена.", "The game is already running.").into());
    }
    let mut guard = RunGuard(&running.0, false);

    if !game::safe_id(&version) {
        return Err(lang::tr("Странная версия игры.", "Unexpected game version.").into());
    }
    let game_dir = instance_dir(&app, &instance)?;
    let data = data_dir(&app)?;
    let root = data.join("minecraft");
    let player = current_player(&app, &auth).await?;

    let http = reqwest::Client::builder()
        .user_agent(concat!("AngelLauncher/", env!("CARGO_PKG_VERSION")))
        .connect_timeout(std::time::Duration::from_secs(20))
        .timeout(std::time::Duration::from_secs(10 * 60))
        .build()
        .map_err(|e| e.to_string())?;
    let urls = game::Urls::default();
    let stage_app = app.clone();
    let on = move |s: game::Stage| {
        let _ = stage_app.emit("game-progress", s);
    };

    // 1. Java для этой версии (без интернета: та, что уже скачана).
    on(game::Stage::plain("java"));
    let need = match java::required(&http, &urls.manifest, &version).await {
        Ok(n) => n,
        Err(e) => game::local_java_need(&root, &version).ok_or(e)?,
    };
    let java_app = app.clone();
    let java = java::ensure(&http, java::RUNTIMES, &data.join("runtimes"), &need, move |p| {
        let _ = java_app.emit("java-progress", p);
    })
    .await?;
    let java_path = PathBuf::from(&java.path);

    // 2. Игра и загрузчик модов.
    let id = game::install(&http, &urls, &root, &version, loader, &java_path, &on).await?;

    // 3. Библиотеки, ресурсы и команда запуска.
    let memory_mb = if loader == game::Loader::Vanilla { 2048 } else { 4096 };
    let setup = game::Setup { root: &root, game_dir: &game_dir, urls: &urls, player: &player, memory_mb };
    let plan = game::plan(&setup, &id)?;
    game::fetch(&http, &setup, &plan, &on).await?;
    std::fs::create_dir_all(game_dir.join("mods")).map_err(|e| e.to_string())?;

    // 4. Запуск. Вывод игры пишется в logs/angel-launch.log в папке сборки.
    on(game::Stage::plain("start"));
    let logs = game_dir.join("logs");
    std::fs::create_dir_all(&logs).map_err(|e| e.to_string())?;
    let log = std::fs::File::create(logs.join("angel-launch.log")).map_err(|e| e.to_string())?;
    let mut cmd = std::process::Command::new(&java_path);
    let long = plan.args.iter().map(|a| a.len() + 3).sum::<usize>() > 8000;
    if long && java.major >= 9 {
        let file = game_dir.join(".angel-args.txt");
        std::fs::write(&file, game::argfile_text(&plan.args)).map_err(|e| e.to_string())?;
        cmd.arg(format!("@{}", file.display()));
    } else {
        cmd.args(&plan.args);
    }
    cmd.current_dir(&game_dir)
        .stdin(std::process::Stdio::null())
        .stdout(log.try_clone().map_err(|e| e.to_string())?)
        .stderr(log);
    game::hide_console(&mut cmd);
    let mut child = cmd
        .spawn()
        .map_err(|e| trf!("Не удалось запустить Java: {}", "Could not start Java: {}", e))?;

    // Игра пошла: флаг снимется, когда она закроется.
    guard.1 = true;
    let exit_app = app.clone();
    std::thread::spawn(move || {
        let code = child.wait().ok().and_then(|s| s.code());
        exit_app.state::<Running>().0.store(false, Ordering::SeqCst);
        let _ = exit_app.emit("game-exit", code);
    });

    Ok(Launched { version_id: id, java: java.major })
}

/// Моды сборки: .jar-файлы в папке mods (у модов с Modrinth есть название).
#[tauri::command]
fn instance_mods(app: AppHandle, instance: String) -> Result<Vec<modrinth::ModFile>, String> {
    Ok(modrinth::list(&instance_dir(&app, &instance)?.join("mods")))
}

/// Удаляет папку сборки: миры, моды, настройки. Пока идёт игра, не удаляем.
#[tauri::command]
fn instance_delete(app: AppHandle, running: State<'_, Running>, instance: String) -> Result<(), String> {
    if running.0.load(Ordering::SeqCst) {
        return Err(lang::tr("Сначала закройте игру.", "Close the game first.").into());
    }
    let dir = instance_dir(&app, &instance)?;
    if dir.exists() {
        std::fs::remove_dir_all(&dir).map_err(|e| {
            trf!("Не удалось удалить папку сборки: {}", "Could not delete the instance folder: {}", e)
        })?;
    }
    Ok(())
}

#[tauri::command]
fn instance_remove_mod(app: AppHandle, instance: String, file: String) -> Result<(), String> {
    modrinth::remove(&instance_dir(&app, &instance)?.join("mods"), &file)
}

fn modrinth_http() -> Result<reqwest::Client, String> {
    reqwest::Client::builder()
        .user_agent(concat!("AngelLauncher/", env!("CARGO_PKG_VERSION"), " (open-source Minecraft launcher)"))
        .connect_timeout(std::time::Duration::from_secs(20))
        .timeout(std::time::Duration::from_secs(5 * 60))
        .build()
        .map_err(|e| e.to_string())
}

/// Поиск модов на Modrinth под версию игры и загрузчик сборки.
#[tauri::command]
async fn mods_search(
    app: AppHandle,
    instance: String,
    query: String,
    version: String,
    loader: game::Loader,
    offset: u32,
) -> Result<modrinth::Found, String> {
    if !game::safe_id(&version) || query.chars().count() > 100 {
        return Err(lang::tr("Слишком длинный запрос.", "The search is too long.").into());
    }
    let mods = instance_dir(&app, &instance)?.join("mods");
    modrinth::search(&modrinth_http()?, modrinth::API, &mods, &query, &version, loader, offset).await
}

/// Ставит мод с Modrinth (и его обязательные зависимости) в папку mods сборки.
#[tauri::command]
async fn mods_install(
    app: AppHandle,
    instance: String,
    project: String,
    version: String,
    loader: game::Loader,
) -> Result<Vec<String>, String> {
    if !game::safe_id(&version) {
        return Err(lang::tr("Странная версия игры.", "Unexpected game version.").into());
    }
    let mods = instance_dir(&app, &instance)?.join("mods");
    modrinth::install(&modrinth_http()?, modrinth::API, &mods, &project, &version, loader).await
}

/// Открывает папку сборки (или папку mods) в проводнике.
#[tauri::command]
fn instance_open_folder(app: AppHandle, instance: String, mods: bool) -> Result<(), String> {
    let mut dir = instance_dir(&app, &instance)?;
    if mods {
        dir = dir.join("mods");
    }
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    app.opener().open_path(dir.display().to_string(), None::<&str>).map_err(|e| e.to_string())
}

// ---------- Ангел-строитель ----------

/// Какой ИИ строит. У каждого свой ключ.
#[derive(Debug, Clone, Copy, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum Provider {
    Claude,
    Gemini,
}

impl Provider {
    fn name(self) -> &'static str {
        match self {
            Provider::Claude => "Claude",
            Provider::Gemini => "Gemini",
        }
    }
}

/// Ключи хранятся в папке данных лаунчера, только для текущего
/// пользователя, и никогда не отдаются обратно в интерфейс.
fn key_file(app: &AppHandle, provider: Provider) -> Option<PathBuf> {
    let file = match provider {
        Provider::Claude => "claude_key.json",
        Provider::Gemini => "gemini_key.json",
    };
    app.path().app_data_dir().ok().map(|d| d.join(file))
}

fn load_key(app: &AppHandle, provider: Provider) -> Option<String> {
    let text = std::fs::read_to_string(key_file(app, provider)?).ok()?;
    let v: serde_json::Value = serde_json::from_str(&text).ok()?;
    v.get("api_key")?.as_str().map(str::to_owned)
}

fn check_key(provider: Provider, key: &str) -> Result<(), String> {
    let plain = key.len() >= 20 && key.len() <= 300 && key.chars().all(|c| c.is_ascii_alphanumeric() || "-_.".contains(c));
    match provider {
        Provider::Claude if plain && key.starts_with("sk-ant-") => Ok(()),
        Provider::Claude => Err(lang::tr("Это не похоже на ключ Claude API: он начинается с sk-ant-.", "This does not look like a Claude API key: it starts with sk-ant-.").into()),
        Provider::Gemini if plain => Ok(()),
        Provider::Gemini => Err(lang::tr("Это не похоже на ключ Gemini API: скопируйте его целиком из Google AI Studio.", "This does not look like a Gemini API key: copy the whole key from Google AI Studio.").into()),
    }
}

#[derive(Serialize)]
struct KeyState {
    claude: bool,
    gemini: bool,
}

#[tauri::command]
fn builder_keys(app: AppHandle) -> KeyState {
    KeyState {
        claude: load_key(&app, Provider::Claude).is_some(),
        gemini: load_key(&app, Provider::Gemini).is_some(),
    }
}

#[tauri::command]
fn builder_set_key(app: AppHandle, provider: Provider, key: String) -> Result<(), String> {
    let key = key.trim();
    check_key(provider, key)?;
    let path = key_file(&app, provider).ok_or(lang::tr("Нет папки данных", "No app data folder"))?;
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    }
    std::fs::write(&path, serde_json::json!({ "api_key": key }).to_string()).map_err(|e| e.to_string())?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o600));
    }
    Ok(())
}

#[tauri::command]
fn builder_clear_key(app: AppHandle, provider: Provider) {
    if let Some(p) = key_file(&app, provider) {
        let _ = std::fs::remove_file(p);
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct BuildResult {
    title: String,
    summary: String,
    commands: Vec<String>,
    blocks: i64,
    skipped: usize,
}

/// Миры сборки, в которые можно положить постройку.
#[tauri::command]
fn builder_worlds(app: AppHandle, instance: String) -> Result<Vec<datapack::World>, String> {
    Ok(datapack::worlds(&instance_dir(&app, &instance)?))
}

/// Кладёт постройку в мир датапаком и возвращает одну команду для чата.
#[tauri::command]
fn builder_to_world(
    app: AppHandle,
    instance: String,
    world: String,
    title: String,
    commands: Vec<String>,
) -> Result<String, String> {
    let game = instance_dir(&app, &instance)?;
    let dir = datapack::world_dir(&game, &world)
        .ok_or_else(|| lang::tr("Мир не найден. Нажмите «Обновить» и выберите его снова.", "World not found. Press “Refresh” and choose it again."))?;
    datapack::add_build(&dir, &title, &commands)
        .map_err(|e| trf!("Не удалось записать постройку в мир: {}", "Could not write the build into the world: {}", e))
}

#[tauri::command]
async fn builder_generate(
    app: AppHandle,
    provider: Provider,
    request: String,
    size: builder::Size,
    x: i32,
    y: i32,
    z: i32,
) -> Result<BuildResult, String> {
    let request = request.trim();
    if request.is_empty() {
        return Err(lang::tr("Опишите, что построить.", "Describe what to build.").into());
    }
    if request.chars().count() > 2000 {
        return Err(lang::tr("Описание слишком длинное: до 2000 символов.", "The description is too long: 2000 characters at most.").into());
    }
    let key = load_key(&app, provider).ok_or_else(|| trf!("Сначала добавьте ключ {} API.", "Add a {} API key first.", provider.name()))?;

    if x.abs() > 29_999_000 || z.abs() > 29_999_000 || !(-64..=319).contains(&y) {
        return Err(lang::tr("Координаты вне мира. Посмотрите их в игре на экране F3.", "The coordinates are outside the world. Check them in the game on the F3 screen.").into());
    }

    let progress_app = app.clone();
    let progress = move |chars: usize| {
        let _ = progress_app.emit("builder-progress", chars);
    };
    let plan = match provider {
        Provider::Claude => builder::generate(&key, request, size, progress).await?,
        Provider::Gemini => {
            let http = reqwest::Client::builder()
                .connect_timeout(std::time::Duration::from_secs(20))
                .timeout(std::time::Duration::from_secs(15 * 60))
                .build()
                .map_err(|e| e.to_string())?;
            gemini::generate(&http, gemini::API_BASE, &key, request, size, progress).await?
        }
    };

    let (commands, stats) = builder::to_commands(&plan, size, builder::Pos { x, y, z });
    if stats.commands == 0 {
        return Err(trf!("{} не прислал ни одного подходящего блока. Попробуйте описать иначе.", "{} sent no usable blocks. Try describing it differently.", provider.name()));
    }
    if stats.commands > builder::MAX_COMMANDS {
        return Err(trf!(
            "Получилось больше {} команд, вручную их не вставить. Выберите размер поменьше или упростите описание.",
            "That is more than {} commands, too many to paste by hand. Choose a smaller size or simplify the description.",
            builder::MAX_COMMANDS
        ));
    }

    Ok(BuildResult {
        title: plan.title,
        summary: plan.summary,
        commands,
        blocks: stats.blocks,
        skipped: stats.skipped,
    })
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let http = reqwest::Client::builder()
        .user_agent(concat!("AngelLauncher/", env!("CARGO_PKG_VERSION")))
        .timeout(std::time::Duration::from_secs(30))
        .build()
        .expect("HTTP-клиент");

    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .manage(Glass(Mutex::new("none")))
        .manage(Auth {
            http,
            endpoints: Endpoints::default(),
            pending: Mutex::new(None),
            cancel: AtomicBool::new(false),
            session: Mutex::new(None),
            session_at: Mutex::new(None),
            offline: Mutex::new(None),
        })
        .manage(Running(AtomicBool::new(false)))
        .setup(|app| {
            if let Some(window) = app.get_webview_window("main") {
                let mode = apply_glass(&window);
                *app.state::<Glass>().0.lock().unwrap() = mode;
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            glass_mode,
            glass_theme,
            auth_window_login,
            auth_start,
            auth_open_page,
            auth_wait,
            auth_cancel,
            auth_restore,
            auth_logout,
            offline_available,
            offline_login,
            offline_logout,
            set_language,
            java_ensure,
            game_launch,
            instance_mods,
            instance_remove_mod,
            instance_delete,
            builder_worlds,
            builder_to_world,
            mods_search,
            mods_install,
            instance_open_folder,
            builder_keys,
            builder_set_key,
            builder_clear_key,
            builder_generate
        ])
        .run(tauri::generate_context!())
        .expect("не удалось запустить Angel Launcher");
}
