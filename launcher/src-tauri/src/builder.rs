//! Ангел-строитель: ИИ придумывает постройку, лаунчер превращает её
//! в команды `/fill` и `/setblock`, которые игрок вставляет в чат.
//!
//! ИИ выдаёт не команды, а список операций (прямоугольник или один блок).
//! Лаунчер проверяет каждую: координаты в пределах размера, ID блока без лишних
//! символов. Поэтому в командах только размещение блоков и ничего другого.
//! Координаты в командах точные (от места, которое указал игрок), чтобы постройка
//! не съехала, если игрок отойдёт между командами.

use schemars::JsonSchema;
use serde::{Deserialize, Serialize};

// ---------- Что возвращает Claude ----------

/// Постройка целиком.
#[derive(Debug, Deserialize, JsonSchema)]
pub struct BuildPlan {
    /// Name of the build in the language named in the instructions, e.g. Eiffel Tower
    pub title: String,
    /// One or two sentences in the language named in the instructions: what was built, its real-world size and what was simplified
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
/// Больше команд вручную в чат никто не вставит.
pub const MAX_COMMANDS: usize = 1000;
/// Высота мира в Java Edition 1.18+.
const WORLD_MIN_Y: i32 = -64;
const WORLD_MAX_Y: i32 = 319;

// ---------- Проверка и перевод в команды ----------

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

fn fill_line(out: &mut Vec<String>, o: Pos, lo: Pos, hi: Pos, block: &str, mode: &str) {
    out.push(format!(
        "/fill {} {} {} {} {} {} {}{}",
        o.x + lo.x, o.y + lo.y, o.z + lo.z, o.x + hi.x, o.y + hi.y, o.z + hi.z, block, mode
    ));
}

fn in_world(o: Pos, p: Pos) -> bool {
    (WORLD_MIN_Y..=WORLD_MAX_Y).contains(&(o.y + p.y))
}

/// Переводит план в команды для чата с точными координатами от `origin`. Операции вне размера или с плохим
/// блоком пропускаются и считаются в `skipped`.
pub fn to_commands(plan: &BuildPlan, size: Size, origin: Pos) -> (Vec<String>, Stats) {
    let o = origin;
    let mut out = Vec::new();
    let mut st = Stats::default();

    for op in &plan.operations {
        if !valid_block(&op.block) || !in_bounds(op.from, size) || !in_world(o, op.from) {
            st.skipped += 1;
            continue;
        }
        if op.kind == OpKind::Setblock {
            let p = op.from;
            out.push(format!("/setblock {} {} {} {}", o.x + p.x, o.y + p.y, o.z + p.z, op.block));
            st.commands += 1;
            st.blocks += 1;
            continue;
        }
        if !in_bounds(op.to, size) || !in_world(o, op.to) {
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
                        fill_line(&mut out, o, a, b, "minecraft:air", "");
                        st.commands += 1;
                    }
                }
                for (a, b) in faces(lo, hi) {
                    split(a, b, &mut parts);
                }
                for (a, b) in parts {
                    fill_line(&mut out, o, a, b, &op.block, "");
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
                    fill_line(&mut out, o, a, b, &op.block, suffix);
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
         Recognisable silhouette and correct proportions matter most.\n\
         Every operation becomes a chat command the player pastes by hand, so use as few operations as possible:\n\
         big fill boxes, hollow walls, and only the details that make the build recognisable.\n\
         Stay under 150 operations.\n\
         \n\
         Write the title and summary in {lang}. Answer with the build plan only.",
        lang = if crate::lang::en() { "English" } else { "Russian" }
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
    let client = anthropic::Client::new(api_key).map_err(|e| crate::trf!("Ключ Claude API не подходит: {e}", "The Claude API key is not valid: {e}"))?;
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
    while let Some(event) = stream.try_next().await.map_err(|e| crate::trf!("Связь с Claude прервалась: {e}", "The connection to Claude was lost: {e}"))? {
        if let Some(text) = event.text_delta() {
            received += text.len();
            on_progress(received);
        }
    }
    let message = stream.final_message().await.map_err(|e| crate::trf!("Связь с Claude прервалась: {e}", "The connection to Claude was lost: {e}"))?;

    match message.stop_reason {
        Some(BetaStopReason::Refusal) => return Err(crate::lang::tr("Claude отказался строить это. Попробуйте описать иначе.", "Claude declined to build this. Try describing it differently.").into()),
        Some(BetaStopReason::MaxTokens) => {
            return Err(crate::lang::tr("Постройка получилась слишком большой для одного ответа. Выберите размер поменьше или упростите описание.", "The build is too big for one answer. Choose a smaller size or simplify the description.").into())
        }
        _ => {}
    }
    message.parse_output::<BuildPlan>().map_err(|e| crate::trf!("Claude ответил в неожиданном виде: {e}", "Claude replied in an unexpected format: {e}"))
}

fn api_error(e: anthropic::CallError) -> String {
    use anthropic::{ApiErrorKind, CallError};
    match e {
        CallError::Api(err) if err.kind() == ApiErrorKind::Authentication => {
            crate::lang::tr("Ключ Claude API не принят. Проверьте его в настройках строителя.", "The Claude API key was rejected. Check it in the builder settings.").into()
        }
        CallError::Api(err) if err.kind() == ApiErrorKind::RateLimit => {
            crate::lang::tr("Слишком много запросов к Claude. Подождите минуту и попробуйте снова.", "Too many requests to Claude. Wait a minute and try again.").into()
        }
        CallError::Api(err) => crate::trf!("Claude API ответил ошибкой: {err}", "Claude API returned an error: {err}"),
        CallError::Timeout(_) => crate::lang::tr("Claude слишком долго не отвечал. Попробуйте ещё раз.", "Claude took too long to answer. Please try again.").into(),
        other => crate::trf!("Нет связи с Claude: {other}", "Cannot reach Claude: {other}"),
    }
}

// ---------- Одна команда для командного блока ----------
//
// Вся постройка в одной команде: её вставляют в командный блок. Команда ставит
// сверху падающий редстоун-блок, на нём рельс-активатор и стопку вагонеток
// с командными блоками. Каждая вагонетка один раз выполняет свою команду
// (по порядку), последние две убирают рельс, редстоун и сами вагонетки.
// Проверено на настоящих серверах 1.21.4 и 26.4.1.

/// Сколько символов вмещает командный блок (32 500), с запасом.
pub const ONE_COMMAND_LIMIT: usize = 32_000;

/// Строка в одинарных кавычках SNBT.
fn snbt(s: &str) -> String {
    format!("'{}'", s.replace('\\', "\\\\").replace('\'', "\\'"))
}

fn cart(cmd: &str) -> String {
    format!("{{id:\"minecraft:command_block_minecart\",Command:{}}}", snbt(cmd))
}

// BlockState записан и по-старому (Name), и по-новому (id): так команду
// понимают и 1.21, и 26.x.
const ONE_HEAD: &str = "summon minecraft:falling_block ~ ~1 ~ {BlockState:{Name:\"minecraft:redstone_block\",id:\"minecraft:redstone_block\"},Time:1,\
Passengers:[{id:\"minecraft:falling_block\",BlockState:{Name:\"minecraft:activator_rail\",id:\"minecraft:activator_rail\"},Time:1,Passengers:[";
const ONE_TAIL: &str = "]}]}";

fn cleanup() -> [String; 2] {
    [
        cart("setblock ~ ~1 ~ minecraft:command_block{auto:1b,Command:\"fill ~ ~ ~ ~ ~-2 ~ minecraft:air\"}"),
        cart("kill @e[type=minecraft:command_block_minecart,distance=..1]"),
    ]
}

/// Собирает команды для чата в как можно меньше команд для командного блока.
/// Обычно получается одна; если постройка не влезает, несколько по очереди.
pub fn one_commands(cmds: &[String], limit: usize) -> Vec<String> {
    let tail: Vec<String> = cleanup().into();
    let fixed = ONE_HEAD.len() + ONE_TAIL.len() + tail.iter().map(|c| c.len() + 1).sum::<usize>();
    let mut out = Vec::new();
    let mut carts: Vec<String> = Vec::new();
    let mut len = fixed;
    let flush = |carts: &mut Vec<String>, out: &mut Vec<String>| {
        if carts.is_empty() {
            return;
        }
        let mut all = std::mem::take(carts);
        all.extend(tail.iter().cloned());
        out.push(format!("{ONE_HEAD}{}{ONE_TAIL}", all.join(",")));
    };
    for c in cmds {
        let c = cart(c.trim_start_matches('/'));
        if !carts.is_empty() && len + c.len() + 1 > limit {
            flush(&mut carts, &mut out);
            len = fixed;
        }
        len += c.len() + 1;
        carts.push(c);
    }
    flush(&mut carts, &mut out);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Место постройки, как его ввёл игрок.
    const O: Pos = Pos { x: 100, y: 64, z: -200 };

    fn p(x: i32, y: i32, z: i32) -> Pos {
        Pos { x, y, z }
    }
    fn fill(a: Pos, b: Pos, block: &str, mode: FillMode) -> Operation {
        Operation { kind: OpKind::Fill, from: a, to: b, block: block.into(), mode }
    }
    fn plan(ops: Vec<Operation>) -> BuildPlan {
        BuildPlan { title: "Тест".into(), summary: String::new(), operations: ops }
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
    fn big_fill_is_split_under_game_limit() {
        let (cmds, st) = to_commands(&plan(vec![fill(p(-40, 0, -40), p(40, 40, 40), "minecraft:stone", FillMode::Replace)]), Size::Medium, O);
        assert_eq!(st.blocks, 81 * 41 * 81);
        assert!(st.commands > 1);
        // Каждая команда не больше 32768 блоков, и вместе они покрывают весь объём.
        let mut total = 0i64;
        for line in &cmds {
            let n: Vec<i64> = line.split_whitespace().skip(1).take(6).map(|t| t.parse().unwrap()).collect();
            let v = (n[3] - n[0] + 1) * (n[4] - n[1] + 1) * (n[5] - n[2] + 1);
            assert!(v <= FILL_LIMIT, "{line}");
            total += v;
        }
        assert_eq!(total, st.blocks);
    }

    #[test]
    fn small_hollow_keeps_mode_big_hollow_becomes_walls() {
        let (c, _) = to_commands(&plan(vec![fill(p(0, 0, 3), p(5, 5, 8), "minecraft:bricks", FillMode::Hollow)]), Size::Small, O);
        assert_eq!(c, ["/fill 100 64 -197 105 69 -192 minecraft:bricks hollow"]);

        let (c, st) = to_commands(&plan(vec![fill(p(-40, 0, -40), p(40, 40, 40), "minecraft:bricks", FillMode::Hollow)]), Size::Medium, O);
        assert!(c.iter().any(|l| l.contains("minecraft:air")), "внутренность выдувается воздухом");
        assert!(!c.iter().any(|l| l.contains("hollow")));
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
            O,
        );
        assert_eq!(st.commands, 1);
        assert_eq!(st.skipped, 3);
        assert_eq!(c.len(), 1);
    }

    #[test]
    fn one_command_packs_and_splits() {
        let cmds: Vec<String> = (0..10).map(|i| format!("/setblock {i} 64 0 minecraft:stone")).collect();
        let one = one_commands(&cmds, ONE_COMMAND_LIMIT);
        assert_eq!(one.len(), 1);
        let c = &one[0];
        assert!(c.starts_with("summon minecraft:falling_block ~ ~1 ~ {BlockState:{Name:\"minecraft:redstone_block\",id:"));
        assert!(c.contains("Command:'setblock 0 64 0 minecraft:stone'"), "без косой черты");
        assert!(c.ends_with("Command:'kill @e[type=minecraft:command_block_minecart,distance=..1]'}]}]}"));
        // Порядок сохраняется: 0 раньше 9, уборка в конце.
        assert!(c.find("setblock 0 64").unwrap() < c.find("setblock 9 64").unwrap());
        assert!(c.find("setblock 9 64").unwrap() < c.find("fill ~ ~ ~").unwrap());

        // Не влезает: несколько команд, каждая не длиннее лимита, все команды на месте.
        let many: Vec<String> = (0..2000).map(|i| format!("/fill {i} 64 0 {i} 70 5 minecraft:oak_planks")).collect();
        let parts = one_commands(&many, ONE_COMMAND_LIMIT);
        assert!(parts.len() > 1);
        assert!(parts.iter().all(|p| p.len() <= ONE_COMMAND_LIMIT));
        assert_eq!(parts.iter().map(|p| p.matches("oak_planks").count()).sum::<usize>(), 2000);
        assert!(parts.iter().all(|p| p.contains("kill @e")));
        assert!(one_commands(&[], ONE_COMMAND_LIMIT).is_empty());
    }

    /// Пишет команду для проверки на сервере: ANGEL_ONE=/tmp/one.txt cargo test --lib write_one -- --ignored
    #[test]
    #[ignore]
    fn write_one_command_for_server_test() {
        let ops = vec![
            fill(p(0, 0, 0), p(8, 5, 8), "minecraft:stone_bricks", FillMode::Hollow),
            fill(p(0, 6, 0), p(8, 6, 8), "minecraft:oak_slab[type=bottom]", FillMode::Replace),
            Operation { kind: OpKind::Setblock, from: p(4, 1, 0), to: p(4, 1, 0), block: "minecraft:oak_door[facing=north,half=lower]".into(), mode: FillMode::Replace },
            Operation { kind: OpKind::Setblock, from: p(4, 2, 0), to: p(4, 2, 0), block: "minecraft:oak_door[facing=north,half=upper]".into(), mode: FillMode::Replace },
            Operation { kind: OpKind::Setblock, from: p(4, 4, 4), to: p(4, 4, 4), block: "minecraft:lantern[hanging=true]".into(), mode: FillMode::Replace },
        ];
        let (c, _) = to_commands(&plan(ops), Size::Small, Pos { x: 5, y: 0, z: 5 });
        let one = one_commands(&c, ONE_COMMAND_LIMIT);
        assert_eq!(one.len(), 1);
        std::fs::write(std::env::var("ANGEL_ONE").unwrap(), &one[0]).unwrap();
    }

    #[test]
    fn one_command_quotes() {
        assert_eq!(snbt(r"a'b\c"), r"'a\'b\\c'");
    }

    #[test]
    fn every_line_is_fill_or_setblock() {
        let ops = vec![
            fill(p(-5, -2, 3), p(5, 0, 13), "minecraft:stone_bricks", FillMode::Replace),
            fill(p(-5, 1, 3), p(5, 8, 13), "minecraft:oak_planks", FillMode::Hollow),
            Operation { kind: OpKind::Setblock, from: p(0, 9, 8), to: p(0, 9, 8), block: "minecraft:lantern[hanging=false]".into(), mode: FillMode::Replace },
        ];
        let (c, _) = to_commands(&plan(ops), Size::Small, O);
        assert!(c.iter().all(|l| l.starts_with("/fill ") || l.starts_with("/setblock ")));
        assert!(c.iter().all(|l| !l.contains('~')), "только точные координаты");
        assert!(c.contains(&"/setblock 100 73 -192 minecraft:lantern[hanging=false]".to_string()));
    }

    #[test]
    fn parts_above_world_height_are_skipped() {
        let high = Pos { x: 0, y: 310, z: 0 };
        let ops = vec![
            fill(p(0, 0, 3), p(2, 5, 5), "minecraft:stone", FillMode::Replace),
            fill(p(0, 0, 3), p(2, 12, 5), "minecraft:stone", FillMode::Replace),
        ];
        let (c, st) = to_commands(&plan(ops), Size::Small, high);
        assert_eq!(c, ["/fill 0 310 3 2 315 5 minecraft:stone"]);
        assert_eq!(st.skipped, 1);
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
        assert_eq!(plan.title, "Домик");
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
