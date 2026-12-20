//! Java для Minecraft: лаунчер сам узнаёт, какая Java нужна версии игры,
//! и скачивает её с серверов Mojang (та же сборка, что ставит официальный лаунчер).
//!
//! 1. В описании версии (version.json) есть поле javaVersion: компонент и номер Java.
//!    У старых версий его нет: им нужна Java 8 (компонент jre-legacy).
//! 2. В общем списке Java от Mojang (all.json) по платформе и компоненту находим
//!    манифест: список файлов с размером, SHA-1 и адресом.
//! 3. Скачиваем каждый файл, проверяем SHA-1 и кладём в папку runtimes/<компонент>.
//!    Готовая Java помечается файлом .angel-ok, повторно она не скачивается.

use serde::Serialize;
use serde_json::Value;
use sha1::{Digest, Sha1};
use std::path::{Component, Path, PathBuf};

pub const VERSION_MANIFEST: &str = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json";
pub const RUNTIMES: &str =
    "https://launchermeta.mojang.com/v1/products/java-runtime/2ec0cc96c44e5a76b9c8b7c39df7210883d12871/all.json";
const PARALLEL: usize = 8;
const MARKER: &str = ".angel-ok";

/// Какая Java нужна версии игры.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct JavaNeed {
    pub component: String,
    pub major: u32,
}

/// Готовая Java на диске.
#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct JavaReady {
    pub component: String,
    pub major: u32,
    pub version: String,
    pub path: String,
    pub downloaded: bool,
}

/// Ход скачивания для полоски в окне.
#[derive(Debug, Clone, Copy, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Progress {
    pub done_bytes: u64,
    pub total_bytes: u64,
    pub files: usize,
    pub total_files: usize,
}

/// Название платформы так, как его пишет Mojang в all.json.
pub fn platform() -> Option<&'static str> {
    let (os, arch) = (std::env::consts::OS, std::env::consts::ARCH);
    Some(match (os, arch) {
        ("windows", "x86_64") => "windows-x64",
        ("windows", "aarch64") => "windows-arm64",
        ("windows", "x86") => "windows-x86",
        ("linux", "x86_64") => "linux",
        ("linux", "x86") => "linux-i386",
        ("macos", "x86_64") => "mac-os",
        ("macos", "aarch64") => "mac-os-arm64",
        _ => return None,
    })
}

/// Путь к программе java внутри папки Java.
pub fn java_exe(dir: &Path) -> PathBuf {
    if cfg!(windows) {
        dir.join("bin").join("javaw.exe")
    } else if cfg!(target_os = "macos") {
        dir.join("jre.bundle/Contents/Home/bin/java")
    } else {
        dir.join("bin").join("java")
    }
}

fn err_net(e: reqwest::Error) -> String {
    crate::trf!("Нет связи с серверами Mojang: {e}", "Cannot reach Mojang servers: {e}")
}

async fn get_json(http: &reqwest::Client, url: &str) -> Result<Value, String> {
    let resp = http.get(url).send().await.map_err(err_net)?;
    if !resp.status().is_success() {
        let code = resp.status().as_u16();
        return Err(crate::trf!("Сервер Mojang ответил ошибкой {code}.", "Mojang server returned error {code}."));
    }
    resp.json().await.map_err(err_net)
}

/// Узнаёт, какая Java нужна версии `version` (например, 1.21.4).
pub async fn required(http: &reqwest::Client, manifest_url: &str, version: &str) -> Result<JavaNeed, String> {
    let manifest = get_json(http, manifest_url).await?;
    let url = manifest["versions"]
        .as_array()
        .into_iter()
        .flatten()
        .find(|v| v["id"] == version)
        .and_then(|v| v["url"].as_str())
        .ok_or_else(|| crate::trf!("Версия {version} не найдена у Mojang.", "Version {version} was not found at Mojang."))?
        .to_owned();
    let info = get_json(http, &url).await?;
    Ok(need_from_version_json(&info))
}

pub fn need_from_version_json(info: &Value) -> JavaNeed {
    match (info["javaVersion"]["component"].as_str(), info["javaVersion"]["majorVersion"].as_u64()) {
        (Some(c), Some(m)) => JavaNeed { component: c.to_owned(), major: m as u32 },
        // Версии до 1.17 не пишут, какая Java нужна: официальный лаунчер берёт Java 8.
        _ => JavaNeed { component: "jre-legacy".into(), major: 8 },
    }
}

/// Имя компонента идёт в путь к папке, поэтому только безопасные символы.
fn safe_name(s: &str) -> bool {
    !s.is_empty() && s.len() < 64 && s.chars().all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_')
}

/// Путь файла из манифеста: только вниз по папке Java, без `..` и абсолютных путей.
fn safe_rel(p: &str) -> Option<PathBuf> {
    let path = Path::new(p);
    if p.is_empty() || p.contains('\\') || !path.components().all(|c| matches!(c, Component::Normal(_))) {
        return None;
    }
    Some(path.to_path_buf())
}

/// Ссылка `rel -> target` (target относительно папки ссылки) не выходит за папку Java.
#[cfg_attr(not(unix), allow(dead_code))]
fn link_stays_inside(rel: &Path, target: &str) -> bool {
    let t = Path::new(target);
    if target.is_empty() || t.is_absolute() || target.contains('\\') {
        return false;
    }
    let mut depth = rel.components().count() as i64 - 1;
    for c in t.components() {
        match c {
            Component::Normal(_) => depth += 1,
            Component::ParentDir => depth -= 1,
            Component::CurDir => {}
            _ => return false,
        }
        if depth < 0 {
            return false;
        }
    }
    true
}

fn sha1_hex(data: &[u8]) -> String {
    Sha1::digest(data).iter().map(|b| format!("{b:02x}")).collect()
}

struct FileJob {
    rel: PathBuf,
    url: String,
    sha1: String,
    size: u64,
    executable: bool,
}

/// Проверяет, что нужная Java есть, и при необходимости скачивает её в `runtimes_dir`.
pub async fn ensure(
    http: &reqwest::Client,
    runtimes_url: &str,
    runtimes_dir: &Path,
    need: &JavaNeed,
    on_progress: impl Fn(Progress),
) -> Result<JavaReady, String> {
    if !safe_name(&need.component) {
        return Err(crate::lang::tr("Странное имя Java в описании версии.", "Unexpected Java name in the version info.").into());
    }
    let platform = platform().ok_or(crate::lang::tr(
        "Для этого компьютера у Mojang нет Java.",
        "Mojang has no Java for this computer.",
    ))?;
    let dir = runtimes_dir.join(&need.component);
    let exe = java_exe(&dir);

    let all = match get_json(http, runtimes_url).await {
        Ok(v) => v,
        // Нет интернета, но Java уже скачана раньше: играем на ней.
        Err(_) if exe.exists() && dir.join(MARKER).exists() => {
            return Ok(JavaReady {
                component: need.component.clone(),
                major: need.major,
                version: String::new(),
                path: exe.display().to_string(),
                downloaded: false,
            })
        }
        Err(e) => return Err(e),
    };
    // На ARM у Mojang нет старых Java 8 и 17: тогда берём x64, она работает через эмуляцию.
    let fallback = match platform {
        "windows-arm64" => Some("windows-x64"),
        "mac-os-arm64" => Some("mac-os"),
        _ => None,
    };
    let entry = [Some(platform), fallback]
        .into_iter()
        .flatten()
        .find_map(|p| all[p][&need.component].as_array().and_then(|a| a.first()).cloned())
        .ok_or_else(|| {
            crate::trf!(
                "Для этого компьютера у Mojang нет Java {}.",
                "Mojang has no Java {} for this computer.",
                need.major
            )
        })?;
    let version = entry["version"]["name"].as_str().unwrap_or("").to_owned();
    let manifest_sha1 = entry["manifest"]["sha1"].as_str().unwrap_or("").to_owned();
    let manifest_url = entry["manifest"]["url"].as_str().ok_or("manifest url")?.to_owned();

    // Уже скачана эта же сборка: ничего не делаем.
    let marker = dir.join(MARKER);
    if exe.exists() && std::fs::read_to_string(&marker).ok().as_deref() == Some(manifest_sha1.as_str()) {
        return Ok(JavaReady {
            component: need.component.clone(),
            major: need.major,
            version,
            path: exe.display().to_string(),
            downloaded: false,
        });
    }

    let bytes = http.get(&manifest_url).send().await.map_err(err_net)?.bytes().await.map_err(err_net)?;
    if !manifest_sha1.is_empty() && sha1_hex(&bytes) != manifest_sha1 {
        return Err(crate::lang::tr("Список файлов Java повреждён. Попробуйте ещё раз.", "The Java file list is damaged. Please try again.").into());
    }
    let manifest: Value = serde_json::from_slice(&bytes).map_err(|e| e.to_string())?;
    let files = manifest["files"].as_object().ok_or("manifest files")?;

    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let _ = std::fs::remove_file(&marker);

    let mut jobs = Vec::new();
    let mut links = Vec::new();
    for (name, f) in files {
        let rel = safe_rel(name).ok_or_else(|| crate::trf!("Опасный путь в списке файлов Java: {name}", "Unsafe path in the Java file list: {name}"))?;
        match f["type"].as_str() {
            Some("directory") => std::fs::create_dir_all(dir.join(&rel)).map_err(|e| e.to_string())?,
            Some("file") => {
                let raw = &f["downloads"]["raw"];
                jobs.push(FileJob {
                    rel,
                    url: raw["url"].as_str().unwrap_or("").to_owned(),
                    sha1: raw["sha1"].as_str().unwrap_or("").to_owned(),
                    size: raw["size"].as_u64().unwrap_or(0),
                    executable: f["executable"].as_bool().unwrap_or(false),
                });
            }
            Some("link") => links.push((rel, f["target"].as_str().unwrap_or("").to_owned())),
            _ => {}
        }
    }

    let total_bytes: u64 = jobs.iter().map(|j| j.size).sum();
    let total_files = jobs.len();
    let mut p = Progress { done_bytes: 0, total_bytes, files: 0, total_files };
    on_progress(p);

    let mut set = tokio::task::JoinSet::new();
    let mut queue = jobs.into_iter();
    loop {
        while set.len() < PARALLEL {
            let Some(job) = queue.next() else { break };
            set.spawn(fetch_file(http.clone(), dir.clone(), job));
        }
        let Some(res) = set.join_next().await else { break };
        let size = res.map_err(|e| e.to_string())??;
        p.done_bytes += size;
        p.files += 1;
        on_progress(p);
    }

    // Ссылки встречаются в Java для Linux и macOS.
    #[cfg(unix)]
    for (rel, target) in links {
        let to = Path::new(&target);
        if !link_stays_inside(&rel, &target) {
            continue;
        }
        let at = dir.join(&rel);
        let _ = std::fs::remove_file(&at);
        if let Some(parent) = at.parent() {
            std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        std::os::unix::fs::symlink(to, &at).map_err(|e| e.to_string())?;
    }
    #[cfg(not(unix))]
    let _ = links;

    if !exe.exists() {
        return Err(crate::lang::tr("Java скачалась, но программы java в ней нет.", "Java was downloaded, but it has no java program.").into());
    }
    std::fs::write(&marker, &manifest_sha1).map_err(|e| e.to_string())?;
    Ok(JavaReady {
        component: need.component.clone(),
        major: need.major,
        version,
        path: exe.display().to_string(),
        downloaded: true,
    })
}

async fn fetch_file(http: reqwest::Client, dir: PathBuf, job: FileJob) -> Result<u64, String> {
    let at = dir.join(&job.rel);
    // Файл уже есть и совпадает: не качаем заново (например, после обрыва).
    if let Ok(old) = tokio::fs::read(&at).await {
        if sha1_hex(&old) == job.sha1 {
            return Ok(job.size);
        }
    }
    let mut last = String::new();
    for _ in 0..3 {
        match http.get(&job.url).send().await.and_then(|r| r.error_for_status()) {
            Ok(r) => match r.bytes().await {
                Ok(data) if sha1_hex(&data) == job.sha1 => {
                    if let Some(parent) = at.parent() {
                        tokio::fs::create_dir_all(parent).await.map_err(|e| e.to_string())?;
                    }
                    tokio::fs::write(&at, &data).await.map_err(|e| e.to_string())?;
                    #[cfg(unix)]
                    if job.executable {
                        use std::os::unix::fs::PermissionsExt;
                        let _ = std::fs::set_permissions(&at, std::fs::Permissions::from_mode(0o755));
                    }
                    #[cfg(not(unix))]
                    let _ = job.executable;
                    return Ok(job.size);
                }
                Ok(_) => last = crate::lang::tr("контрольная сумма не совпала", "checksum mismatch").into(),
                Err(e) => last = e.to_string(),
            },
            Err(e) => last = e.to_string(),
        }
    }
    Err(crate::trf!(
        "Не удалось скачать файл Java {}: {last}",
        "Could not download Java file {}: {last}",
        job.rel.display()
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn need_from_version_info() {
        let new = json!({"javaVersion": {"component": "java-runtime-delta", "majorVersion": 21}});
        assert_eq!(need_from_version_json(&new), JavaNeed { component: "java-runtime-delta".into(), major: 21 });
        assert_eq!(need_from_version_json(&json!({"id": "1.12.2"})), JavaNeed { component: "jre-legacy".into(), major: 8 });
    }

    #[test]
    fn unsafe_paths_rejected() {
        assert!(safe_rel("bin/java.exe").is_some());
        for bad in ["../evil", "/etc/passwd", "bin/../../x", "C:\\Windows", ""] {
            assert!(safe_rel(bad).is_none(), "{bad}");
        }
        assert!(safe_name("java-runtime-delta") && !safe_name("../x") && !safe_name("a/b"));
        assert!(link_stays_inside(Path::new("legal/LICENSE"), "../lib/libjava"));
        assert!(!link_stays_inside(Path::new("legal/LICENSE"), "../../outside"));
        assert!(!link_stays_inside(Path::new("x"), "/etc/passwd"));
    }

    #[test]
    fn sha1_matches_known_value() {
        assert_eq!(sha1_hex(b"abc"), "a9993e364706816aba3e25717850c26c9cd0d89d");
    }

    /// Подставной сервер Mojang: список версий, version.json, all.json, манифест и файлы.
    async fn fake_mojang(server: &mut mockito::ServerGuard, exe_name: &str) -> (String, Vec<mockito::Mock>) {
        let url = server.url();
        let java = b"fake java binary".to_vec();
        let lib = b"fake library".to_vec();
        let manifest = json!({"files": {
            "bin": {"type": "directory"},
            exe_name: {"type": "file", "executable": true, "downloads": {"raw": {"sha1": sha1_hex(&java), "size": java.len(), "url": format!("{url}/f/java")}}},
            "lib/libjava": {"type": "file", "executable": false, "downloads": {"raw": {"sha1": sha1_hex(&lib), "size": lib.len(), "url": format!("{url}/f/lib")}}},
            "legal/LICENSE": {"type": "link", "target": "../lib/libjava"},
        }})
        .to_string();
        let all = json!({ platform().unwrap(): {
            "java-runtime-delta": [{"manifest": {"sha1": sha1_hex(manifest.as_bytes()), "size": manifest.len(), "url": format!("{url}/manifest.json")}, "version": {"name": "21.0.7", "released": "2025-01-01"}}],
        }});
        let mut mocks = vec![
            server.mock("GET", "/versions.json").with_body(json!({"versions": [{"id": "1.21.4", "url": format!("{url}/v/1.21.4.json")}]}).to_string()).create_async().await,
            server.mock("GET", "/v/1.21.4.json").with_body(json!({"javaVersion": {"component": "java-runtime-delta", "majorVersion": 21}}).to_string()).create_async().await,
            server.mock("GET", "/all.json").with_body(all.to_string()).expect_at_least(1).create_async().await,
            server.mock("GET", "/manifest.json").with_body(manifest).expect(1).create_async().await,
        ];
        mocks.push(server.mock("GET", "/f/java").with_body(java).expect(1).create_async().await);
        mocks.push(server.mock("GET", "/f/lib").with_body(lib).expect(1).create_async().await);
        (url, mocks)
    }

    #[tokio::test]
    async fn downloads_once_then_reuses() {
        let mut server = mockito::Server::new_async().await;
        let rel = java_exe(Path::new("")).display().to_string().replace('\\', "/");
        let (url, mocks) = fake_mojang(&mut server, &rel).await;
        let http = reqwest::Client::new();
        let dir = tempfile::tempdir().unwrap();

        let need = required(&http, &format!("{url}/versions.json"), "1.21.4").await.unwrap();
        assert_eq!(need.major, 21);

        let seen = std::sync::Mutex::new(Vec::new());
        let ready = ensure(&http, &format!("{url}/all.json"), dir.path(), &need, |p| seen.lock().unwrap().push(p)).await.unwrap();
        assert!(ready.downloaded);
        assert_eq!(ready.version, "21.0.7");
        let exe = java_exe(&dir.path().join("java-runtime-delta"));
        assert_eq!(std::fs::read(&exe).unwrap(), b"fake java binary");
        let last = *seen.lock().unwrap().last().unwrap();
        assert_eq!((last.files, last.total_files, last.done_bytes), (2, 2, last.total_bytes));
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            assert_eq!(std::fs::metadata(&exe).unwrap().permissions().mode() & 0o111, 0o111);
            assert_eq!(std::fs::read(dir.path().join("java-runtime-delta/legal/LICENSE")).unwrap(), b"fake library");
        }

        // Второй раз только сверяется список, файлы не качаются (expect(1) выше).
        let again = ensure(&http, &format!("{url}/all.json"), dir.path(), &need, |_| {}).await.unwrap();
        assert!(!again.downloaded);
        for m in mocks {
            m.assert_async().await;
        }
    }

    #[tokio::test]
    async fn broken_file_is_an_error() {
        let mut server = mockito::Server::new_async().await;
        let url = server.url();
        let manifest = json!({"files": {"bin/java": {"type": "file", "downloads": {"raw": {"sha1": "0000", "size": 3, "url": format!("{url}/f")}}}}}).to_string();
        let all = json!({ platform().unwrap(): {"jre-legacy": [{"manifest": {"sha1": sha1_hex(manifest.as_bytes()), "url": format!("{url}/m")}, "version": {"name": "8"}}]}});
        server.mock("GET", "/all").with_body(all.to_string()).create_async().await;
        server.mock("GET", "/m").with_body(manifest).create_async().await;
        let file = server.mock("GET", "/f").with_body("bad").expect(3).create_async().await;
        let dir = tempfile::tempdir().unwrap();
        let need = JavaNeed { component: "jre-legacy".into(), major: 8 };
        let err = ensure(&reqwest::Client::new(), &format!("{url}/all"), dir.path(), &need, |_| {}).await.unwrap_err();
        assert!(err.contains("контрольная сумма"), "{err}");
        file.assert_async().await;
    }

    #[tokio::test]
    async fn path_escape_in_manifest_is_refused() {
        let mut server = mockito::Server::new_async().await;
        let url = server.url();
        let manifest = json!({"files": {"../../evil.txt": {"type": "file", "downloads": {"raw": {"sha1": "x", "size": 1, "url": format!("{url}/f")}}}}}).to_string();
        let all = json!({ platform().unwrap(): {"jre-legacy": [{"manifest": {"sha1": sha1_hex(manifest.as_bytes()), "url": format!("{url}/m")}, "version": {"name": "8"}}]}});
        server.mock("GET", "/all").with_body(all.to_string()).create_async().await;
        server.mock("GET", "/m").with_body(manifest).create_async().await;
        let dir = tempfile::tempdir().unwrap();
        let need = JavaNeed { component: "jre-legacy".into(), major: 8 };
        let err = ensure(&reqwest::Client::new(), &format!("{url}/all"), &dir.path().join("rt"), &need, |_| {}).await.unwrap_err();
        assert!(err.contains("Опасный путь"), "{err}");
        assert!(!dir.path().join("evil.txt").exists());
    }
}

/// Настоящие серверы Mojang. Запуск вручную: cargo test --lib real_mojang -- --ignored
#[cfg(test)]
mod real {
    use super::*;

    #[tokio::test]
    #[ignore]
    async fn real_mojang() {
        let http = reqwest::Client::new();
        let old = required(&http, VERSION_MANIFEST, "1.12.2").await.unwrap();
        let mid = required(&http, VERSION_MANIFEST, "1.18.2").await.unwrap();
        let new = required(&http, VERSION_MANIFEST, "1.21.4").await.unwrap();
        println!("1.12.2 -> {old:?}\n1.18.2 -> {mid:?}\n1.21.4 -> {new:?}");
        let dir = tempfile::tempdir().unwrap();
        let last = std::sync::Mutex::new(None);
        let t = std::time::Instant::now();
        let ready = ensure(&http, RUNTIMES, dir.path(), &new, |p| *last.lock().unwrap() = Some(p)).await.unwrap();
        println!("{ready:?} in {:?}, {:?}", t.elapsed(), last.lock().unwrap());
        let out = std::process::Command::new(&ready.path).arg("-version").output().unwrap();
        println!("{}", String::from_utf8_lossy(&out.stderr));
        assert!(out.status.success());
        let again = ensure(&http, RUNTIMES, dir.path(), &new, |_| {}).await.unwrap();
        assert!(!again.downloaded);
    }
}
