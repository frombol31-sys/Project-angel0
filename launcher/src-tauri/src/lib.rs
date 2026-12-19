// Здесь будет вся «тяжёлая» логика лаунчера: скачивание версий,
// проверка хешей, вход через Microsoft и запуск Java.
// Пока только открываем окно.

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("не удалось запустить Angel Launcher");
}
