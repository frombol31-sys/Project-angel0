//! Ангел-строитель: Claude придумывает постройку, лаунчер превращает её
//! в датапак с командами `fill` и `setblock`.
//!
//! Claude выдаёт не команды, а список операций (прямоугольник или один блок).
//! Лаунчер проверяет каждую: координаты в пределах размера, ID блока без лишних
//! символов. Поэтому в мир попадает только размещение блоков и никаких других команд.

use schemars::JsonSchema;
use serde::{Deserialize, Serialize};
use std::fmt::Write as _;
use std::path::{Path, PathBuf};

// ---------- Что возвращает Claude ----------

/// Постройка целиком.
#[derive(Debug, Deserialize, JsonSchema)]
pub struct BuildPlan {
    /// Short lowercase Latin identifier for the in-game command, letters, digits and _ only, e.g. eiffel_tower
    pub id: String,
    /// Name of the build in Russian, e.g. Эйфелева башня
    pub title: String,
    /// One or two sentences in Russian: what was built, its real-world size and what was simplified
    pub summary: String,
    /// Block operations in build order: large shapes first, details later. Later operations overwrite earlier ones.
    pub operations: Vec<Operation>,
}

/// Одна операция: заполнить прямоугольник или поставить блок.
#[derive(Debug, Deserialize, JsonSchema)]
pub struct Operation {
    /// fill: a box between from and to (inclusive). setblock: a single block at from (to is ignored).
    pub kind: OpKind,
    pub from: Pos,
    pub to: Pos,
    /// Block ID with optional states, e.g. minecraft:stone_bricks, minecraft:oak_stairs[facing=north], minecraft:air
    pub block: String,
    /// For fill: replace (solid box), hollow (walls with air inside), outline (walls, inside untouched). Use replace for setblock.
    pub mode: FillMode,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, JsonSchema)]
#[serde(rename_all = "lowercase")]
pub enum OpKind {
    Fill,
    Setblock,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, JsonSchema)]
#[serde(rename_all = "lowercase")]
pub enum FillMode {
    Replace,
    Hollow,
    Outline,
}

/// Координаты относительно игрока: x — восток, y — вверх, z — юг.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, JsonSchema)]
pub struct Pos {
    pub x: i32,
    pub y: i32,
    pub z: i32,
}

// ---------- Размеры ----------

#[derive(Debug, Clone, Copy, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Size {
    Small,
    Medium,
    Large,
}

impl Size {
    /// Сколько блоков от игрока по горизонтали можно занять (в каждую сторону).
    pub fn radius(self) -> i32 {
        match self {
            Size::Small => 16,
            Size::Medium => 40,
            Size::Large => 96,
        }
    }
    /// Сколько блоков вверх от ног игрока.
    pub fn height(self) -> i32 {
        match self {
            Size::Small => 32,
            Size::Medium => 96,
            Size::Large => 250,
        }
    }
}

/// Сколько блоков ниже ног игрока можно трогать (фундамент).
const DEPTH: i32 = 8;
/// Ограничение игры на одну команду `fill`.
const FILL_LIMIT: i64 = 32_768;
/// Игра выполняет за раз не больше 65 536 команд; оставляем запас.
const MAX_COMMANDS: usize = 60_000;

// ---------- Проверка и перевод в команды ----------

/// Безопасное имя функции: латиница, цифры и `_`.
pub fn clean_id(id: &str) -> String {
    let s: String = id
        .to_ascii_lowercase()
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || c == '_' { c } else { '_' })
        .collect();
    let s = s.trim_matches('_').chars().take(40).collect::<String>();
    if s.is_empty() { "build".into() } else { s }
}

/// ID блока: `minecraft:name` и, по желанию, состояния `[key=value,...]`.
/// Всё остальное (пробелы, кавычки, фигурные скобки с NBT) отклоняется,
/// чтобы в команду нельзя было подмешать что-то кроме блока.
pub fn valid_block(block: &str) -> bool {
    let word = |s: &str| !s.is_empty() && s.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '_');
    let (name, states) = match block.split_once('[') {
        Some((n, rest)) => match rest.strip_suffix(']') {
            Some(st) => (n, Some(st)),
            None => return false,
        },
        None => (block, None),
    };
    let Some(id) = name.strip_prefix("minecraft:") else { return false };
    if !word(id) {
        return false;
    }
    match states {
        None => true,
        Some(st) => st.split(',').all(|kv| matches!(kv.split_once('='), Some((k, v)) if word(k) && word(v))),
    }
}

#[derive(Debug, Default, Serialize)]
pub struct Stats {
    pub commands: usize,
    pub blocks: i64,
    pub skipped: usize,
}

fn in_bounds(p: Pos, size: Size) -> bool {
    p.x.abs() <= size.radius() && p.z.abs() <= size.radius() && (-DEPTH..=size.height()).contains(&p.y)
}

fn volume(a: Pos, b: Pos) -> i64 {
    ((a.x - b.x).abs() as i64 + 1) * ((a.y - b.y).abs() as i64 + 1) * ((a.z - b.z).abs() as i64 + 1)
}

fn norm(a: Pos, b: Pos) -> (Pos, Pos) {
    (
        Pos { x: a.x.min(b.x), y: a.y.min(b.y), z: a.z.min(b.z) },
        Pos { x: a.x.max(b.x), y: a.y.max(b.y), z: a.z.max(b.z) },
    )
}

/// Делит прямоугольник на части не больше FILL_LIMIT блоков.
fn split(lo: Pos, hi: Pos, out: &mut Vec<(Pos, Pos)>) {
    if volume(lo, hi) <= FILL_LIMIT {
        out.push((lo, hi));
        return;
    }
    // Режем по самой длинной стороне пополам.
    let (dx, dy, dz) = (hi.x - lo.x, hi.y - lo.y, hi.z - lo.z);
    let (a, b) = if dx >= dy && dx >= dz {
        let m = lo.x + dx / 2;
        ((lo, Pos { x: m, ..hi }), (Pos { x: m + 1, ..lo }, hi))
    } else if dy >= dz {
        let m = lo.y + dy / 2;
        ((lo, Pos { y: m, ..hi }), (Pos { y: m + 1, ..lo }, hi))
    } else {
        let m = lo.z + dz / 2;
        ((lo, Pos { z: m, ..hi }), (Pos { z: m + 1, ..lo }, hi))
    };
    split(a.0, a.1, out);
    split(b.0, b.1, out);
}

/// Шесть стенок прямоугольника (без повторов на рёбрах не заботимся: блоки те же).
fn faces(lo: Pos, hi: Pos) -> Vec<(Pos, Pos)> {
    vec![
        (lo, Pos { x: lo.x, ..hi }),
        (Pos { x: hi.x, ..lo }, hi),
        (lo, Pos { y: lo.y, ..hi }),
        (Pos { y: hi.y, ..lo }, hi),
        (lo, Pos { z: lo.z, ..hi }),
        (Pos { z: hi.z, ..lo }, hi),
    ]
}

fn fill_line(out: &mut String, lo: Pos, hi: Pos, block: &str, mode: &str) {
    let _ = writeln!(
        out,
        "fill ~{} ~{} ~{} ~{} ~{} ~{} {}{}",
        lo.x, lo.y, lo.z, hi.x, hi.y, hi.z, block, mode
    );
}

/// Переводит план в строки `.mcfunction`. Операции вне размера или с плохим
/// блоком пропускаются и считаются в `skipped`.
pub fn to_commands(plan: &BuildPlan, size: Size) -> (String, Stats) {
    let mut out = String::new();
    let mut st = Stats::default();

    for op in &plan.operations {
        if !valid_block(&op.block) || !in_bounds(op.from, size) {
            st.skipped += 1;
            continue;
        }
        if op.kind == OpKind::Setblock {
            let p = op.from;
            let _ = writeln!(out, "setblock ~{} ~{} ~{} {}", p.x, p.y, p.z, op.block);
            st.commands += 1;
            st.blocks += 1;
            continue;
        }
        if !in_bounds(op.to, size) {
            st.skipped += 1;
            continue;
        }
        let (lo, hi) = norm(op.from, op.to);
        st.blocks += volume(lo, hi);
        let mut parts = Vec::new();
        match op.mode {
            FillMode::Hollow | FillMode::Outline if volume(lo, hi) > FILL_LIMIT => {
                // Большую коробку с пустотой собираем из стенок,
                // а для hollow ещё и выдуваем внутренность воздухом.
                if op.mode == FillMode::Hollow && hi.x - lo.x >= 2 && hi.y - lo.y >= 2 && hi.z - lo.z >= 2 {
                    let (ilo, ihi) = (
                        Pos { x: lo.x + 1, y: lo.y + 1, z: lo.z + 1 },
                        Pos { x: hi.x - 1, y: hi.y - 1, z: hi.z - 1 },
                    );
                    let mut inner = Vec::new();
                    split(ilo, ihi, &mut inner);
                    for (a, b) in inner {
                        fill_line(&mut out, a, b, "minecraft:air", "");
                        st.commands += 1;
                    }
                }
                for (a, b) in faces(lo, hi) {
                    split(a, b, &mut parts);
                }
                for (a, b) in parts {
                    fill_line(&mut out, a, b, &op.block, "");
                    st.commands += 1;
                }
            }
            mode => {
                split(lo, hi, &mut parts);
                let suffix = match mode {
                    FillMode::Replace => "",
                    FillMode::Hollow => " hollow",
                    FillMode::Outline => " outline",
                };
                for (a, b) in parts {
                    fill_line(&mut out, a, b, &op.block, suffix);
                    st.commands += 1;
                }
            }
        }
        if st.commands > MAX_COMMANDS {
            break;
        }
    }
    (out, st)
}

// ---------- Датапак ----------

const PACK_DIR: &str = "angel_builds";

/// Пишет датапак в мир. Возвращает имя функции для команды `/function`.
///
/// Как работает в игре: `/function angel:build/<id>` ставит невидимый маркер
/// на место игрока и подгружает чанки вокруг; через 2 секунды постройка
/// ставится от маркера, затем маркер и подгрузка убираются.
pub fn write_datapack(world: &Path, id: &str, title: &str, commands: &str, size: Size) -> std::io::Result<String> {
    let pack = world.join("datapacks").join(PACK_DIR);
    std::fs::create_dir_all(&pack)?;
    let mcmeta = serde_json::json!({
        "pack": {
            "description": "Постройки Angel Launcher",
            "pack_format": 48,
            "supported_formats": { "min_inclusive": 15, "max_inclusive": 999 },
            "min_format": 15,
            "max_format": 999
        }
    });
    std::fs::write(pack.join("pack.mcmeta"), serde_json::to_string_pretty(&mcmeta).unwrap())?;

    let r = size.radius();
    let tag = format!("angel_{id}");
    let title_json = serde_json::to_string(&format!("Ангел: «{title}» построено")).unwrap();
    let start = format!(
        "# {title} — Angel Launcher\n\
         summon minecraft:marker ~ ~ ~ {{Tags:[\"{tag}\"]}}\n\
         forceload add ~-{r} ~-{r} ~{r} ~{r}\n\
         tellraw @s {{\"text\":\"Ангел: строю, подождите пару секунд…\",\"color\":\"gold\"}}\n\
         schedule function angel:build/{id}_run 2s\n"
    );
    let run = format!(
        "execute as @e[type=minecraft:marker,tag={tag},limit=1] at @s run function angel:build/{id}_blocks\n\
         execute as @e[type=minecraft:marker,tag={tag},limit=1] at @s run forceload remove ~-{r} ~-{r} ~{r} ~{r}\n\
         kill @e[type=minecraft:marker,tag={tag}]\n\
         tellraw @a {{\"text\":{title_json},\"color\":\"gold\"}}\n"
    );

    // До 1.21 папка называлась functions, с 1.21 — function. Пишем в обе.
    for folder in ["function", "functions"] {
        let dir = pack.join("data").join("angel").join(folder).join("build");
        std::fs::create_dir_all(&dir)?;
        std::fs::write(dir.join(format!("{id}.mcfunction")), &start)?;
        std::fs::write(dir.join(format!("{id}_run.mcfunction")), &run)?;
        std::fs::write(dir.join(format!("{id}_blocks.mcfunction")), commands)?;
    }
    Ok(format!("angel:build/{id}"))
}

// ---------- Миры ----------

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct World {
    pub name: String,
    pub path: String,
    pub last_played: u64,
}

/// Папка игры официального лаунчера (её же используют многие другие).
pub fn minecraft_dir() -> Option<PathBuf> {
    #[cfg(target_os = "windows")]
    {
        std::env::var_os("APPDATA").map(|d| PathBuf::from(d).join(".minecraft"))
    }
    #[cfg(target_os = "macos")]
    {
        std::env::var_os("HOME").map(|h| PathBuf::from(h).join("Library/Application Support/minecraft"))
    }
    #[cfg(not(any(target_os = "windows", target_os = "macos")))]
    {
        std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".minecraft"))
    }
}

pub fn list_worlds(saves: &Path) -> Vec<World> {
    let mut worlds: Vec<World> = std::fs::read_dir(saves)
        .into_iter()
        .flatten()
        .flatten()
        .filter(|e| e.path().join("level.dat").exists())
        .map(|e| {
            let last_played = std::fs::metadata(e.path().join("level.dat"))
                .and_then(|m| m.modified())
                .ok()
                .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
                .map(|d| d.as_secs())
                .unwrap_or(0);
            World { name: e.file_name().to_string_lossy().into_owned(), path: e.path().display().to_string(), last_played }
        })
        .collect();
    worlds.sort_by(|a, b| b.last_played.cmp(&a.last_played));
    worlds
}

// ---------- Запрос к Claude ----------

pub const MODEL: &str = "claude-opus-5-5";

pub fn system_prompt(size: Size) -> String {
    let (r, h) = (size.radius(), size.height());
    format!(
        "You design Minecraft Java Edition builds that will be placed with fill and setblock commands.\n\
         \n\
         Coordinates are relative to the player's feet at (0,0,0): x = east, y = up, z = south.\n\
         Hard limits: -{r} <= x <= {r}, -{r} <= z <= {r}, -{DEPTH} <= y <= {h}. Anything outside is discarded.\n\
         Keep the 3x3 column around (0, 0..2, 0) free so the player is not trapped; build mostly to the south (z >= 3).\n\
         \n\
         Scale: when the user asks for 1:1 or real size, use 1 block = 1 metre and reproduce the real proportions,\n\
         shrinking only what does not fit the limits (say so in the summary). Otherwise choose a scale that fits.\n\
         \n\
         Work like a builder: foundation and main volumes as large fill boxes, then walls (hollow), openings with\n\
         minecraft:air, then roofs, windows, stairs and details. Use real block IDs from the current Java Edition and\n\
         block states where they matter (stairs facing, slabs type, logs axis). Prefer fill over many setblocks.\n\
         Recognisable silhouette and correct proportions matter most. Stay under about 3000 operations.\n\
         \n\
         The user writes in Russian. Answer with the build plan only."
    )
}

/// Просит Claude спроектировать постройку. `on_progress` получает число
/// уже пришедших символов ответа, чтобы показать, что работа идёт.
pub async fn generate(
    api_key: &str,
    request: &str,
    size: Size,
    on_progress: impl Fn(usize),
) -> Result<BuildPlan, String> {
    let client = anthropic::Client::new(api_key).map_err(|e| format!("Ключ Claude API не подходит: {e}"))?;
    generate_with(&client, request, size, on_progress).await
}

async fn generate_with(
    client: &anthropic::Client,
    request: &str,
    size: Size,
    on_progress: impl Fn(usize),
) -> Result<BuildPlan, String> {
    use anthropic::types::beta::messages::{
        BetaEffortLevel, BetaFallbacksParam, BetaJsonOutputFormat, BetaMessageParam, BetaOutputConfig,
        BetaStopReason, MessageCreateParams,
    };

    let params = MessageCreateParams::new(MODEL, [BetaMessageParam::user(request)], 64000)
        .system(system_prompt(size))
        .output_config(
            BetaOutputConfig::new()
                .effort(BetaEffortLevel::High)
                .format(BetaJsonOutputFormat::for_type::<BuildPlan>()),
        )
        // Если модель откажется отвечать, сервер сам попробует запасную.
        .add_beta("server-side-fallback-2026-07-01")
        .fallbacks(BetaFallbacksParam::Default);

    let mut stream = client
        .beta()
        .messages()
        .create_stream(params)
        .accumulate()
        .await
        .map_err(api_error)?;
    let mut received = 0usize;
    while let Some(event) = stream.try_next().await.map_err(|e| format!("Связь с Claude прервалась: {e}"))? {
        if let Some(text) = event.text_delta() {
            received += text.len();
            on_progress(received);
        }
    }
    let message = stream.final_message().await.map_err(|e| format!("Связь с Claude прервалась: {e}"))?;

    match message.stop_reason {
        Some(BetaStopReason::Refusal) => return Err("Claude отказался строить это. Попробуйте описать иначе.".into()),
        Some(BetaStopReason::MaxTokens) => {
            return Err("Постройка получилась слишком большой для одного ответа. Выберите размер поменьше или упростите описание.".into())
        }
        _ => {}
    }
    message.parse_output::<BuildPlan>().map_err(|e| format!("Claude ответил в неожиданном виде: {e}"))
}

fn api_error(e: anthropic::CallError) -> String {
    use anthropic::{ApiErrorKind, CallError};
    match e {
        CallError::Api(err) if err.kind() == ApiErrorKind::Authentication => {
            "Ключ Claude API не принят. Проверьте его в настройках строителя.".into()
        }
        CallError::Api(err) if err.kind() == ApiErrorKind::RateLimit => {
            "Слишком много запросов к Claude. Подождите минуту и попробуйте снова.".into()
        }
        CallError::Api(err) => format!("Claude API ответил ошибкой: {err}"),
        CallError::Timeout(_) => "Claude слишком долго не отвечал. Попробуйте ещё раз.".into(),
        other => format!("Нет связи с Claude: {other}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn p(x: i32, y: i32, z: i32) -> Pos {
        Pos { x, y, z }
    }
    fn fill(a: Pos, b: Pos, block: &str, mode: FillMode) -> Operation {
        Operation { kind: OpKind::Fill, from: a, to: b, block: block.into(), mode }
    }
    fn plan(ops: Vec<Operation>) -> BuildPlan {
        BuildPlan { id: "test".into(), title: "Тест".into(), summary: String::new(), operations: ops }
    }

    #[test]
    fn block_ids() {
        assert!(valid_block("minecraft:stone"));
        assert!(valid_block("minecraft:oak_stairs[facing=north,half=top]"));
        assert!(!valid_block("stone"));
        assert!(!valid_block("minecraft:stone{Items:[]}"));
        assert!(!valid_block("minecraft:stone\nop @a"));
        assert!(!valid_block("minecraft:chest[facing=north"));
        assert!(!valid_block("minecraft:Stone"));
        assert!(!valid_block("minecraft:stone[facing=]"));
    }

    #[test]
    fn ids_are_safe_for_file_names() {
        assert_eq!(clean_id("Eiffel Tower!"), "eiffel_tower");
        assert_eq!(clean_id("../../evil"), "evil");
        assert_eq!(clean_id("!!!"), "build");
    }

    #[test]
    fn big_fill_is_split_under_game_limit() {
        let (cmds, st) = to_commands(&plan(vec![fill(p(-40, 0, -40), p(40, 40, 40), "minecraft:stone", FillMode::Replace)]), Size::Medium);
        assert_eq!(st.blocks, 81 * 41 * 81);
        assert!(st.commands > 1);
        // Каждая команда не больше 32768 блоков, и вместе они покрывают весь объём.
        let mut total = 0i64;
        for line in cmds.lines() {
            let n: Vec<i64> = line.split_whitespace().skip(1).take(6).map(|t| t.trim_start_matches('~').parse().unwrap()).collect();
            let v = (n[3] - n[0] + 1) * (n[4] - n[1] + 1) * (n[5] - n[2] + 1);
            assert!(v <= FILL_LIMIT, "{line}");
            total += v;
        }
        assert_eq!(total, st.blocks);
    }

    #[test]
    fn small_hollow_keeps_mode_big_hollow_becomes_walls() {
        let (c, _) = to_commands(&plan(vec![fill(p(0, 0, 3), p(5, 5, 8), "minecraft:bricks", FillMode::Hollow)]), Size::Small);
        assert_eq!(c.trim(), "fill ~0 ~0 ~3 ~5 ~5 ~8 minecraft:bricks hollow");

        let (c, st) = to_commands(&plan(vec![fill(p(-40, 0, -40), p(40, 40, 40), "minecraft:bricks", FillMode::Hollow)]), Size::Medium);
        assert!(c.contains("minecraft:air"), "внутренность выдувается воздухом");
        assert!(!c.contains("hollow"));
        assert!(st.commands > 6);
    }

    #[test]
    fn out_of_bounds_and_bad_blocks_are_skipped() {
        let (c, st) = to_commands(
            &plan(vec![
                fill(p(0, 0, 3), p(2, 2, 5), "minecraft:stone", FillMode::Replace),
                fill(p(0, 0, 3), p(17, 2, 5), "minecraft:stone", FillMode::Replace),
                fill(p(0, 0, 3), p(2, 2, 5), "minecraft:stone{x:1}", FillMode::Replace),
                Operation { kind: OpKind::Setblock, from: p(0, 40, 0), to: p(0, 0, 0), block: "minecraft:glowstone".into(), mode: FillMode::Replace },
            ]),
            Size::Small,
        );
        assert_eq!(st.commands, 1);
        assert_eq!(st.skipped, 3);
        assert_eq!(c.lines().count(), 1);
    }

    #[test]
    fn every_line_is_fill_or_setblock() {
        let ops = vec![
            fill(p(-5, -2, 3), p(5, 0, 13), "minecraft:stone_bricks", FillMode::Replace),
            fill(p(-5, 1, 3), p(5, 8, 13), "minecraft:oak_planks", FillMode::Hollow),
            Operation { kind: OpKind::Setblock, from: p(0, 9, 8), to: p(0, 9, 8), block: "minecraft:lantern[hanging=false]".into(), mode: FillMode::Replace },
        ];
        let (c, _) = to_commands(&plan(ops), Size::Small);
        assert!(c.lines().all(|l| l.starts_with("fill ~") || l.starts_with("setblock ~")));
    }

    #[test]
    fn datapack_layout() {
        let dir = tempfile::tempdir().unwrap();
        let f = write_datapack(dir.path(), "tower", "Башня \"с кавычками\"", "setblock ~0 ~0 ~3 minecraft:stone\n", Size::Small).unwrap();
        assert_eq!(f, "angel:build/tower");
        let pack = dir.path().join("datapacks/angel_builds");
        let meta: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(pack.join("pack.mcmeta")).unwrap()).unwrap();
        assert_eq!(meta["pack"]["pack_format"], 48);
        for folder in ["function", "functions"] {
            let d = pack.join("data/angel").join(folder).join("build");
            let start = std::fs::read_to_string(d.join("tower.mcfunction")).unwrap();
            assert!(start.contains("summon minecraft:marker ~ ~ ~ {Tags:[\"angel_tower\"]}"));
            assert!(start.contains("forceload add ~-16 ~-16 ~16 ~16"));
            assert!(start.contains("schedule function angel:build/tower_run 2s"));
            let run = std::fs::read_to_string(d.join("tower_run.mcfunction")).unwrap();
            assert!(run.contains("at @s run function angel:build/tower_blocks"));
            // Кавычки в названии экранированы, JSON в tellraw не ломается.
            assert!(run.contains(r#"Башня \"с кавычками\""#));
            assert!(d.join("tower_blocks.mcfunction").exists());
        }
    }

    #[test]
    fn schema_builds() {
        let f = anthropic::types::beta::messages::BetaJsonOutputFormat::for_type::<BuildPlan>();
        let json = serde_json::to_string(&f).unwrap();
        assert!(json.contains("operations") && json.contains("setblock") && json.contains("hollow"));
    }

    /// Весь путь запроса через подставной сервер SDK: потоковый ответ → план.
    #[tokio::test]
    async fn request_and_streamed_plan() {
        use anthropic::transport::mock::MockHttpClient;
        use serde_json::json;
        let plan_json = json!({
            "id": "small_house", "title": "Домик", "summary": "Маленький дом.",
            "operations": [
                {"kind": "fill", "from": {"x": -3, "y": 0, "z": 3}, "to": {"x": 3, "y": 4, "z": 9}, "block": "minecraft:oak_planks", "mode": "hollow"},
                {"kind": "setblock", "from": {"x": 0, "y": 1, "z": 3}, "to": {"x": 0, "y": 1, "z": 3}, "block": "minecraft:air", "mode": "replace"}
            ]
        })
        .to_string();
        let (a, b) = plan_json.split_at(40);
        let api = MockHttpClient::new();
        api.push_events([
            ("message_start", json!({"type": "message_start", "message": {"id": "msg_1", "type": "message", "role": "assistant", "model": MODEL, "content": [], "stop_reason": null, "stop_sequence": null, "usage": {"input_tokens": 10, "output_tokens": 1}}})),
            ("content_block_start", json!({"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}})),
            ("content_block_delta", json!({"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": a}})),
            ("content_block_delta", json!({"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": b}})),
            ("content_block_stop", json!({"type": "content_block_stop", "index": 0})),
            ("message_delta", json!({"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": null}, "usage": {"output_tokens": 100}})),
            ("message_stop", json!({"type": "message_stop"})),
        ]);
        let progress = std::cell::Cell::new(0usize);
        let plan = generate_with(&api.client(), "маленький домик", Size::Small, |n| progress.set(n)).await.unwrap();
        assert_eq!(plan.id, "small_house");
        assert_eq!(plan.operations.len(), 2);
        assert_eq!(plan.operations[0].mode, FillMode::Hollow);
        assert_eq!(progress.get(), plan_json.len());

        let req = &api.requests()[0];
        let body: serde_json::Value = serde_json::from_slice(&req.body).unwrap();
        assert_eq!(body["model"], MODEL);
        assert_eq!(body["stream"], true);
        assert_eq!(body["output_config"]["effort"], "high");
        assert_eq!(body["output_config"]["format"]["type"], "json_schema");
        assert_eq!(body["fallbacks"], "default");
        assert!(body["system"].as_str().unwrap().contains("-16 <= x <= 16"));
        let beta = req.headers.get("anthropic-beta").unwrap().to_str().unwrap();
        assert!(beta.contains("server-side-fallback-2026-07-01"));
    }

    #[tokio::test]
    async fn refusal_and_cutoff_messages() {
        use anthropic::transport::mock::MockHttpClient;
        use serde_json::json;
        for (reason, expect) in [("refusal", "отказался"), ("max_tokens", "слишком большой")] {
            let api = MockHttpClient::new();
            api.push_events([
                ("message_start", json!({"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": MODEL, "content": [], "stop_reason": null, "stop_sequence": null, "usage": {"input_tokens": 1, "output_tokens": 1}}})),
                ("message_delta", json!({"type": "message_delta", "delta": {"stop_reason": reason, "stop_sequence": null}, "usage": {"output_tokens": 1}})),
                ("message_stop", json!({"type": "message_stop"})),
            ]);
            let err = generate_with(&api.client(), "x", Size::Small, |_| {}).await.unwrap_err();
            assert!(err.contains(expect), "{reason}: {err}");
        }
    }
}
