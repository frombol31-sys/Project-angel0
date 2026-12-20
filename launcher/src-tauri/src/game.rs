//! Установка и запуск Minecraft: обычная игра, Fabric, Forge и NeoForge.
//!
//! Файлы лежат так же, как у официального лаунчера (папка `minecraft` в данных лаунчера):
//! versions/<id>/<id>.json и .jar, libraries/, assets/. Поэтому установщики Forge и NeoForge
//! можно запускать прямо в эту папку: они сами пропатчат игру и запишут свою версию.
//! Fabric ставится без установщика: его профиль берётся с meta.fabricmc.net.
//! Миры, моды и настройки каждой сборки лежат отдельно, в instances/<сборка>.

use crate::download::{self, Item};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{HashMap, HashSet};
use std::path::{Path, PathBuf};

/// Адреса серверов. В тестах подменяются на подставной сервер.
#[derive(Debug, Clone)]
pub struct Urls {
    pub manifest: String,
    pub libraries: String,
    pub resources: String,
    pub fabric_meta: String,
    pub forge_promos: String,
    pub forge_maven: String,
    pub neo_api: String,
    pub neo_maven: String,
}

impl Default for Urls {
    fn default() -> Self {
        Urls {
            manifest: crate::java::VERSION_MANIFEST.into(),
            libraries: "https://libraries.minecraft.net/".into(),
            resources: "https://resources.download.minecraft.net/".into(),
            fabric_meta: "https://meta.fabricmc.net".into(),
            forge_promos: "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json".into(),
            forge_maven: "https://maven.minecraftforge.net".into(),
            neo_api: "https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge".into(),
            neo_maven: "https://maven.neoforged.net/releases".into(),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Loader {
    Vanilla,
    Fabric,
    Forge,
    NeoForge,
}

#[allow(dead_code)]
impl Loader {
    pub fn name(self) -> &'static str {
        match self {
            Loader::Vanilla => "Minecraft",
            Loader::Fabric => "Fabric",
            Loader::Forge => "Forge",
            Loader::NeoForge => "NeoForge",
        }
    }
}

/// Этап подготовки для строки состояния в окне.
#[derive(Debug, Clone, Copy, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Stage {
    pub stage: &'static str,
    pub done_bytes: u64,
    pub total_bytes: u64,
    pub files: usize,
    pub total_files: usize,
}

impl Stage {
    pub fn plain(stage: &'static str) -> Self {
        Stage { stage, done_bytes: 0, total_bytes: 0, files: 0, total_files: 0 }
    }
    fn with(stage: &'static str, p: download::Progress) -> Self {
        Stage { stage, done_bytes: p.done_bytes, total_bytes: p.total_bytes, files: p.files, total_files: p.total_files }
    }
}

// ---------- Платформа и правила ----------

pub fn os_name() -> &'static str {
    if cfg!(windows) {
        "windows"
    } else if cfg!(target_os = "macos") {
        "osx"
    } else {
        "linux"
    }
}

/// Правила из version.json: последнее подходящее правило решает. Все «функции»
/// (демо, своё разрешение, быстрая игра) у нас выключены.
pub fn rules_allow(rules: &Value) -> bool {
    let Some(list) = rules.as_array() else { return true };
    let mut allow = false;
    for r in list {
        if rule_matches(r) {
            allow = r["action"] == "allow";
        }
    }
    allow
}

fn rule_matches(r: &Value) -> bool {
    if let Some(os) = r.get("os") {
        if let Some(name) = os["name"].as_str() {
            if name != os_name() {
                return false;
            }
        }
        if let Some(arch) = os["arch"].as_str() {
            let ours = if cfg!(target_pointer_width = "64") { "x86_64" } else { "x86" };
            if arch == "x86" && ours != "x86" {
                return false;
            }
        }
    }
    if let Some(features) = r.get("features").and_then(Value::as_object) {
        if features.values().any(|v| v == &Value::Bool(true)) {
            return false;
        }
    }
    true
}

/// "group:artifact:version[:classifier][@ext]" → путь внутри libraries/.
pub fn maven_path(name: &str) -> Option<String> {
    let (coords, ext) = name.split_once('@').unwrap_or((name, "jar"));
    let parts: Vec<&str> = coords.split(':').collect();
    if parts.len() < 3 || parts.iter().any(|p| p.is_empty() || p.contains("..") || p.contains('/') || p.contains('\\')) {
        return None;
    }
    let (group, artifact, version) = (parts[0], parts[1], parts[2]);
    let classifier = parts.get(3).map(|c| format!("-{c}")).unwrap_or_default();
    Some(format!("{}/{artifact}/{version}/{artifact}-{version}{classifier}.{ext}", group.replace('.', "/")))
}

/// Ключ библиотеки без версии: одинаковые библиотеки из загрузчика заменяют игровые.
fn lib_key(name: &str) -> String {
    let coords = name.split('@').next().unwrap_or(name);
    let p: Vec<&str> = coords.split(':').collect();
    match p.len() {
        0..=2 => coords.to_string(),
        3 => format!("{}:{}", p[0], p[1]),
        _ => format!("{}:{}:{}", p[0], p[1], p[3]),
    }
}

/// Путь из чужого файла: только вниз по папке, без `..`.
fn safe_join(base: &Path, rel: &str) -> Option<PathBuf> {
    let p = Path::new(rel);
    if rel.is_empty() || !p.components().all(|c| matches!(c, std::path::Component::Normal(_))) {
        return None;
    }
    Some(base.join(p))
}

pub fn safe_id(id: &str) -> bool {
    !id.is_empty() && id.len() < 128 && !id.contains("..") && id.chars().all(|c| c.is_ascii_alphanumeric() || "-_.+".contains(c))
}

// ---------- Сеть ----------

fn net_err(e: reqwest::Error) -> String {
    crate::trf!("Нет связи с сервером: {e}", "Cannot reach the server: {e}")
}

async fn get_json(http: &reqwest::Client, url: &str) -> Result<Value, String> {
    let r = http.get(url).send().await.map_err(net_err)?;
    if !r.status().is_success() {
        let code = r.status().as_u16();
        return Err(crate::trf!("Сервер ответил ошибкой {code}: {url}", "Server returned error {code}: {url}"));
    }
    r.json().await.map_err(net_err)
}

fn version_json_path(root: &Path, id: &str) -> PathBuf {
    root.join("versions").join(id).join(format!("{id}.json"))
}

fn read_json(path: &Path) -> Option<Value> {
    serde_json::from_slice(&std::fs::read(path).ok()?).ok()
}

/// Какая Java нужна уже скачанной версии: пригодится, если нет интернета.
pub fn local_java_need(root: &Path, mc: &str) -> Option<crate::java::JavaNeed> {
    if !safe_id(mc) {
        return None;
    }
    read_json(&version_json_path(root, mc)).map(|v| crate::java::need_from_version_json(&v))
}

/// Ищет уже установленную версию, если нет интернета.
fn find_installed(root: &Path, test: impl Fn(&str) -> bool) -> Option<String> {
    let mut ids: Vec<String> = std::fs::read_dir(root.join("versions"))
        .ok()?
        .flatten()
        .filter_map(|e| e.file_name().into_string().ok())
        .filter(|id| test(id) && version_json_path(root, id).exists())
        .collect();
    ids.sort();
    ids.pop()
}

// ---------- Установка ----------

/// Описание обычной версии игры (versions/<mc>/<mc>.json).
async fn ensure_vanilla(http: &reqwest::Client, urls: &Urls, root: &Path, mc: &str) -> Result<(), String> {
    if !safe_id(mc) {
        return Err(crate::trf!("Странная версия: {mc}", "Unexpected version: {mc}"));
    }
    let path = version_json_path(root, mc);
    let manifest = match get_json(http, &urls.manifest).await {
        Ok(m) => m,
        Err(_) if path.exists() => return Ok(()), // нет интернета, но версия уже скачана
        Err(e) => return Err(e),
    };
    let entry = manifest["versions"]
        .as_array()
        .into_iter()
        .flatten()
        .find(|v| v["id"] == mc)
        .ok_or_else(|| crate::trf!("Версия {mc} не найдена у Mojang.", "Version {mc} was not found at Mojang."))?;
    let item = Item {
        url: entry["url"].as_str().unwrap_or("").into(),
        path,
        sha1: entry["sha1"].as_str().map(String::from),
        size: None,
        executable: false,
    };
    // Без размера файл проверяется по SHA-1: если Mojang обновил описание, скачается новое.
    download::all(http, vec![item], |_| {}).await
}

/// Ставит загрузчик и возвращает id версии, которую нужно запускать.
pub async fn install(
    http: &reqwest::Client,
    urls: &Urls,
    root: &Path,
    mc: &str,
    loader: Loader,
    java: &Path,
    on: &(impl Fn(Stage) + Sync),
) -> Result<String, String> {
    on(Stage::plain("version"));
    ensure_vanilla(http, urls, root, mc).await?;
    if loader != Loader::Vanilla {
        on(Stage::plain("loader"));
    }
    match loader {
        Loader::Vanilla => Ok(mc.to_string()),
        Loader::Fabric => install_fabric(http, urls, root, mc).await,
        Loader::Forge => install_forge(http, urls, root, mc, java).await,
        Loader::NeoForge => install_neoforge(http, urls, root, mc, java).await,
    }
}

async fn install_fabric(http: &reqwest::Client, urls: &Urls, root: &Path, mc: &str) -> Result<String, String> {
    let offline = || find_installed(root, |id| id.starts_with("fabric-loader-") && id.ends_with(&format!("-{mc}")));
    let loaders = match get_json(http, &format!("{}/v2/versions/loader/{mc}", urls.fabric_meta)).await {
        Ok(v) => v,
        Err(e) => return offline().ok_or(e),
    };
    let list = loaders.as_array().cloned().unwrap_or_default();
    let pick = list.iter().find(|l| l["loader"]["stable"] == true).or(list.first()).ok_or_else(|| {
        crate::trf!("Fabric для Minecraft {mc} пока нет.", "There is no Fabric for Minecraft {mc} yet.")
    })?;
    let ver = pick["loader"]["version"].as_str().unwrap_or("");
    let profile = get_json(http, &format!("{}/v2/versions/loader/{mc}/{ver}/profile/json", urls.fabric_meta)).await?;
    let id = profile["id"].as_str().unwrap_or("").to_string();
    if !safe_id(&id) {
        return Err("Fabric: bad id".into());
    }
    let path = version_json_path(root, &id);
    std::fs::create_dir_all(path.parent().unwrap()).map_err(|e| e.to_string())?;
    std::fs::write(&path, serde_json::to_vec_pretty(&profile).unwrap()).map_err(|e| e.to_string())?;
    Ok(id)
}

/// Версия NeoForge повторяет номер игры: 1.21.4 → 21.4.x, 1.21 → 21.0.x, 26.4.1 → 26.4.1.x.
pub fn neo_prefix(mc: &str) -> Option<String> {
    let parts: Vec<&str> = mc.split('.').collect();
    if parts.iter().any(|p| p.parse::<u32>().is_err()) {
        return None;
    }
    if parts.first() == Some(&"1") {
        Some(format!("{}.{}.", parts.get(1)?, parts.get(2).unwrap_or(&"0")))
    } else {
        Some(format!("{}.{}.{}.", parts.first()?, parts.get(1).unwrap_or(&"0"), parts.get(2).unwrap_or(&"0")))
    }
}

/// Сравнение версий по числам: 21.4.10 новее 21.4.9.
fn version_cmp(a: &str, b: &str) -> std::cmp::Ordering {
    let nums = |s: &str| -> Vec<u64> {
        s.split(|c: char| !c.is_ascii_digit()).filter(|x| !x.is_empty()).map(|x| x.parse().unwrap_or(0)).collect()
    };
    nums(a).cmp(&nums(b))
}

pub fn pick_neoforge(versions: &[String], mc: &str) -> Option<String> {
    let prefix = neo_prefix(mc)?;
    let mut ours: Vec<&String> = versions.iter().filter(|v| v.starts_with(&prefix)).collect();
    ours.sort_by(|a, b| version_cmp(a, b));
    let stable = ours.iter().rev().find(|v| !v.contains('-'));
    stable.or(ours.last()).map(|v| v.to_string())
}

async fn install_forge(http: &reqwest::Client, urls: &Urls, root: &Path, mc: &str, java: &Path) -> Result<String, String> {
    let offline = || find_installed(root, |id| id.starts_with(&format!("{mc}-forge")));
    let promos = match get_json(http, &urls.forge_promos).await {
        Ok(v) => v,
        Err(e) => return offline().ok_or(e),
    };
    let ver = promos["promos"][format!("{mc}-recommended")]
        .as_str()
        .or(promos["promos"][format!("{mc}-latest")].as_str())
        .ok_or_else(|| crate::trf!("Forge для Minecraft {mc} нет.", "There is no Forge for Minecraft {mc}."))?;
    let full = format!("{mc}-{ver}");
    let url = format!("{}/net/minecraftforge/forge/{full}/forge-{full}-installer.jar", urls.forge_maven);
    run_installer(http, root, &url, &format!("forge-{full}-installer.jar"), java, "Forge").await
}

async fn install_neoforge(http: &reqwest::Client, urls: &Urls, root: &Path, mc: &str, java: &Path) -> Result<String, String> {
    let prefix = neo_prefix(mc).unwrap_or_default();
    let offline = || find_installed(root, |id| id.starts_with(&format!("neoforge-{prefix}")));
    let list = match get_json(http, &urls.neo_api).await {
        Ok(v) => v,
        Err(e) => return offline().ok_or(e),
    };
    let versions: Vec<String> =
        list["versions"].as_array().into_iter().flatten().filter_map(|v| v.as_str().map(String::from)).collect();
    let ver = pick_neoforge(&versions, mc)
        .ok_or_else(|| crate::trf!("NeoForge для Minecraft {mc} нет.", "There is no NeoForge for Minecraft {mc}."))?;
    let url = format!("{}/net/neoforged/neoforge/{ver}/neoforge-{ver}-installer.jar", urls.neo_maven);
    run_installer(http, root, &url, &format!("neoforge-{ver}-installer.jar"), java, "NeoForge").await
}

/// Запускает официальный установщик Forge/NeoForge в папку игры (без окна).
async fn run_installer(
    http: &reqwest::Client,
    root: &Path,
    url: &str,
    file: &str,
    java: &Path,
    name: &str,
) -> Result<String, String> {
    let jar = root.join("installers").join(file);
    download::all(http, vec![Item { url: url.into(), path: jar.clone(), sha1: None, size: None, executable: false }], |_| {})
        .await?;
    let id = installer_version_id(&jar).ok_or_else(|| {
        crate::trf!("Установщик {name} повреждён. Попробуйте ещё раз.", "The {name} installer is damaged. Please try again.")
    })?;
    if version_json_path(root, &id).exists() {
        return Ok(id);
    }
    // Установщику нужен файл профилей официального лаунчера, иначе он откажется ставить.
    let profiles = root.join("launcher_profiles.json");
    if !profiles.exists() {
        std::fs::write(&profiles, r#"{"profiles":{}}"#).map_err(|e| e.to_string())?;
    }
    let log = root.join("installers").join(format!("{file}.log"));
    let (java, jar2, root2, log2) = (java.to_path_buf(), jar.clone(), root.to_path_buf(), log.clone());
    let status = tokio::task::spawn_blocking(move || {
        let out = std::fs::File::create(&log2)?;
        let mut cmd = std::process::Command::new(&java);
        cmd.arg("-jar").arg(&jar2).arg("--installClient").arg(&root2).current_dir(&root2);
        cmd.stdout(out.try_clone()?).stderr(out);
        hide_console(&mut cmd);
        cmd.status()
    })
    .await
    .map_err(|e| e.to_string())?
    .map_err(|e| crate::trf!("Не удалось запустить установщик {name}: {e}", "Could not start the {name} installer: {e}"))?;
    if !status.success() || !version_json_path(root, &id).exists() {
        let _ = std::fs::remove_file(&jar);
        return Err(crate::trf!(
            "Установщик {name} завершился с ошибкой. Подробности в файле {}",
            "The {name} installer failed. Details are in {}",
            log.display()
        ));
    }
    Ok(id)
}

/// id версии, которую запишет установщик (version.json внутри jar).
fn installer_version_id(jar: &Path) -> Option<String> {
    let file = std::fs::File::open(jar).ok()?;
    let mut zip = zip::ZipArchive::new(file).ok()?;
    let entry = zip.by_name("version.json").ok()?;
    let v: Value = serde_json::from_reader(entry).ok()?;
    v["id"].as_str().filter(|id| safe_id(id)).map(String::from)
}

#[cfg(windows)]
pub fn hide_console(cmd: &mut std::process::Command) {
    use std::os::windows::process::CommandExt;
    cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW
}
#[cfg(not(windows))]
pub fn hide_console(_cmd: &mut std::process::Command) {}

// ---------- Подготовка к запуску ----------

/// Версия вместе со всеми родителями (inheritsFrom), от загрузчика к игре.
fn load_chain(root: &Path, id: &str) -> Result<Vec<Value>, String> {
    let mut chain = Vec::new();
    let mut cur = id.to_string();
    for _ in 0..5 {
        if !safe_id(&cur) {
            return Err(format!("bad version id {cur}"));
        }
        let v = read_json(&version_json_path(root, &cur))
            .ok_or_else(|| crate::trf!("Нет описания версии {cur}.", "Version {cur} is not installed."))?;
        let parent = v["inheritsFrom"].as_str().map(String::from);
        chain.push(v);
        match parent {
            Some(p) => cur = p,
            None => return Ok(chain),
        }
    }
    Err("inheritsFrom: too deep".into())
}

/// Текст файла аргументов для Java 9+ (`java @file`). В Windows длина команды
/// ограничена, а у сборок с модами путь к библиотекам бывает очень длинным.
pub fn argfile_text(args: &[String]) -> String {
    args.iter()
        .map(|a| format!("\"{}\"", a.replace('\\', "\\\\").replace('"', "\\\"")))
        .collect::<Vec<_>>()
        .join("\n")
}

/// Кто играет.
#[derive(Debug, Clone)]
pub struct Player {
    pub name: String,
    pub uuid: String,
    pub token: String,
    pub online: bool,
}

/// Всё, что нужно для запуска: файлы для скачивания и готовая команда.
#[derive(Debug)]
pub struct Plan {
    pub downloads: Vec<Item>,
    pub asset_index: Option<Item>,
    natives: Vec<(PathBuf, Vec<String>)>,
    pub natives_dir: PathBuf,
    pub args: Vec<String>,
    virtual_assets: Option<PathBuf>,
    copy_jar: Option<(PathBuf, PathBuf)>,
}

pub struct Setup<'a> {
    pub root: &'a Path,
    pub game_dir: &'a Path,
    pub urls: &'a Urls,
    pub player: &'a Player,
    pub memory_mb: u32,
}

pub fn plan(s: &Setup, id: &str) -> Result<Plan, String> {
    let chain = load_chain(s.root, id)?;
    let base = chain.last().unwrap();
    let find = |key: &str| chain.iter().find(|v| !v[key].is_null()).map(|v| &v[key]);
    let main_class = find("mainClass").and_then(Value::as_str).ok_or("mainClass")?.to_string();
    let base_id = base["id"].as_str().unwrap_or(id).to_string();
    let jar_id = chain.iter().find_map(|v| v["jar"].as_str()).unwrap_or(&base_id).to_string();
    let libs_dir = s.root.join("libraries");
    let mut downloads = Vec::new();

    // Библиотеки: от загрузчика к игре, одинаковые берутся из загрузчика.
    let mut seen = HashSet::new();
    let mut classpath: Vec<PathBuf> = Vec::new();
    let mut natives = Vec::new();
    for v in &chain {
        for lib in v["libraries"].as_array().into_iter().flatten() {
            if !rules_allow(&lib["rules"]) {
                continue;
            }
            let name = lib["name"].as_str().unwrap_or("");
            if let Some(native) = lib["natives"][os_name()].as_str() {
                // Старые версии: нативные библиотеки распаковываются в отдельную папку.
                let cls = native.replace("${arch}", if cfg!(target_pointer_width = "64") { "64" } else { "32" });
                let a = &lib["downloads"]["classifiers"][&cls];
                if let Some(path) = a["path"].as_str().and_then(|p| safe_join(&libs_dir, p)) {
                    downloads.push(item_from(a, path.clone()));
                    let exclude = lib["extract"]["exclude"]
                        .as_array()
                        .into_iter()
                        .flatten()
                        .filter_map(|x| x.as_str().map(String::from))
                        .collect();
                    natives.push((path, exclude));
                }
                continue;
            }
            if !seen.insert(lib_key(name)) {
                continue;
            }
            let art = &lib["downloads"]["artifact"];
            let (path, item) = if let Some(p) = art["path"].as_str() {
                let path = safe_join(&libs_dir, p).ok_or("bad library path")?;
                (path.clone(), item_from(art, path))
            } else if let Some(p) = maven_path(name) {
                let path = safe_join(&libs_dir, &p).ok_or("bad library path")?;
                let repo = lib["url"].as_str().unwrap_or(&s.urls.libraries);
                let repo = if repo.ends_with('/') { repo.to_string() } else { format!("{repo}/") };
                let item = Item {
                    url: format!("{repo}{p}"),
                    path: path.clone(),
                    sha1: lib["sha1"].as_str().map(String::from),
                    size: lib["size"].as_u64(),
                    executable: false,
                };
                (path, item)
            } else {
                continue;
            };
            downloads.push(item);
            classpath.push(path);
        }
    }

    // Сама игра.
    // Как у официального лаунчера: для версии загрузчика файл игры лежит под её именем
    // (versions/<id>/<id>.jar). NeoForge по этому имени исключает его из модулей.
    let client = find("downloads").map(|d| &d["client"]).filter(|c| !c.is_null());
    let base_jar = s.root.join("versions").join(&jar_id).join(format!("{jar_id}.jar"));
    if let Some(c) = client {
        downloads.push(item_from(c, base_jar.clone()));
    }
    let has_jar_field = chain.iter().any(|v| v["jar"].is_string());
    let (jar, copy_jar) = if chain.len() > 1 && !has_jar_field {
        let own = s.root.join("versions").join(id).join(format!("{id}.jar"));
        (own.clone(), Some((base_jar, own)))
    } else {
        (base_jar, None)
    };
    classpath.push(jar);

    // Звуки, текстуры и языки (assets).
    let assets_root = s.root.join("assets");
    let index = find("assetIndex");
    let index_id = index.and_then(|i| i["id"].as_str()).unwrap_or("legacy").to_string();
    let asset_index = index.and_then(|i| {
        let path = safe_join(&assets_root.join("indexes"), &format!("{index_id}.json"))?;
        Some(item_from(i, path))
    });
    let virtual_assets = matches!(index_id.as_str(), "legacy" | "pre-1.6").then(|| assets_root.join("virtual").join(&index_id));

    // Настройка журнала (в ней исправление уязвимости log4j для старых версий).
    let mut log_arg = None;
    if let Some(l) = find("logging").map(|l| &l["client"]).filter(|l| !l.is_null()) {
        if let (Some(arg), Some(fid)) = (l["argument"].as_str(), l["file"]["id"].as_str()) {
            if let Some(path) = safe_join(&assets_root.join("log_configs"), fid) {
                downloads.push(item_from(&l["file"], path.clone()));
                log_arg = Some(arg.replace("${path}", &path.display().to_string()));
            }
        }
    }

    // Аргументы: новые версии пишут их списком, старые одной строкой.
    let mut jvm: Vec<String> = Vec::new();
    let mut game: Vec<String> = Vec::new();
    if base["arguments"]["jvm"].is_null() {
        jvm.extend(["-Djava.library.path=${natives_directory}".to_string(), "-cp".into(), "${classpath}".into()]);
    }
    if let Some(legacy) = chain.iter().find_map(|v| v["minecraftArguments"].as_str()) {
        game.extend(legacy.split_whitespace().map(String::from));
    }
    for v in chain.iter().rev() {
        collect_args(&v["arguments"]["jvm"], &mut jvm);
        collect_args(&v["arguments"]["game"], &mut game);
    }

    let natives_dir = s.root.join("natives").join(id);
    let sep = if cfg!(windows) { ";" } else { ":" };
    let cp = classpath.iter().map(|p| p.display().to_string()).collect::<Vec<_>>().join(sep);
    let game_assets = virtual_assets.clone().unwrap_or(assets_root.clone());
    let vars: HashMap<&str, String> = HashMap::from([
        ("auth_player_name", s.player.name.clone()),
        ("version_name", id.to_string()),
        ("game_directory", s.game_dir.display().to_string()),
        ("assets_root", assets_root.display().to_string()),
        ("game_assets", game_assets.display().to_string()),
        ("assets_index_name", index_id.clone()),
        ("auth_uuid", s.player.uuid.clone()),
        ("auth_access_token", s.player.token.clone()),
        ("auth_session", s.player.token.clone()),
        ("clientid", String::new()),
        ("auth_xuid", "0".into()),
        ("user_type", if s.player.online { "msa" } else { "legacy" }.into()),
        ("user_properties", "{}".into()),
        ("version_type", "Angel Launcher".into()),
        ("natives_directory", natives_dir.display().to_string()),
        ("launcher_name", "angel-launcher".into()),
        ("launcher_version", env!("CARGO_PKG_VERSION").into()),
        ("classpath", cp),
        ("classpath_separator", sep.into()),
        ("library_directory", libs_dir.display().to_string()),
    ]);
    let fill = |a: &String| -> String {
        let mut out = a.clone();
        for (k, v) in &vars {
            out = out.replace(&format!("${{{k}}}"), v);
        }
        out
    };

    let mut args = vec![format!("-Xmx{}M", s.memory_mb), "-Xms512M".into()];
    if let Some(l) = log_arg {
        args.push(l);
    }
    args.extend(jvm.iter().map(fill));
    args.push(main_class);
    args.extend(game.iter().map(fill));

    Ok(Plan { downloads, asset_index, natives, natives_dir, args, virtual_assets, copy_jar })
}

fn item_from(v: &Value, path: PathBuf) -> Item {
    Item {
        url: v["url"].as_str().unwrap_or("").into(),
        path,
        sha1: v["sha1"].as_str().filter(|s| !s.is_empty()).map(String::from),
        size: v["size"].as_u64(),
        executable: false,
    }
}

fn collect_args(list: &Value, out: &mut Vec<String>) {
    for a in list.as_array().into_iter().flatten() {
        match a {
            Value::String(s) => out.push(s.clone()),
            Value::Object(_) if rules_allow(&a["rules"]) => match &a["value"] {
                Value::String(s) => out.push(s.clone()),
                Value::Array(vs) => out.extend(vs.iter().filter_map(|x| x.as_str().map(String::from))),
                _ => {}
            },
            _ => {}
        }
    }
}

/// Скачивает всё для запуска и распаковывает нативные библиотеки.
pub async fn fetch(http: &reqwest::Client, s: &Setup<'_>, plan: &Plan, on: &(impl Fn(Stage) + Sync)) -> Result<(), String> {
    on(Stage::plain("files"));
    download::all(http, plan.downloads.clone(), |p| on(Stage::with("files", p))).await?;

    if let Some(index) = &plan.asset_index {
        download::all(http, vec![index.clone()], |_| {}).await?;
        let idx = read_json(&index.path).ok_or("asset index")?;
        let objects = s.root.join("assets").join("objects");
        let mut items = Vec::new();
        let mut names = Vec::new();
        for (name, o) in idx["objects"].as_object().into_iter().flatten() {
            let Some(hash) = o["hash"].as_str().filter(|h| h.len() == 40 && h.chars().all(|c| c.is_ascii_hexdigit())) else {
                continue;
            };
            let path = objects.join(&hash[..2]).join(hash);
            items.push(Item {
                url: format!("{}{}/{hash}", s.urls.resources, &hash[..2]),
                path: path.clone(),
                sha1: Some(hash.to_string()),
                size: o["size"].as_u64(),
                executable: false,
            });
            names.push((name.clone(), path));
        }
        download::all(http, items, |p| on(Stage::with("assets", p))).await?;
        // Очень старые версии читают файлы по именам, а не по хешам.
        let copy_to = if idx["map_to_resources"] == true {
            Some(s.game_dir.join("resources"))
        } else if idx["virtual"] == true {
            plan.virtual_assets.clone()
        } else {
            None
        };
        if let Some(dir) = copy_to {
            for (name, from) in names {
                if let Some(to) = safe_join(&dir, &name) {
                    if !to.exists() {
                        if let Some(p) = to.parent() {
                            let _ = std::fs::create_dir_all(p);
                        }
                        let _ = std::fs::copy(&from, &to);
                    }
                }
            }
        }
    }

    if let Some((from, to)) = &plan.copy_jar {
        let same = std::fs::metadata(from).ok().map(|m| m.len()) == std::fs::metadata(to).ok().map(|m| m.len());
        if !same {
            std::fs::copy(from, to).map_err(|e| e.to_string())?;
        }
    }

    on(Stage::plain("natives"));
    std::fs::create_dir_all(&plan.natives_dir).map_err(|e| e.to_string())?;
    for (jar, exclude) in &plan.natives {
        extract_natives(jar, &plan.natives_dir, exclude).map_err(|e| e.to_string())?;
    }
    std::fs::create_dir_all(s.game_dir).map_err(|e| e.to_string())?;
    Ok(())
}

fn extract_natives(jar: &Path, to: &Path, exclude: &[String]) -> std::io::Result<()> {
    let mut zip = zip::ZipArchive::new(std::fs::File::open(jar)?)?;
    for i in 0..zip.len() {
        let mut f = zip.by_index(i)?;
        let name = f.name().map(|n| n.to_string()).unwrap_or_default();
        if f.is_dir() || exclude.iter().any(|e| name.starts_with(e)) {
            continue;
        }
        let Some(rel) = f.enclosed_name() else { continue };
        let out = to.join(rel);
        if let Some(p) = out.parent() {
            std::fs::create_dir_all(p)?;
        }
        let mut w = std::fs::File::create(&out)?;
        std::io::copy(&mut f, &mut w)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn argfile_quotes_paths() {
        let text = argfile_text(&["-cp".into(), r"C:\Users\A B\x.jar".into(), "say \"hi\"".into()]);
        assert_eq!(text, "\"-cp\"\n\"C:\\\\Users\\\\A B\\\\x.jar\"\n\"say \\\"hi\\\"\"");
    }
    use serde_json::json;

    #[test]
    fn maven_paths() {
        assert_eq!(maven_path("net.fabricmc:fabric-loader:0.16.9").unwrap(), "net/fabricmc/fabric-loader/0.16.9/fabric-loader-0.16.9.jar");
        assert_eq!(maven_path("org.lwjgl:lwjgl:3.3.3:natives-windows").unwrap(), "org/lwjgl/lwjgl/3.3.3/lwjgl-3.3.3-natives-windows.jar");
        assert_eq!(maven_path("a.b:c:1@zip").unwrap(), "a/b/c/1/c-1.zip");
        assert!(maven_path("a:b").is_none());
        assert!(maven_path("a:..:1").is_none());
        assert_eq!(lib_key("org.ow2.asm:asm:9.7"), "org.ow2.asm:asm");
        assert_eq!(lib_key("org.lwjgl:lwjgl:3.3.3:natives-linux"), "org.lwjgl:lwjgl:natives-linux");
    }

    #[test]
    fn rules() {
        assert!(rules_allow(&Value::Null));
        let only_ours = json!([{"action": "allow", "os": {"name": os_name()}}]);
        let only_other = json!([{"action": "allow", "os": {"name": "plan9"}}]);
        let not_ours = json!([{"action": "allow"}, {"action": "disallow", "os": {"name": os_name()}}]);
        let demo = json!([{"action": "allow", "features": {"is_demo_user": true}}]);
        assert!(rules_allow(&only_ours));
        assert!(!rules_allow(&only_other));
        assert!(!rules_allow(&not_ours));
        assert!(!rules_allow(&demo));
    }

    #[test]
    fn neoforge_versions() {
        assert_eq!(neo_prefix("1.21.4").unwrap(), "21.4.");
        assert_eq!(neo_prefix("1.21").unwrap(), "21.0.");
        assert_eq!(neo_prefix("26.4.1").unwrap(), "26.4.1.");
        assert_eq!(neo_prefix("26.4").unwrap(), "26.4.0.");
        assert!(neo_prefix("25w14a").is_none());
        let list: Vec<String> = ["21.4.9", "21.4.10", "21.4.11-beta", "21.40.1", "26.4.1.3-beta", "26.4.1.2-beta"].map(String::from).to_vec();
        assert_eq!(pick_neoforge(&list, "1.21.4").unwrap(), "21.4.10");
        assert_eq!(pick_neoforge(&list, "26.4.1").unwrap(), "26.4.1.3-beta");
        assert_eq!(pick_neoforge(&list, "1.20.1"), None);
    }

    fn write(root: &Path, id: &str, v: Value) {
        let p = version_json_path(root, id);
        std::fs::create_dir_all(p.parent().unwrap()).unwrap();
        std::fs::write(p, v.to_string()).unwrap();
    }

    #[test]
    fn plan_merges_loader_with_game() {
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path();
        write(root, "1.21.4", json!({
            "id": "1.21.4", "mainClass": "net.minecraft.client.main.Main",
            "assetIndex": {"id": "19", "url": "http://x/19.json", "sha1": "aa", "size": 1},
            "downloads": {"client": {"url": "http://x/client.jar", "sha1": "bb", "size": 2}},
            "libraries": [
                {"name": "org.ow2.asm:asm:9.0", "downloads": {"artifact": {"path": "org/ow2/asm/asm/9.0/asm-9.0.jar", "url": "http://x/asm9.0", "sha1": "cc", "size": 3}}},
                {"name": "x:mac-only:1", "rules": [{"action": "allow", "os": {"name": "plan9"}}], "downloads": {"artifact": {"path": "x/mac-only/1/mac-only-1.jar", "url": "u", "sha1": "s", "size": 1}}}
            ],
            "arguments": {
                "jvm": ["-Djava.library.path=${natives_directory}", "-cp", "${classpath}"],
                "game": ["--username", "${auth_player_name}", "--uuid", "${auth_uuid}", "--userType", "${user_type}",
                         {"rules": [{"action": "allow", "features": {"is_demo_user": true}}], "value": "--demo"}]
            },
            "logging": {"client": {"argument": "-Dlog4j.configurationFile=${path}", "file": {"id": "client.xml", "url": "http://x/log", "sha1": "dd", "size": 4}}}
        }));
        write(root, "fabric-loader-1-1.21.4", json!({
            "id": "fabric-loader-1-1.21.4", "inheritsFrom": "1.21.4", "mainClass": "net.fabricmc.loader.impl.launch.knot.KnotClient",
            "arguments": {"jvm": ["-DFabricMcEmu= net.minecraft.client.main.Main "], "game": []},
            "libraries": [
                {"name": "org.ow2.asm:asm:9.7", "url": "https://maven.fabricmc.net/", "sha1": "ee", "size": 5},
                {"name": "net.fabricmc:fabric-loader:1", "url": "https://maven.fabricmc.net"}
            ]
        }));
        let player = Player { name: "Steve".into(), uuid: "u-1".into(), token: "0".into(), online: false };
        let urls = Urls::default();
        let game_dir = root.join("instances/default");
        let s = Setup { root, game_dir: &game_dir, urls: &urls, player: &player, memory_mb: 3072 };
        let p = plan(&s, "fabric-loader-1-1.21.4").unwrap();

        let urls: Vec<&str> = p.downloads.iter().map(|d| d.url.as_str()).collect();
        assert!(urls.contains(&"https://maven.fabricmc.net/org/ow2/asm/asm/9.7/asm-9.7.jar"), "{urls:?}");
        assert!(urls.contains(&"https://maven.fabricmc.net/net/fabricmc/fabric-loader/1/fabric-loader-1.jar"));
        assert!(!urls.contains(&"http://x/asm9.0"), "игровая asm заменена на версию загрузчика");
        assert!(!urls.contains(&"u"), "библиотека для другой системы пропущена");
        assert!(urls.contains(&"http://x/client.jar") && urls.contains(&"http://x/log"));

        let a = &p.args;
        let main = a.iter().position(|x| x == "net.fabricmc.loader.impl.launch.knot.KnotClient").unwrap();
        assert_eq!(a[0], "-Xmx3072M");
        assert!(a[..main].iter().any(|x| x.starts_with("-Dlog4j.configurationFile=") && x.ends_with("client.xml")));
        assert!(a[..main].contains(&"-DFabricMcEmu= net.minecraft.client.main.Main ".to_string()));
        let cp = &a[a.iter().position(|x| x == "-cp").unwrap() + 1];
        assert!(cp.contains("asm-9.7.jar") && cp.ends_with("fabric-loader-1-1.21.4.jar") && !cp.contains("asm-9.0"));
        assert!(p.downloads.iter().any(|d| d.path.ends_with("versions/1.21.4/1.21.4.jar")), "скачивается обычный файл игры");
        assert_eq!(&a[main + 1..], ["--username", "Steve", "--uuid", "u-1", "--userType", "legacy"]);
        assert!(!a.iter().any(|x| x.contains("${")), "все подстановки заполнены: {a:?}");
    }

    #[test]
    fn legacy_version_args_and_natives() {
        let dir = tempfile::tempdir().unwrap();
        let root = dir.path();
        write(root, "1.12.2", json!({
            "id": "1.12.2", "mainClass": "net.minecraft.client.main.Main",
            "minecraftArguments": "--username ${auth_player_name} --assetsDir ${assets_root} --userType ${user_type}",
            "assetIndex": {"id": "1.12", "url": "u", "sha1": "s", "size": 1},
            "libraries": [{
                "name": "org.lwjgl.lwjgl:lwjgl-platform:2.9.4",
                "natives": {"linux": "natives-linux", "osx": "natives-osx", "windows": "natives-windows"},
                "extract": {"exclude": ["META-INF/"]},
                "downloads": {"classifiers": {
                    "natives-linux": {"path": "l/n-linux.jar", "url": "http://x/l", "sha1": "a", "size": 1},
                    "natives-osx": {"path": "l/n-osx.jar", "url": "http://x/o", "sha1": "a", "size": 1},
                    "natives-windows": {"path": "l/n-windows.jar", "url": "http://x/w", "sha1": "a", "size": 1}
                }}
            }]
        }));
        let player = Player { name: "Alex".into(), uuid: "u".into(), token: "t".into(), online: true };
        let urls = Urls::default();
        let gd = root.join("g");
        let p = plan(&Setup { root, game_dir: &gd, urls: &urls, player: &player, memory_mb: 2048 }, "1.12.2").unwrap();
        assert_eq!(p.natives.len(), 1);
        assert!(p.natives[0].0.ends_with(format!("n-{}.jar", if os_name() == "osx" { "osx" } else { os_name() })));
        let cp_at = p.args.iter().position(|x| x == "-cp").unwrap();
        assert!(p.args[cp_at - 1].starts_with("-Djava.library.path="));
        assert!(!p.args[cp_at + 1].contains("n-"), "нативные jar не в classpath");
        assert!(p.args.ends_with(&["--username".into(), "Alex".into(), "--assetsDir".into(), root.join("assets").display().to_string(), "--userType".into(), "msa".into()]));
    }

    #[test]
    fn natives_extract_skips_meta_inf_and_escapes() {
        let dir = tempfile::tempdir().unwrap();
        let jar = dir.path().join("n.jar");
        {
            let mut w = zip::ZipWriter::new(std::fs::File::create(&jar).unwrap());
            let o: zip::write::SimpleFileOptions = Default::default();
            for (n, d) in [("liblwjgl.so", "so"), ("META-INF/MANIFEST.MF", "m"), ("../evil", "x")] {
                w.start_file(n, o).unwrap();
                std::io::Write::write_all(&mut w, d.as_bytes()).unwrap();
            }
            w.finish().unwrap();
        }
        let out = dir.path().join("out");
        std::fs::create_dir_all(&out).unwrap();
        extract_natives(&jar, &out, &["META-INF/".into()]).unwrap();
        assert!(out.join("liblwjgl.so").exists());
        assert!(!out.join("META-INF").exists());
        assert!(!dir.path().join("evil").exists());
    }
}

/// Настоящие серверы. Запуск вручную:
/// ANGEL_ROOT=/путь cargo test --lib real_install -- --ignored --nocapture
/// Ставит игру 1.21.4 с каждым загрузчиком и пишет команды запуска в $ANGEL_ROOT/cmd-<загрузчик>.txt.
#[cfg(test)]
mod real {
    use super::*;

    #[tokio::test]
    #[ignore]
    async fn real_install() {
        let root = PathBuf::from(std::env::var("ANGEL_ROOT").expect("ANGEL_ROOT"));
        let mc = std::env::var("ANGEL_MC").unwrap_or("1.21.4".into());
        let http = reqwest::Client::new();
        let urls = Urls::default();
        let need = crate::java::required(&http, &urls.manifest, &mc).await.unwrap();
        let java = crate::java::ensure(&http, crate::java::RUNTIMES, &root.join("runtimes"), &need, |_| {}).await.unwrap();
        let java = PathBuf::from(java.path);
        let only = std::env::var("ANGEL_LOADER").ok();
        for loader in [Loader::Vanilla, Loader::Fabric, Loader::Forge, Loader::NeoForge] {
            let name = loader.name().to_lowercase();
            if only.as_deref().is_some_and(|o| o != name) {
                continue;
            }
            let t = std::time::Instant::now();
            let id = install(&http, &urls, &root.join("mc"), &mc, loader, &java, &|_| {}).await.unwrap();
            let player = Player { name: "Angel_Test".into(), uuid: crate::offline::offline_uuid("Angel_Test"), token: "0".into(), online: false };
            let gd = root.join("instances").join(&name);
            let s = Setup { root: &root.join("mc"), game_dir: &gd, urls: &urls, player: &player, memory_mb: 2048 };
            let p = plan(&s, &id).unwrap();
            fetch(&http, &s, &p, &|_| {}).await.unwrap();
            println!("{name}: {id} ready in {:?}", t.elapsed());
            let mut cmd = vec![java.display().to_string()];
            cmd.extend(p.args.clone());
            std::fs::write(root.join(format!("cmd-{name}.txt")), cmd.join("\n")).unwrap();
        }
    }
}
