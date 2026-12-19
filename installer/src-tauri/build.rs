// Вкладываем лаунчер в установщик.
// Путь к собранному "angel-launcher.exe" передаётся в ANGEL_LAUNCHER_EXE.
// Без неё получается тестовая сборка: окно работает, но устанавливать нечего.
use std::{env, fs, path::PathBuf};

fn main() {
    println!("cargo:rerun-if-env-changed=ANGEL_LAUNCHER_EXE");
    let out = PathBuf::from(env::var("OUT_DIR").unwrap()).join("payload.bin");
    match env::var("ANGEL_LAUNCHER_EXE") {
        Ok(path) if !path.is_empty() => {
            println!("cargo:rerun-if-changed={path}");
            fs::copy(&path, &out).unwrap_or_else(|e| panic!("не найден лаунчер {path}: {e}"));
        }
        _ => fs::write(&out, b"").unwrap(),
    }
    tauri_build::build()
}
