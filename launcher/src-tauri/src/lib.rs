// Rust-часть лаунчера: окно, вход через Microsoft.
// Дальше сюда добавятся скачивание версий, проверка хешей и запуск Java.

mod auth;
mod offline;
mod builder;
mod gemini;
mod lang;
mod java;

use auth::{AccountInfo, AuthError, DeviceCode, Endpoints, Session};
use serde::{Deserialize, Serialize};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Mutex;
use tauri::{AppHandle, Emitter, Manager, State};
use tauri_plugin_opener::OpenerExt;

/// Client ID приложения в Microsoft Azure. Можно задать при сборке
/// переменной окружения ANGEL_MS_CLIENT_ID или вписать сюда.
const MS_CLIENT_ID: &str = match option_env!("ANGEL_MS_CLIENT_ID") {
    Some(id) => id,
    None => "",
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

#[allow(unused_variables)]
fn apply_glass(window: &tauri::WebviewWindow) -> &'static str {
    #[cfg(target_os = "windows")]
    {
        // Acrylic: Windows 10 1803+ и Windows 11. Если не вышло, обычное размытие.
        if window_vibrancy::apply_acrylic(window, Some((246, 242, 236, 90))).is_ok() {
            return "acrylic";
        }
        if window_vibrancy::apply_blur(window, Some((246, 242, 236, 90))).is_ok() {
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

/// Шаг 1: получить код, который игрок введёт на странице Microsoft.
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
    *auth.session.lock().unwrap() = Some(session);
    Ok(info)
}

#[tauri::command]
fn auth_cancel(auth: State<'_, Auth>) {
    auth.cancel.store(true, Ordering::Relaxed);
    auth.pending.lock().unwrap().take();
}

/// При запуске: войти по сохранённому refresh-токену, если он есть.
#[tauri::command]
async fn auth_restore(app: AppHandle, auth: State<'_, Auth>) -> Result<Option<AccountInfo>, AuthError> {
    let Some(rt) = load_refresh_token(&app) else { return Ok(None) };
    let id = client_id()?;
    let tokens = match auth::refresh(&auth.http, &auth.endpoints, id, &rt).await {
        Ok(t) => t,
        Err(AuthError::RefreshFailed) => {
            delete_refresh_token(&app);
            return Err(AuthError::RefreshFailed);
        }
        Err(e) => return Err(e),
    };
    let session = auth::minecraft_login(&auth.http, &auth.endpoints, &tokens.access_token).await?;
    if let Some(new_rt) = &tokens.refresh_token {
        save_refresh_token(&app, new_rt);
    }
    let info = AccountInfo::from(&session);
    *auth.session.lock().unwrap() = Some(session);
    Ok(Some(info))
}

#[tauri::command]
fn auth_logout(app: AppHandle, auth: State<'_, Auth>) {
    delete_refresh_token(&app);
    *auth.session.lock().unwrap() = None;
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
            offline: Mutex::new(None),
        })
        .setup(|app| {
            if let Some(window) = app.get_webview_window("main") {
                let mode = apply_glass(&window);
                *app.state::<Glass>().0.lock().unwrap() = mode;
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            glass_mode,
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
            builder_keys,
            builder_set_key,
            builder_clear_key,
            builder_generate
        ])
        .run(tauri::generate_context!())
        .expect("не удалось запустить Angel Launcher");
}
