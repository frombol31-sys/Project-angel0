// Здесь будет вся «тяжёлая» логика лаунчера: скачивание версий,
// проверка хешей, вход через Microsoft и запуск Java.
// Пока: окно и эффект полупрозрачности.

use std::sync::Mutex;
use tauri::{Manager, State};

/// Какой эффект стекла удалось включить: "acrylic", "blur", "vibrancy" или "none".
struct Glass(Mutex<&'static str>);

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

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(Glass(Mutex::new("none")))
        .setup(|app| {
            if let Some(window) = app.get_webview_window("main") {
                let mode = apply_glass(&window);
                *app.state::<Glass>().0.lock().unwrap() = mode;
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![glass_mode])
        .run(tauri::generate_context!())
        .expect("не удалось запустить Angel Launcher");
}
