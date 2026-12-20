//! Скачивание многих файлов сразу: по несколько параллельно, с проверкой SHA-1
//! и пропуском файлов, которые уже лежат на диске.

use sha1::{Digest, Sha1};
use std::path::PathBuf;

const PARALLEL: usize = 12;

#[derive(Debug, Clone)]
pub struct Item {
    pub url: String,
    pub path: PathBuf,
    /// Если известен, файл проверяется после скачивания.
    pub sha1: Option<String>,
    /// Если известен, файл на диске с таким размером считается готовым.
    pub size: Option<u64>,
    pub executable: bool,
}

#[derive(Debug, Clone, Copy, serde::Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Progress {
    pub done_bytes: u64,
    pub total_bytes: u64,
    pub files: usize,
    pub total_files: usize,
}

pub fn sha1_hex(data: &[u8]) -> String {
    Sha1::digest(data).iter().map(|b| format!("{b:02x}")).collect()
}

/// Файл уже есть и, судя по размеру (или SHA-1, если размер неизвестен), целый.
fn ready(item: &Item) -> bool {
    let Ok(meta) = std::fs::metadata(&item.path) else { return false };
    match (item.size, &item.sha1) {
        (Some(size), _) => meta.len() == size,
        (None, Some(sha)) => std::fs::read(&item.path).map(|d| &sha1_hex(&d) == sha).unwrap_or(false),
        (None, None) => true,
    }
}

/// Скачивает всё, чего ещё нет. Одинаковые пути скачиваются один раз.
pub async fn all(http: &reqwest::Client, items: Vec<Item>, on_progress: impl Fn(Progress)) -> Result<(), String> {
    let mut seen = std::collections::HashSet::new();
    let todo: Vec<Item> = items.into_iter().filter(|i| seen.insert(i.path.clone())).filter(|i| !ready(i)).collect();
    let mut p = Progress {
        done_bytes: 0,
        total_bytes: todo.iter().map(|i| i.size.unwrap_or(0)).sum(),
        files: 0,
        total_files: todo.len(),
    };
    on_progress(p);
    let mut set = tokio::task::JoinSet::new();
    let mut queue = todo.into_iter();
    loop {
        while set.len() < PARALLEL {
            let Some(item) = queue.next() else { break };
            set.spawn(fetch(http.clone(), item));
        }
        let Some(res) = set.join_next().await else { break };
        let size = res.map_err(|e| e.to_string())??;
        p.done_bytes += size;
        p.files += 1;
        on_progress(p);
    }
    Ok(())
}

pub async fn fetch(http: reqwest::Client, item: Item) -> Result<u64, String> {
    if item.url.is_empty() {
        return Err(crate::trf!(
            "Нет файла {} и неоткуда его скачать. Переустановите загрузчик модов.",
            "File {} is missing and has no download address. Reinstall the mod loader.",
            item.path.display()
        ));
    }
    let mut last = String::new();
    for attempt in 0..3 {
        if attempt > 0 {
            tokio::time::sleep(std::time::Duration::from_millis(500 * attempt)).await;
        }
        match http.get(&item.url).send().await.and_then(|r| r.error_for_status()) {
            Ok(r) => match r.bytes().await {
                Ok(data) if item.sha1.as_ref().is_none_or(|s| *s == sha1_hex(&data)) => {
                    if let Some(parent) = item.path.parent() {
                        tokio::fs::create_dir_all(parent).await.map_err(|e| e.to_string())?;
                    }
                    // Сначала во временный файл: оборванная запись не выглядит готовым файлом.
                    let tmp = item.path.with_extension("angel-part");
                    tokio::fs::write(&tmp, &data).await.map_err(|e| e.to_string())?;
                    tokio::fs::rename(&tmp, &item.path).await.map_err(|e| e.to_string())?;
                    #[cfg(unix)]
                    if item.executable {
                        use std::os::unix::fs::PermissionsExt;
                        let _ = std::fs::set_permissions(&item.path, std::fs::Permissions::from_mode(0o755));
                    }
                    return Ok(data.len() as u64);
                }
                Ok(_) => last = crate::lang::tr("контрольная сумма не совпала", "checksum mismatch").into(),
                Err(e) => last = e.to_string(),
            },
            Err(e) => last = e.to_string(),
        }
    }
    let name = item.path.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
    Err(crate::trf!("Не удалось скачать {name}: {last}", "Could not download {name}: {last}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn skips_ready_and_checks_hash() {
        let mut server = mockito::Server::new_async().await;
        let good = server.mock("GET", "/a").with_body("hello").expect(1).create_async().await;
        let bad = server.mock("GET", "/b").with_body("evil").expect(3).create_async().await;
        let dir = tempfile::tempdir().unwrap();
        let item = |name: &str, body: &str| Item {
            url: format!("{}/{name}", server.url()),
            path: dir.path().join("x").join(name),
            sha1: Some(sha1_hex(body.as_bytes())),
            size: Some(body.len() as u64),
            executable: false,
        };
        let http = reqwest::Client::new();
        all(&http, vec![item("a", "hello"), item("a", "hello")], |_| {}).await.unwrap();
        // Второй раз файл уже есть: запроса нет (expect(1)).
        all(&http, vec![item("a", "hello")], |_| {}).await.unwrap();
        assert_eq!(std::fs::read(dir.path().join("x/a")).unwrap(), b"hello");
        let err = all(&http, vec![item("b", "good")], |_| {}).await.unwrap_err();
        assert!(err.contains("контрольная сумма"), "{err}");
        assert!(!dir.path().join("x/b").exists());
        good.assert_async().await;
        bad.assert_async().await;
    }
}
