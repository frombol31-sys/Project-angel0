// Установщик Angel Launcher.
//
// Внутри этого файла лежит сам лаунчер (вкладывается при сборке, см. build.rs).
// Установка идёт в папку пользователя, права администратора не нужны:
//   %LOCALAPPDATA%\Programs\Angel Launcher\
//     Angel Launcher.exe   сам лаунчер
//     uninstall.exe        копия установщика, запускается с --uninstall
// Плюс ярлыки (меню «Пуск», по желанию рабочий стол) и запись
// в «Приложениях» Windows, чтобы лаунчер удалялся как обычная программа.

// На других системах часть кода не используется: установщик только для Windows.
#![cfg_attr(not(windows), allow(dead_code))]

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Emitter, Manager, State};

/// Лаунчер, вложенный при сборке. Пустой в тестовой сборке без лаунчера.
static PAYLOAD: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/payload.bin"));

const APP_NAME: &str = "Angel Launcher";
const EXE_NAME: &str = "Angel Launcher.exe";
const PUBLISHER: &str = "Angel Launcher";
/// Папка данных лаунчера (identifier из его tauri.conf.json).
const LAUNCHER_ID: &str = "io.github.angel-launcher";
#[allow(dead_code)]
const UNINSTALL_KEY: &str = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\AngelLauncher";

struct Mode(&'static str);

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Info {
    mode: &'static str,
    version: &'static str,
    install_dir: String,
    installed: bool,
    has_payload: bool,
    supported: bool,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct InstallOptions {
    desktop_shortcut: bool,
}

#[derive(Clone, Serialize)]
struct Progress {
    percent: u8,
    text: &'static str,
}

fn progress(app: &AppHandle, percent: u8, text: &'static str) {
    let _ = app.emit("progress", Progress { percent, text });
}

// ---------- Пути ----------

#[cfg(windows)]
mod paths {
    use std::path::PathBuf;

    pub fn install_dir() -> PathBuf {
        dirs::data_local_dir()
            .unwrap_or_else(|| PathBuf::from(r"C:\"))
            .join("Programs")
            .join(super::APP_NAME)
    }
    pub fn start_menu_link() -> Option<PathBuf> {
        Some(
            dirs::data_dir()?
                .join(r"Microsoft\Windows\Start Menu\Programs")
                .join(format!("{}.lnk", super::APP_NAME)),
        )
    }
    pub fn desktop_link() -> Option<PathBuf> {
        Some(dirs::desktop_dir()?.join(format!("{}.lnk", super::APP_NAME)))
    }
    /// Сборки, миры, настройки и вход (Roaming) и кэш WebView (Local).
    pub fn data_dirs() -> Vec<PathBuf> {
        [dirs::data_dir(), dirs::data_local_dir()]
            .into_iter()
            .flatten()
            .map(|d| d.join(super::LAUNCHER_ID))
            .collect()
    }
}

#[cfg(not(windows))]
mod paths {
    use std::path::PathBuf;
    pub fn install_dir() -> PathBuf {
        PathBuf::from(r"C:\Users\Игрок\AppData\Local\Programs\Angel Launcher")
    }
}

// ---------- Команды ----------

#[tauri::command]
fn info(mode: State<Mode>) -> Info {
    let dir = paths::install_dir();
    Info {
        mode: mode.0,
        version: env!("CARGO_PKG_VERSION"),
        installed: dir.join(EXE_NAME).exists(),
        install_dir: dir.display().to_string(),
        has_payload: !PAYLOAD.is_empty(),
        supported: cfg!(windows),
    }
}

#[tauri::command]
async fn install(app: AppHandle, options: InstallOptions) -> Result<String, String> {
    if PAYLOAD.is_empty() {
        return Err(tr("Это тестовая сборка установщика: внутри нет лаунчера.", "This is a test build of the installer: there is no launcher inside.").into());
    }
    #[cfg(windows)]
    {
        windows_impl::install(&app, options.desktop_shortcut)
    }
    #[cfg(not(windows))]
    {
        let _ = (&app, options.desktop_shortcut);
        Err(tr("Установщик работает только на Windows.", "The installer works only on Windows.").into())
    }
}

#[tauri::command]
async fn uninstall(app: AppHandle, remove_data: bool) -> Result<(), String> {
    #[cfg(windows)]
    {
        windows_impl::uninstall(&app, remove_data)
    }
    #[cfg(not(windows))]
    {
        let _ = (&app, remove_data);
        Err(tr("Установщик работает только на Windows.", "The installer works only on Windows.").into())
    }
}

/// Запустить установленный лаунчер и закрыть установщик.
#[tauri::command]
fn launch(app: AppHandle) -> Result<(), String> {
    let exe = paths::install_dir().join(EXE_NAME);
    std::process::Command::new(&exe)
        .current_dir(paths::install_dir())
        .spawn()
        .map_err(|e| if en() { format!("Could not start the launcher: {e}") } else { format!("Не удалось запустить лаунчер: {e}") })?;
    app.exit(0);
    Ok(())
}

/// Закрыть программу. После удаления заодно стираем папку с uninstall.exe.
#[tauri::command]
fn finish(app: AppHandle, mode: State<Mode>) {
    #[cfg(windows)]
    if mode.0 == "uninstall" {
        windows_impl::schedule_dir_removal();
    }
    let _ = mode;
    app.exit(0);
}

#[cfg(windows)]
mod windows_impl {
    use super::*;
    use std::fs;
    use std::os::windows::process::CommandExt;
    use std::path::Path;
    use winreg::enums::HKEY_CURRENT_USER;
    use winreg::RegKey;

    const CREATE_NO_WINDOW: u32 = 0x0800_0000;

    fn make_link(target: &Path, dir: &Path, link: &Path) -> Result<(), String> {
        let mut sl = mslnk::ShellLink::new(target).map_err(|e| e.to_string())?;
        sl.set_working_dir(Some(dir.display().to_string()));
        sl.set_icon_location(Some(target.display().to_string()));
        if let Some(parent) = link.parent() {
            let _ = fs::create_dir_all(parent);
        }
        sl.create_lnk(link).map_err(|e| e.to_string())
    }

    pub fn install(app: &AppHandle, desktop: bool) -> Result<String, String> {
        let dir = paths::install_dir();
        let exe = dir.join(EXE_NAME);

        progress(app, 10, tr("Создаём папку", "Creating the folder"));
        fs::create_dir_all(&dir).map_err(|e| if en() { format!("Could not create the folder: {e}") } else { format!("Не удалось создать папку: {e}") })?;

        progress(app, 30, tr("Копируем лаунчер", "Copying the launcher"));
        // Сначала во временный файл, потом подменяем: если лаунчер запущен,
        // старая версия не будет испорчена наполовину.
        let tmp = dir.join("Angel Launcher.exe.new");
        fs::write(&tmp, PAYLOAD).map_err(|e| if en() { format!("Could not write the files: {e}") } else { format!("Не удалось записать файлы: {e}") })?;
        if let Err(e) = fs::rename(&tmp, &exe) {
            let _ = fs::remove_file(&tmp);
            return Err(if e.kind() == std::io::ErrorKind::PermissionDenied {
                tr("Angel Launcher сейчас открыт. Закройте его и нажмите «Установить» ещё раз.", "Angel Launcher is open right now. Close it and click Install again.").into()
            } else {
                if en() { format!("Could not replace the launcher file: {e}") } else { format!("Не удалось заменить файл лаунчера: {e}") }
            });
        }

        progress(app, 55, tr("Добавляем программу удаления", "Adding the uninstaller"));
        let me = std::env::current_exe().map_err(|e| e.to_string())?;
        let uninstaller = dir.join("uninstall.exe");
        if me != uninstaller {
            fs::copy(&me, &uninstaller).map_err(|e| if en() { format!("Could not copy uninstall.exe: {e}") } else { format!("Не удалось скопировать uninstall.exe: {e}") })?;
        }

        progress(app, 70, tr("Создаём ярлыки", "Creating shortcuts"));
        if let Some(link) = paths::start_menu_link() {
            make_link(&exe, &dir, &link)?;
        }
        if let Some(link) = paths::desktop_link() {
            if desktop {
                make_link(&exe, &dir, &link)?;
            } else {
                let _ = fs::remove_file(link);
            }
        }

        progress(app, 85, tr("Регистрируем в Windows", "Registering with Windows"));
        let size_kb = (PAYLOAD.len() as u64 + fs::metadata(&uninstaller).map(|m| m.len()).unwrap_or(0)) / 1024;
        let (key, _) = RegKey::predef(HKEY_CURRENT_USER)
            .create_subkey(UNINSTALL_KEY)
            .map_err(|e| if en() { format!("Could not write to the registry: {e}") } else { format!("Не удалось записать в реестр: {e}") })?;
        let set = |name: &str, value: &str| key.set_value(name, &value);
        let quoted_uninst = format!("\"{}\" --uninstall", uninstaller.display());
        set("DisplayName", APP_NAME)
            .and_then(|_| set("DisplayVersion", env!("CARGO_PKG_VERSION")))
            .and_then(|_| set("Publisher", PUBLISHER))
            .and_then(|_| set("DisplayIcon", &exe.display().to_string()))
            .and_then(|_| set("InstallLocation", &dir.display().to_string()))
            .and_then(|_| set("UninstallString", &quoted_uninst))
            .and_then(|_| key.set_value("NoModify", &1u32))
            .and_then(|_| key.set_value("NoRepair", &1u32))
            .and_then(|_| key.set_value("EstimatedSize", &(size_kb as u32)))
            .map_err(|e| if en() { format!("Could not write to the registry: {e}") } else { format!("Не удалось записать в реестр: {e}") })?;

        progress(app, 100, tr("Готово", "Done"));
        Ok(exe.display().to_string())
    }

    pub fn uninstall(app: &AppHandle, remove_data: bool) -> Result<(), String> {
        let dir = paths::install_dir();

        progress(app, 20, tr("Удаляем лаунчер", "Removing the launcher"));
        let exe = dir.join(EXE_NAME);
        if exe.exists() {
            fs::remove_file(&exe).map_err(|e| {
                if e.kind() == std::io::ErrorKind::PermissionDenied {
                    tr("Angel Launcher сейчас открыт. Закройте его и попробуйте снова.", "Angel Launcher is open right now. Close it and try again.").to_string()
                } else {
                    if en() { format!("Could not remove the launcher: {e}") } else { format!("Не удалось удалить лаунчер: {e}") }
                }
            })?;
        }

        progress(app, 50, tr("Удаляем ярлыки", "Removing shortcuts"));
        for link in [paths::start_menu_link(), paths::desktop_link()].into_iter().flatten() {
            let _ = fs::remove_file(link);
        }

        progress(app, 70, tr("Убираем запись из Windows", "Removing the Windows entry"));
        let _ = RegKey::predef(HKEY_CURRENT_USER).delete_subkey_all(UNINSTALL_KEY);

        if remove_data {
            progress(app, 85, tr("Удаляем сборки и настройки", "Removing instances and settings"));
            for d in paths::data_dirs() {
                let _ = fs::remove_dir_all(d);
            }
        }

        progress(app, 100, tr("Готово", "Done"));
        Ok(())
    }

    /// uninstall.exe не может удалить сам себя, пока работает.
    /// Просим cmd подождать пару секунд и удалить папку уже после выхода.
    pub fn schedule_dir_removal() {
        let dir = paths::install_dir();
        let cmd = format!("ping 127.0.0.1 -n 3 > nul & rmdir /s /q \"{}\"", dir.display());
        let _ = std::process::Command::new("cmd")
            .args(["/C", &cmd])
            .creation_flags(CREATE_NO_WINDOW)
            .spawn();
    }
}

#[allow(unused_variables)]
fn apply_glass(window: &tauri::WebviewWindow) -> bool {
    #[cfg(target_os = "windows")]
    {
        return window_vibrancy::apply_acrylic(window, Some((246, 242, 236, 90))).is_ok()
            || window_vibrancy::apply_blur(window, Some((246, 242, 236, 90))).is_ok();
    }
    #[allow(unreachable_code)]
    false
}

// ---------- Язык ----------
// Окно сообщает язык Windows; на нём показываются шаги и ошибки.
static ENGLISH: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

fn en() -> bool {
    ENGLISH.load(std::sync::atomic::Ordering::Relaxed)
}

fn tr(ru: &'static str, en_text: &'static str) -> &'static str {
    if en() { en_text } else { ru }
}

#[tauri::command]
fn set_language(lang: String) {
    ENGLISH.store(lang == "en", std::sync::atomic::Ordering::Relaxed);
}

#[tauri::command]
fn glass(state: State<GlassOn>) -> bool {
    state.0
}

struct GlassOn(bool);

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let mode = if std::env::args().any(|a| a == "--uninstall") { "uninstall" } else { "install" };

    tauri::Builder::default()
        .manage(Mode(mode))
        .setup(|app| {
            let on = app.get_webview_window("main").map(|w| apply_glass(&w)).unwrap_or(false);
            app.manage(GlassOn(on));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![info, install, uninstall, launch, finish, glass, set_language])
        .run(tauri::generate_context!())
        .expect("не удалось запустить установщик");
}
