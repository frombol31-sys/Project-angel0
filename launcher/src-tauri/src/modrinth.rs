// Поиск и установка модов с Modrinth (https://modrinth.com).
// Открытый API без ключа: https://docs.modrinth.com/api/
//
// Лаунчер ищет только моды, подходящие к версии игры и загрузчику сборки,
// скачивает файл с cdn.modrinth.com, проверяет SHA-1 и кладёт в папку mods.
// Обязательные зависимости (например, Fabric API) ставятся сами.
// Что поставлено через лаунчер, записано в mods/.angel-mods.json.

use crate::download::{self, Item};
use crate::game::Loader;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::path::Path;
use std::sync::Mutex;

pub const API: &str = "https://api.modrinth.com";
const CDN: &str = "https://cdn.modrinth.com/";
const INDEX: &str = ".angel-mods.json";
/// Сколько модов вместе с зависимостями ставится за один раз, не больше.
const MAX_PROJECTS: usize = 25;

/// Чтение и запись списка модов по очереди, чтобы две установки не затёрли друг друга.
static INDEX_LOCK: Mutex<()> = Mutex::new(());

fn loader_tag(loader: Loader) -> Result<&'static str, String> {
    match loader {
        Loader::Fabric => Ok("fabric"),
        Loader::Forge => Ok("forge"),
        Loader::NeoForge => Ok("neoforge"),
        Loader::Vanilla => Err(crate::lang::tr(
            "Сначала выберите внизу загрузчик модов: Fabric, Forge или NeoForge.",
            "Pick a mod loader below first: Fabric, Forge or NeoForge.",
        )
        .into()),
    }
}

fn net_err(e: reqwest::Error) -> String {
    crate::trf!("Нет связи с Modrinth: {e}", "Cannot reach Modrinth: {e}")
}

async fn get_json(http: &reqwest::Client, url: reqwest::Url) -> Result<Value, String> {
    let r = http.get(url).send().await.map_err(net_err)?;
    let code = r.status().as_u16();
    if code == 404 {
        return Err(crate::lang::tr("Мод не найден на Modrinth.", "The mod was not found on Modrinth.").into());
    }
    if code == 429 {
        return Err(crate::lang::tr("Modrinth просит подождать минуту: слишком много запросов.", "Modrinth asks to wait a minute: too many requests.").into());
    }
    if !(200..300).contains(&code) {
        return Err(crate::trf!("Modrinth ответил ошибкой {code}.", "Modrinth returned error {code}."));
    }
    r.json().await.map_err(net_err)
}

fn url(base: &str, path: &str, params: &[(&str, String)]) -> Result<reqwest::Url, String> {
    let full = format!("{base}{path}");
    let u = if params.is_empty() { reqwest::Url::parse(&full) } else { reqwest::Url::parse_with_params(&full, params) };
    u.map_err(|e| e.to_string())
}

/// Id проекта Modrinth: буквы и цифры (или короткое имя с дефисами).
fn safe_project(id: &str) -> bool {
    !id.is_empty() && id.len() <= 64 && id.chars().all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_')
}

/// Имя файла мода: без папок, только .jar.
pub fn safe_file(name: &str) -> bool {
    !name.is_empty()
        && name.len() <= 200
        && !name.starts_with('.')
        && name.to_lowercase().ends_with(".jar")
        && !name.contains(['/', '\\', ':', '\0'])
        && !name.contains("..")
}

// ---------- Поиск ----------

#[derive(Debug, Clone, Serialize, PartialEq)]
#[serde(rename_all = "camelCase")]
pub struct Hit {
    pub id: String,
    pub title: String,
    pub description: String,
    pub author: String,
    /// Только картинки с cdn.modrinth.com, иначе пусто.
    pub icon: Option<String>,
    pub downloads: u64,
    pub installed: bool,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Found {
    pub hits: Vec<Hit>,
    pub total: u64,
}

pub async fn search(
    http: &reqwest::Client,
    base: &str,
    mods_dir: &Path,
    query: &str,
    mc: &str,
    loader: Loader,
    offset: u32,
) -> Result<Found, String> {
    let tag = loader_tag(loader)?;
    let facets = serde_json::json!([["project_type:mod"], [format!("versions:{mc}")], [format!("categories:{tag}")]]);
    // Без запроса показываем самые популярные моды.
    let index = if query.trim().is_empty() { "downloads" } else { "relevance" };
    let u = url(
        base,
        "/v2/search",
        &[
            ("query", query.trim().to_string()),
            ("facets", facets.to_string()),
            ("index", index.into()),
            ("limit", "20".into()),
            ("offset", offset.min(10_000).to_string()),
        ],
    )?;
    let v = get_json(http, u).await?;
    let installed = installed_projects(mods_dir);
    let hits = v["hits"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|h| {
            let id = h["project_id"].as_str()?.to_string();
            let icon = h["icon_url"].as_str().filter(|u| u.starts_with(CDN)).map(String::from);
            Some(Hit {
                installed: installed.contains(&id),
                id,
                title: h["title"].as_str().unwrap_or("").to_string(),
                description: h["description"].as_str().unwrap_or("").to_string(),
                author: h["author"].as_str().unwrap_or("").to_string(),
                icon,
                downloads: h["downloads"].as_u64().unwrap_or(0),
            })
        })
        .collect();
    Ok(Found { hits, total: v["total_hits"].as_u64().unwrap_or(0) })
}

// ---------- Список установленных ----------

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct Entry {
    pub project: String,
    pub title: String,
    pub file: String,
    pub version: String,
}

#[derive(Debug, Default, Serialize, Deserialize)]
struct Index {
    mods: Vec<Entry>,
}

/// Список модов, поставленных через лаунчер. Файлы, которые удалили руками, выпадают.
fn read_index(mods_dir: &Path) -> Index {
    let mut idx: Index = std::fs::read(mods_dir.join(INDEX))
        .ok()
        .and_then(|b| serde_json::from_slice(&b).ok())
        .unwrap_or_default();
    idx.mods.retain(|e| safe_file(&e.file) && mods_dir.join(&e.file).is_file());
    idx
}

fn write_index(mods_dir: &Path, idx: &Index) -> Result<(), String> {
    std::fs::write(mods_dir.join(INDEX), serde_json::to_vec_pretty(idx).unwrap()).map_err(|e| e.to_string())
}

fn installed_projects(mods_dir: &Path) -> std::collections::HashSet<String> {
    read_index(mods_dir).mods.into_iter().map(|e| e.project).collect()
}

/// Мод в папке mods: имя файла и, если он с Modrinth, название.
#[derive(Debug, Serialize, PartialEq)]
#[serde(rename_all = "camelCase")]
pub struct ModFile {
    pub file: String,
    pub title: Option<String>,
    pub project: Option<String>,
}

pub fn list(mods_dir: &Path) -> Vec<ModFile> {
    let idx = read_index(mods_dir);
    let mut out: Vec<ModFile> = std::fs::read_dir(mods_dir)
        .into_iter()
        .flatten()
        .flatten()
        .filter_map(|e| e.file_name().into_string().ok())
        .filter(|n| n.to_lowercase().ends_with(".jar"))
        .map(|file| {
            let e = idx.mods.iter().find(|e| e.file == file);
            ModFile { title: e.map(|e| e.title.clone()), project: e.map(|e| e.project.clone()), file }
        })
        .collect();
    out.sort_by_key(|m| m.title.clone().unwrap_or_else(|| m.file.clone()).to_lowercase());
    out
}

/// Удаляет мод из папки mods (и из списка).
pub fn remove(mods_dir: &Path, file: &str) -> Result<(), String> {
    if !safe_file(file) {
        return Err(crate::lang::tr("Странное имя файла мода.", "Unexpected mod file name.").into());
    }
    let _lock = INDEX_LOCK.lock().unwrap();
    let path = mods_dir.join(file);
    if path.is_file() {
        std::fs::remove_file(&path).map_err(|e| e.to_string())?;
    }
    let mut idx = read_index(mods_dir);
    idx.mods.retain(|e| e.file != file);
    write_index(mods_dir, &idx)
}

// ---------- Установка ----------

/// Подходящая версия мода: файл и обязательные зависимости.
#[derive(Debug, PartialEq)]
struct Pick {
    version: String,
    url: String,
    file: String,
    sha1: String,
    size: u64,
    deps: Vec<String>,
}

/// Из списка версий (новые первыми) берёт новейший релиз, а если релизов нет, новейшую бету.
fn pick_version(versions: &Value) -> Option<Pick> {
    let list = versions.as_array()?;
    let release = list.iter().find(|v| v["version_type"] == "release");
    let v = release.or(list.iter().find(|v| v["version_type"] == "beta")).or(list.first())?;
    let files = v["files"].as_array()?;
    let f = files.iter().find(|f| f["primary"] == true).or(files.first())?;
    let deps = v["dependencies"]
        .as_array()
        .into_iter()
        .flatten()
        .filter(|d| d["dependency_type"] == "required")
        .filter_map(|d| d["project_id"].as_str().map(String::from))
        .collect();
    Some(Pick {
        version: v["version_number"].as_str().unwrap_or("").to_string(),
        url: f["url"].as_str()?.to_string(),
        file: f["filename"].as_str()?.to_string(),
        sha1: f["hashes"]["sha1"].as_str().unwrap_or("").to_string(),
        size: f["size"].as_u64().unwrap_or(0),
        deps,
    })
}

async fn project_title(http: &reqwest::Client, base: &str, id: &str) -> Result<String, String> {
    let v = get_json(http, url(base, &format!("/v2/project/{id}"), &[])?).await?;
    Ok(v["title"].as_str().unwrap_or(id).to_string())
}

/// Ставит мод и все его обязательные зависимости. Возвращает названия поставленных модов.
pub async fn install(
    http: &reqwest::Client,
    base: &str,
    mods_dir: &Path,
    project: &str,
    mc: &str,
    loader: Loader,
) -> Result<Vec<String>, String> {
    let tag = loader_tag(loader)?;
    if !safe_project(project) {
        return Err(crate::lang::tr("Странный id мода.", "Unexpected mod id.").into());
    }
    std::fs::create_dir_all(mods_dir).map_err(|e| e.to_string())?;
    let already = installed_projects(mods_dir);

    let mut queue = vec![project.to_string()];
    let mut seen = std::collections::HashSet::new();
    let mut plan: Vec<(Entry, Item)> = Vec::new();
    while let Some(id) = queue.pop() {
        if !seen.insert(id.clone()) {
            continue;
        }
        // Зависимость уже стоит: не трогаем. Сам выбранный мод переустанавливаем (обновление).
        if id != project && already.contains(&id) {
            continue;
        }
        if seen.len() > MAX_PROJECTS {
            return Err(crate::lang::tr("У мода слишком много зависимостей.", "The mod has too many dependencies.").into());
        }
        if !safe_project(&id) {
            continue;
        }
        let u = url(
            base,
            &format!("/v2/project/{id}/version"),
            &[("loaders", format!("[\"{tag}\"]")), ("game_versions", format!("[\"{mc}\"]"))],
        )?;
        let versions = get_json(http, u).await?;
        let title = project_title(http, base, &id).await?;
        let pick = pick_version(&versions).ok_or_else(|| {
            crate::trf!(
                "У мода «{title}» нет версии для Minecraft {mc} на {}.",
                "“{title}” has no version for Minecraft {mc} on {}.",
                loader.name()
            )
        })?;
        if !pick.url.starts_with(CDN) || !safe_file(&pick.file) {
            return Err(crate::trf!("Странный файл у мода «{title}».", "Unexpected file for “{title}”."));
        }
        queue.extend(pick.deps.iter().cloned());
        let item = Item {
            url: pick.url.clone(),
            path: mods_dir.join(&pick.file),
            sha1: (!pick.sha1.is_empty()).then(|| pick.sha1.clone()),
            size: (pick.size > 0).then_some(pick.size),
            executable: false,
        };
        plan.push((Entry { project: id, title, file: pick.file, version: pick.version }, item));
    }

    download::all(http, plan.iter().map(|(_, i)| i.clone()).collect(), |_| {}).await?;

    let _lock = INDEX_LOCK.lock().unwrap();
    let mut idx = read_index(mods_dir);
    for (e, _) in &plan {
        // Старый файл этого же мода (другая версия) удаляем, чтобы не было двух копий.
        for old in idx.mods.iter().filter(|o| o.project == e.project && o.file != e.file) {
            let _ = std::fs::remove_file(mods_dir.join(&old.file));
        }
        idx.mods.retain(|o| o.project != e.project);
        idx.mods.push(e.clone());
    }
    write_index(mods_dir, &idx)?;
    Ok(plan.into_iter().map(|(e, _)| e.title).collect())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn sha1_hex(b: &[u8]) -> String {
        crate::download::sha1_hex(b)
    }

    #[test]
    fn file_names() {
        assert!(safe_file("sodium-fabric-0.6.0+mc1.21.4.jar"));
        assert!(!safe_file("../evil.jar"));
        assert!(!safe_file("a/b.jar"));
        assert!(!safe_file("C:x.jar"));
        assert!(!safe_file("mod.zip"));
        assert!(!safe_file(".angel-mods.json"));
    }

    #[test]
    fn picks_newest_release() {
        let v = json!([
            {"id": "b1", "version_number": "2.0-beta", "version_type": "beta", "files": [{"url": "u", "filename": "b.jar", "primary": true, "size": 1, "hashes": {"sha1": "x"}}], "dependencies": []},
            {"id": "r1", "version_number": "1.5", "version_type": "release",
             "files": [{"url": "s", "filename": "src.jar", "primary": false}, {"url": "m", "filename": "m.jar", "primary": true, "size": 5, "hashes": {"sha1": "h"}}],
             "dependencies": [{"project_id": "P7dR8mSH", "dependency_type": "required"}, {"project_id": "opt", "dependency_type": "optional"}]}
        ]);
        let p = pick_version(&v).unwrap();
        assert_eq!(p.version, "1.5");
        assert_eq!(p.file, "m.jar");
        assert_eq!(p.deps, vec!["P7dR8mSH".to_string()]);
        assert!(pick_version(&json!([])).is_none());
    }

    #[test]
    fn vanilla_has_no_mods() {
        assert!(loader_tag(Loader::Vanilla).is_err());
        assert_eq!(loader_tag(Loader::NeoForge).unwrap(), "neoforge");
    }

    #[tokio::test]
    async fn search_and_install_with_dependency() {
        let mut server = mockito::Server::new_async().await;
        let base = server.url();
        let dir = tempfile::tempdir().unwrap();
        let mods = dir.path().join("mods");

        // Поиск: фильтр по версии и загрузчику, картинка только с CDN.
        let _s = server
            .mock("GET", "/v2/search")
            .match_query(mockito::Matcher::AllOf(vec![
                mockito::Matcher::UrlEncoded("query".into(), "sodium".into()),
                mockito::Matcher::UrlEncoded(
                    "facets".into(),
                    r#"[["project_type:mod"],["versions:1.21.4"],["categories:fabric"]]"#.into(),
                ),
            ]))
            .with_body(json!({"total_hits": 2, "hits": [
                {"project_id": "AANobbMI", "title": "Sodium", "description": "fast", "author": "jellysquid3", "icon_url": "https://cdn.modrinth.com/data/AANobbMI/icon.png", "downloads": 100},
                {"project_id": "other", "title": "Other", "icon_url": "https://evil.example/i.png"}
            ]}).to_string())
            .create_async()
            .await;
        let found = search(&reqwest::Client::new(), &base, &mods, "sodium", "1.21.4", Loader::Fabric, 0).await.unwrap();
        assert_eq!(found.total, 2);
        assert_eq!(found.hits[0].icon.as_deref(), Some("https://cdn.modrinth.com/data/AANobbMI/icon.png"));
        assert_eq!(found.hits[1].icon, None);
        assert!(!found.hits[0].installed);

        // Установка: мод тянет Fabric API. Файлы берутся с "CDN" (адрес подменён для теста).
        let jar_a = b"mod a".to_vec();
        let jar_b = b"fabric api".to_vec();
        let ver = |id: &str, file: &str, body: &[u8], deps: Value| {
            json!([{"id": format!("v-{id}"), "version_number": "1.0", "version_type": "release",
                "files": [{"url": format!("{CDN}{file}"), "filename": file, "primary": true, "size": body.len(), "hashes": {"sha1": sha1_hex(body)}}],
                "dependencies": deps}])
        };
        let _v1 = server
            .mock("GET", "/v2/project/AANobbMI/version")
            .match_query(mockito::Matcher::Any)
            .with_body(ver("a", "sodium.jar", &jar_a, json!([{"project_id": "P7dR8mSH", "dependency_type": "required"}])).to_string())
            .create_async()
            .await;
        let _v2 = server
            .mock("GET", "/v2/project/P7dR8mSH/version")
            .match_query(mockito::Matcher::Any)
            .with_body(ver("b", "fabric-api.jar", &jar_b, json!([])).to_string())
            .create_async()
            .await;
        let _t1 = server.mock("GET", "/v2/project/AANobbMI").with_body(r#"{"title":"Sodium"}"#).create_async().await;
        let _t2 = server.mock("GET", "/v2/project/P7dR8mSH").with_body(r#"{"title":"Fabric API"}"#).create_async().await;
        // Файлы уже лежат (как будто скачаны), чтобы тест не ходил на настоящий CDN.
        std::fs::create_dir_all(&mods).unwrap();
        std::fs::write(mods.join("sodium.jar"), &jar_a).unwrap();
        std::fs::write(mods.join("fabric-api.jar"), &jar_b).unwrap();

        let titles = install(&reqwest::Client::new(), &base, &mods, "AANobbMI", "1.21.4", Loader::Fabric).await.unwrap();
        assert_eq!(titles, vec!["Sodium".to_string(), "Fabric API".to_string()]);
        let l = list(&mods);
        assert_eq!(l.len(), 2);
        assert_eq!(l[0].title.as_deref(), Some("Fabric API"));
        assert!(installed_projects(&mods).contains("AANobbMI"));

        remove(&mods, "sodium.jar").unwrap();
        assert!(!mods.join("sodium.jar").exists());
        assert!(!installed_projects(&mods).contains("AANobbMI"));
        assert!(remove(&mods, "../x.jar").is_err());
    }

    #[tokio::test]
    async fn no_version_for_this_game() {
        let mut server = mockito::Server::new_async().await;
        let _v = server.mock("GET", "/v2/project/abc/version").match_query(mockito::Matcher::Any).with_body("[]").create_async().await;
        let _t = server.mock("GET", "/v2/project/abc").with_body(r#"{"title":"Old Mod"}"#).create_async().await;
        let dir = tempfile::tempdir().unwrap();
        crate::lang::set_english(false);
        let err = install(&reqwest::Client::new(), &server.url(), dir.path(), "abc", "26.4.1", Loader::Forge).await.unwrap_err();
        assert!(err.contains("Old Mod") && err.contains("26.4.1") && err.contains("Forge"), "{err}");
    }
}

/// Проверка на настоящем Modrinth (нужен интернет):
/// ANGEL_MODS=/tmp/mods cargo test --lib real_modrinth -- --ignored --nocapture
#[cfg(test)]
mod real {
    use super::*;

    #[tokio::test]
    #[ignore]
    async fn real_modrinth() {
        let dir = std::path::PathBuf::from(std::env::var("ANGEL_MODS").expect("ANGEL_MODS"));
        let mc = std::env::var("ANGEL_MC").unwrap_or("1.21.4".into());
        let http = reqwest::Client::builder().user_agent("AngelLauncher-test").build().unwrap();
        let found = search(&http, API, &dir, "mod menu", &mc, Loader::Fabric, 0).await.unwrap();
        println!("found {} hits, first: {:?}", found.total, found.hits.first().map(|h| (&h.id, &h.title, &h.icon)));
        let popular = search(&http, API, &dir, "", &mc, Loader::NeoForge, 0).await.unwrap();
        println!("popular on NeoForge: {:?}", popular.hits.iter().take(5).map(|h| &h.title).collect::<Vec<_>>());
        let id = found.hits.iter().find(|h| h.title == "Mod Menu").expect("Mod Menu").id.clone();
        let titles = install(&http, API, &dir, &id, &mc, Loader::Fabric).await.unwrap();
        println!("installed {titles:?}");
        let sodium = search(&http, API, &dir, "sodium", &mc, Loader::Fabric, 0).await.unwrap();
        let sid = sodium.hits.iter().find(|h| h.title == "Sodium").expect("Sodium").id.clone();
        println!("installed {:?}", install(&http, API, &dir, &sid, &mc, Loader::Fabric).await.unwrap());
        println!("list {:?}", list(&dir));
        let again = search(&http, API, &dir, "mod menu", &mc, Loader::Fabric, 0).await.unwrap();
        assert!(again.hits.iter().any(|h| h.id == id && h.installed));
    }
}
