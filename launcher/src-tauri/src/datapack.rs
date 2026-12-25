//! Постройка одной командой в чат.
//!
//! В чат игры влезает только 256 символов, а постройка — это сотни команд.
//! Поэтому лаунчер кладёт команды в мир файлом: датапак `angel_builds` с функцией
//! `angel:build_N`. В игре остаётся ввести одну команду `/function angel:build_N`.
//! Сам лаунчер в мир блоков не ставит: строит игра, когда игрок вводит команду.
//!
//! Проверено на серверах 1.16.5, 1.20.1, 1.21.4, 1.21.10 и 26.4.1.

use serde::Serialize;
use std::path::{Path, PathBuf};

pub const PACK: &str = "angel_builds";

/// Описание датапака. Старые версии читают только pack_format (и грузят пак
/// с предупреждением о версии), 1.20.2–1.21.8 читают supported_formats,
/// 1.21.9 и новее — min_format/max_format (минимум 15 для такого диапазона).
const PACK_MCMETA: &str = r#"{
  "pack": {
    "description": "Angel Launcher: постройки Ангела-строителя",
    "pack_format": 15,
    "supported_formats": [15, 999],
    "min_format": 15,
    "max_format": 999
  }
}
"#;

#[derive(Serialize, Debug, PartialEq)]
pub struct World {
    /// Имя папки мира в saves.
    pub folder: String,
    /// Когда в мир последний раз играли (секунды Unix), чтобы показать свежие сверху.
    pub played: u64,
}

/// Миры сборки: папки в saves, где есть level.dat. Сначала те, где играли недавно.
pub fn worlds(game_dir: &Path) -> Vec<World> {
    let Ok(dir) = std::fs::read_dir(game_dir.join("saves")) else {
        return Vec::new();
    };
    let mut out: Vec<World> = dir
        .flatten()
        .filter_map(|e| {
            let level = e.path().join("level.dat");
            let meta = std::fs::metadata(&level).ok()?;
            let played = meta
                .modified()
                .ok()
                .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
                .map_or(0, |d| d.as_secs());
            Some(World { folder: e.file_name().into_string().ok()?, played })
        })
        .collect();
    out.sort_by(|a, b| b.played.cmp(&a.played).then(a.folder.cmp(&b.folder)));
    out
}

/// Папка мира по имени, только прямо внутри saves и только настоящий мир.
pub fn world_dir(game_dir: &Path, folder: &str) -> Option<PathBuf> {
    let bad = folder.is_empty()
        || folder == "."
        || folder == ".."
        || folder.contains(['/', '\\', ':'])
        || folder.chars().any(char::is_control);
    if bad {
        return None;
    }
    let dir = game_dir.join("saves").join(folder);
    dir.join("level.dat").is_file().then_some(dir)
}

/// Пропускаем только команды строителя: /fill и /setblock в одну строку.
fn valid(cmd: &str) -> bool {
    (cmd.starts_with("/fill ") || cmd.starts_with("/setblock "))
        && !cmd.contains(['\n', '\r'])
        && cmd.len() <= 32_000
}

/// Кладёт постройку в мир и возвращает команду для чата, например `/function angel:build_3`.
pub fn add_build(world: &Path, title: &str, commands: &[String]) -> std::io::Result<String> {
    if commands.is_empty() || !commands.iter().all(|c| valid(c)) {
        return Err(std::io::Error::new(std::io::ErrorKind::InvalidInput, "bad commands"));
    }
    let root = world.join("datapacks").join(PACK);
    // Новые версии ищут функции в data/angel/function, до 1.21 — в data/angel/functions.
    let dirs = [root.join("data/angel/function"), root.join("data/angel/functions")];
    for d in &dirs {
        std::fs::create_dir_all(d)?;
    }
    std::fs::write(root.join("pack.mcmeta"), PACK_MCMETA)?;

    let n = next_number(&dirs[0]);
    let name = format!("build_{n}");
    let title: String = title.chars().filter(|c| !c.is_control()).take(80).collect();
    let mut text = format!("# Angel Launcher: {title}\n");
    for c in commands {
        text.push_str(c.trim_start_matches('/'));
        text.push('\n');
    }
    for d in &dirs {
        std::fs::write(d.join(format!("{name}.mcfunction")), &text)?;
    }
    Ok(format!("/function angel:{name}"))
}

/// Следующий свободный номер: старые постройки остаются, их можно вызвать снова.
fn next_number(dir: &Path) -> u32 {
    let max = std::fs::read_dir(dir)
        .into_iter()
        .flatten()
        .flatten()
        .filter_map(|e| {
            let name = e.file_name().into_string().ok()?;
            name.strip_prefix("build_")?.strip_suffix(".mcfunction")?.parse::<u32>().ok()
        })
        .max()
        .unwrap_or(0);
    max + 1
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tmp(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("angel-dp-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    fn make_world(game: &Path, folder: &str) {
        let w = game.join("saves").join(folder);
        std::fs::create_dir_all(&w).unwrap();
        std::fs::write(w.join("level.dat"), b"x").unwrap();
    }

    #[test]
    fn lists_only_real_worlds() {
        let g = tmp("list");
        make_world(&g, "Новый мир");
        make_world(&g, "Survival");
        std::fs::create_dir_all(g.join("saves/broken")).unwrap();
        let names: Vec<_> = worlds(&g).into_iter().map(|w| w.folder).collect();
        assert_eq!(names.len(), 2);
        assert!(names.contains(&"Новый мир".to_string()));
        assert!(worlds(&g.join("nothing")).is_empty());
    }

    #[test]
    fn world_dir_stays_inside_saves() {
        let g = tmp("dir");
        make_world(&g, "Мир");
        assert!(world_dir(&g, "Мир").is_some());
        for bad in ["", ".", "..", "../Мир", "a/b", "a\\b", "C:x", "нет такого"] {
            assert!(world_dir(&g, bad).is_none(), "{bad}");
        }
    }

    #[test]
    fn writes_pack_and_numbers_builds() {
        let g = tmp("add");
        make_world(&g, "w");
        let w = world_dir(&g, "w").unwrap();
        let cmds = vec!["/fill 1 64 1 5 68 5 minecraft:stone hollow".to_string(), "/setblock 3 69 3 minecraft:glowstone".to_string()];
        assert_eq!(add_build(&w, "Домик\nс окном", &cmds).unwrap(), "/function angel:build_1");
        assert_eq!(add_build(&w, "Ещё", &cmds).unwrap(), "/function angel:build_2");
        let f = std::fs::read_to_string(w.join("datapacks/angel_builds/data/angel/function/build_1.mcfunction")).unwrap();
        assert_eq!(f, "# Angel Launcher: Домикс окном\nfill 1 64 1 5 68 5 minecraft:stone hollow\nsetblock 3 69 3 minecraft:glowstone\n");
        assert!(w.join("datapacks/angel_builds/data/angel/functions/build_2.mcfunction").is_file());
        let meta: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(w.join("datapacks/angel_builds/pack.mcmeta")).unwrap()).unwrap();
        assert_eq!(meta["pack"]["min_format"], 15);
    }

    #[test]
    fn refuses_other_commands() {
        let g = tmp("bad");
        make_world(&g, "w");
        let w = world_dir(&g, "w").unwrap();
        for bad in ["/op Player", "/fill 1 1 1 2 2 2 minecraft:stone\nop Player", "fill 1 1 1 2 2 2 minecraft:stone"] {
            assert!(add_build(&w, "x", &[bad.to_string()]).is_err(), "{bad}");
        }
        assert!(add_build(&w, "x", &[]).is_err());
        assert!(!w.join("datapacks").exists());
    }

    /// Для проверки на сервере: ANGEL_WORLD=<папка мира> cargo test --lib real_world -- --ignored
    #[test]
    #[ignore]
    fn real_world() {
        let w = PathBuf::from(std::env::var("ANGEL_WORLD").unwrap());
        let cmds = vec![
            "/fill 5 0 5 13 5 13 minecraft:stone_bricks hollow".to_string(),
            "/fill 5 6 5 13 6 13 minecraft:oak_slab[type=bottom]".to_string(),
            "/setblock 9 1 5 minecraft:oak_door[facing=north,half=lower]".to_string(),
            "/setblock 9 2 5 minecraft:oak_door[facing=north,half=upper]".to_string(),
            "/setblock 9 4 9 minecraft:lantern[hanging=true]".to_string(),
        ];
        println!("{}", add_build(&w, "Тест", &cmds).unwrap());
    }
}
