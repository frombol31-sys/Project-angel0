//! Ангел-строитель через Gemini API (Google AI Studio).
//!
//! Gemini получает те же правила и ту же схему ответа, что и Claude, и тоже
//! присылает только список операций. Проверка блоков и сборка команд общие (builder.rs).

use crate::builder::{system_prompt, BuildPlan, Size};
use serde_json::{json, Map, Value};

pub const API_BASE: &str = "https://generativelanguage.googleapis.com";
/// Если список моделей получить не удалось.
const FALLBACK_MODEL: &str = "gemini-flash-latest";
const MAX_OUTPUT: u64 = 65536;

/// Просит Gemini спроектировать постройку. `on_progress` получает число уже пришедших символов.
pub async fn generate(
    http: &reqwest::Client,
    base: &str,
    api_key: &str,
    request: &str,
    size: Size,
    on_progress: impl Fn(usize),
) -> Result<BuildPlan, String> {
    let (model, limit) = pick_model(http, base, api_key).await?;
    let body = json!({
        "systemInstruction": { "parts": [{ "text": system_prompt(size) }] },
        "contents": [{ "role": "user", "parts": [{ "text": request }] }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseJsonSchema": plan_schema(),
            "maxOutputTokens": limit.min(MAX_OUTPUT),
        },
    });

    let mut resp = http
        .post(format!("{base}/v1beta/{model}:streamGenerateContent?alt=sse"))
        .header("x-goog-api-key", api_key)
        .json(&body)
        .send()
        .await
        .map_err(net_error)?;
    if !resp.status().is_success() {
        let status = resp.status().as_u16();
        return Err(api_error(status, &resp.text().await.unwrap_or_default()));
    }

    // Ответ приходит событиями «data: {...}», в каждом кусочек текста.
    let mut buf = String::new();
    let mut text = String::new();
    let mut finish = None;
    let mut blocked = None;
    loop {
        let chunk = resp.chunk().await.map_err(|e| crate::trf!("Связь с Gemini прервалась: {e}", "The connection to Gemini was lost: {e}"))?;
        let done = chunk.is_none();
        if let Some(c) = chunk {
            buf.push_str(&String::from_utf8_lossy(&c));
        }
        while let Some(i) = buf.find('\n') {
            let line: String = buf.drain(..=i).collect();
            let Some(data) = line.trim_end().strip_prefix("data:") else { continue };
            let Ok(ev) = serde_json::from_str::<Value>(data.trim()) else { continue };
            read_event(&ev, &mut text, &mut finish, &mut blocked);
            on_progress(text.len());
        }
        if done {
            break;
        }
    }

    if blocked.is_some() {
        return Err(refused());
    }
    match finish.as_deref() {
        Some("MAX_TOKENS") => {
            return Err(crate::lang::tr("Постройка получилась слишком большой для одного ответа. Выберите размер поменьше или упростите описание.", "The build is too big for one answer. Choose a smaller size or simplify the description.").into())
        }
        Some("SAFETY" | "PROHIBITED_CONTENT" | "BLOCKLIST" | "SPII" | "RECITATION") => return Err(refused()),
        _ => {}
    }
    if text.trim().is_empty() {
        return Err(crate::lang::tr("Gemini ничего не ответил. Попробуйте ещё раз.", "Gemini sent an empty answer. Please try again.").into());
    }
    serde_json::from_str(&text).map_err(|e| crate::trf!("Gemini ответил в неожиданном виде: {e}", "Gemini replied in an unexpected format: {e}"))
}

fn read_event(ev: &Value, text: &mut String, finish: &mut Option<String>, blocked: &mut Option<String>) {
    if let Some(r) = ev.pointer("/promptFeedback/blockReason").and_then(Value::as_str) {
        *blocked = Some(r.to_owned());
    }
    let Some(cand) = ev.pointer("/candidates/0") else { return };
    for part in cand.pointer("/content/parts").and_then(Value::as_array).into_iter().flatten() {
        // Размышления модели (thought: true) в план не входят.
        if part.get("thought").and_then(Value::as_bool) == Some(true) {
            continue;
        }
        if let Some(t) = part.get("text").and_then(Value::as_str) {
            text.push_str(t);
        }
    }
    if let Some(f) = cand.get("finishReason").and_then(Value::as_str) {
        *finish = Some(f.to_owned());
    }
}

fn refused() -> String {
    crate::lang::tr("Gemini отказался строить это. Попробуйте описать иначе.", "Gemini declined to build this. Try describing it differently.").into()
}

/// Выбирает модель из тех, что доступны ключу: сначала gemini-flash-latest
/// (у Flash есть бесплатный тариф), иначе самую новую стабильную Flash, потом Pro.
async fn pick_model(http: &reqwest::Client, base: &str, key: &str) -> Result<(String, u64), String> {
    let resp = http
        .get(format!("{base}/v1beta/models?pageSize=1000"))
        .header("x-goog-api-key", key)
        .send()
        .await
        .map_err(net_error)?;
    let status = resp.status().as_u16();
    let text = resp.text().await.unwrap_or_default();
    if status != 200 {
        return Err(api_error(status, &text));
    }
    let list: Value = serde_json::from_str(&text).unwrap_or_default();
    let models = list.get("models").and_then(Value::as_array).cloned().unwrap_or_default();
    Ok(choose_model(&models).unwrap_or_else(|| (format!("models/{FALLBACK_MODEL}"), MAX_OUTPUT)))
}

pub(crate) fn choose_model(models: &[Value]) -> Option<(String, u64)> {
    const SKIP: [&str; 12] =
        ["lite", "tts", "image", "live", "audio", "embedding", "computer", "robotics", "nano", "exp", "learnlm", "thinking"];
    let mut best: Option<((u8, u8, u32), String, u64)> = None;
    for m in models {
        let Some(name) = m.get("name").and_then(Value::as_str) else { continue };
        let can_generate = m
            .get("supportedGenerationMethods")
            .and_then(Value::as_array)
            .is_some_and(|a| a.iter().any(|x| x == "generateContent"));
        let short = name.trim_start_matches("models/");
        if !can_generate || !short.starts_with("gemini-") || SKIP.iter().any(|s| short.contains(s)) {
            continue;
        }
        let flash = short.contains("flash");
        if !flash && !short.contains("pro") {
            continue;
        }
        let latest_alias = short == FALLBACK_MODEL;
        let stable = !short.contains("preview");
        // Версия вида 2.5 или 3 → 250 / 300, для сравнения «новее».
        let version = short
            .split('-')
            .nth(1)
            .and_then(|v| v.parse::<f32>().ok())
            .map(|v| (v * 100.0) as u32)
            .unwrap_or(0);
        let score = (u8::from(latest_alias) * 2 + u8::from(flash), u8::from(stable), version);
        let limit = m.get("outputTokenLimit").and_then(Value::as_u64).unwrap_or(MAX_OUTPUT);
        if best.as_ref().is_none_or(|(s, _, _)| score > *s) {
            best = Some((score, name.to_owned(), limit));
        }
    }
    best.map(|(_, n, l)| (n, l))
}

/// Схема плана для Gemini: та же, что у Claude, но без ссылок `$ref`
/// (рядом с ними Gemini не принимает описания полей).
pub(crate) fn plan_schema() -> Value {
    let mut schema = serde_json::to_value(schemars::schema_for!(BuildPlan)).unwrap_or_default();
    let defs = schema
        .as_object_mut()
        .and_then(|o| o.remove("$defs"))
        .and_then(|d| d.as_object().cloned())
        .unwrap_or_default();
    if let Some(o) = schema.as_object_mut() {
        o.remove("$schema");
    }
    inline(&mut schema, &defs, 0);
    schema
}

fn inline(v: &mut Value, defs: &Map<String, Value>, depth: u8) {
    match v {
        Value::Object(o) => {
            if let Some(r) = o.get("$ref").and_then(Value::as_str) {
                let name = r.trim_start_matches("#/$defs/");
                if let (Some(Value::Object(def)), true) = (defs.get(name), depth < 8) {
                    o.remove("$ref");
                    for (k, val) in def {
                        o.entry(k.clone()).or_insert_with(|| val.clone());
                    }
                }
            }
            for val in o.values_mut() {
                inline(val, defs, depth + 1);
            }
        }
        Value::Array(a) => a.iter_mut().for_each(|x| inline(x, defs, depth + 1)),
        _ => {}
    }
}

fn net_error(e: reqwest::Error) -> String {
    if e.is_timeout() {
        crate::lang::tr("Gemini слишком долго не отвечал. Попробуйте ещё раз.", "Gemini took too long to answer. Please try again.").into()
    } else {
        crate::trf!("Нет связи с Gemini: {e}", "Cannot reach Gemini: {e}")
    }
}

fn api_error(status: u16, body: &str) -> String {
    let v: Value = serde_json::from_str(body).unwrap_or_default();
    let message = v.pointer("/error/message").and_then(Value::as_str).unwrap_or("");
    if body.contains("API_KEY_INVALID") || status == 401 {
        return crate::lang::tr("Ключ Gemini API не принят. Проверьте его в настройках строителя.", "The Gemini API key was rejected. Check it in the builder settings.").into();
    }
    match status {
        403 => crate::trf!("У ключа Gemini нет доступа: {message}", "The Gemini key has no access: {message}"),
        429 => crate::lang::tr("Лимит запросов Gemini исчерпан. На бесплатном тарифе он небольшой: подождите минуту или до завтра.", "The Gemini request limit is used up. It is small on the free tier: wait a minute or until tomorrow.").into(),
        500..=599 => crate::lang::tr("Gemini сейчас перегружен. Попробуйте через пару минут.", "Gemini is overloaded right now. Try again in a couple of minutes.").into(),
        _ => crate::trf!("Gemini API ответил ошибкой {status}: {message}", "Gemini API returned error {status}: {message}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn schema_has_no_refs_and_keeps_enums() {
        let s = plan_schema();
        let text = s.to_string();
        assert!(!text.contains("$ref") && !text.contains("$defs") && !text.contains("$schema"), "{text}");
        let op = &s["properties"]["operations"]["items"];
        assert_eq!(op["properties"]["kind"]["enum"], json!(["fill", "setblock"]));
        assert_eq!(op["properties"]["mode"]["enum"], json!(["replace", "hollow", "outline"]));
        assert_eq!(op["properties"]["from"]["properties"]["x"]["type"], "integer");
        assert!(op["properties"]["block"]["description"].as_str().unwrap().contains("minecraft:"));
    }

    #[test]
    fn model_choice() {
        let m = |name: &str| json!({ "name": format!("models/{name}"), "supportedGenerationMethods": ["generateContent"], "outputTokenLimit": 65536 });
        let names = |list: &[&str]| choose_model(&list.iter().map(|n| m(n)).collect::<Vec<_>>()).map(|x| x.0);
        assert_eq!(names(&["gemini-2.5-pro", "gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash-lite"]).unwrap(), "models/gemini-flash-latest");
        assert_eq!(names(&["gemini-2.5-pro", "gemini-2.0-flash", "gemini-2.5-flash", "gemini-3-flash-preview"]).unwrap(), "models/gemini-2.5-flash");
        assert_eq!(names(&["gemini-2.5-pro", "gemini-2.5-flash-image", "text-embedding-004"]).unwrap(), "models/gemini-2.5-pro");
        assert_eq!(names(&["gemini-2.5-flash-preview-tts"]), None);
    }

    fn plan_json() -> String {
        json!({
            "id": "tower", "title": "Башня", "summary": "Небольшая башня.",
            "operations": [{"kind": "fill", "from": {"x": -2, "y": 0, "z": 3}, "to": {"x": 2, "y": 12, "z": 7}, "block": "minecraft:stone_bricks", "mode": "hollow"}]
        })
        .to_string()
    }

    fn sse(chunks: &[Value]) -> String {
        chunks.iter().map(|c| format!("data: {c}\r\n\r\n")).collect()
    }

    #[tokio::test]
    async fn streamed_plan_and_request_shape() {
        let mut server = mockito::Server::new_async().await;
        let models = server
            .mock("GET", "/v1beta/models?pageSize=1000")
            .match_header("x-goog-api-key", "AIzaTEST")
            .with_body(json!({"models": [{"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"], "outputTokenLimit": 65536}]}).to_string())
            .create_async()
            .await;
        let plan = plan_json();
        let (a, b) = plan.split_at(plan.find("\"title\"").unwrap());
        let gen = server
            .mock("POST", "/v1beta/models/gemini-2.5-flash:streamGenerateContent?alt=sse")
            .match_header("x-goog-api-key", "AIzaTEST")
            .match_body(mockito::Matcher::PartialJson(json!({
                "contents": [{"role": "user", "parts": [{"text": "башня"}]}],
                "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 65536}
            })))
            .with_header("content-type", "text/event-stream")
            .with_body(sse(&[
                json!({"candidates": [{"content": {"parts": [{"text": "думаю", "thought": true}, {"text": a}], "role": "model"}}]}),
                json!({"candidates": [{"content": {"parts": [{"text": b}], "role": "model"}, "finishReason": "STOP"}]}),
            ]))
            .create_async()
            .await;

        let http = reqwest::Client::new();
        let progress = std::cell::Cell::new(0);
        let got = generate(&http, &server.url(), "AIzaTEST", "башня", Size::Small, |n| progress.set(n)).await.unwrap();
        assert_eq!(got.title, "Башня");
        assert_eq!(got.operations.len(), 1);
        assert_eq!(progress.get(), plan.len());
        models.assert_async().await;
        gen.assert_async().await;
    }

    #[tokio::test]
    async fn errors_are_explained() {
        let mut server = mockito::Server::new_async().await;
        server
            .mock("GET", "/v1beta/models?pageSize=1000")
            .with_status(400)
            .with_body(r#"{"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","status":"INVALID_ARGUMENT","details":[{"reason":"API_KEY_INVALID"}]}}"#)
            .create_async()
            .await;
        let err = generate(&reqwest::Client::new(), &server.url(), "AIzaBAD", "x", Size::Small, |_| {}).await.unwrap_err();
        assert!(err.contains("не принят"), "{err}");
        assert!(api_error(429, "{}").contains("Лимит"));
    }

    #[tokio::test]
    async fn cut_off_and_blocked_answers() {
        for (events, expect) in [
            (vec![json!({"candidates": [{"content": {"parts": [{"text": "{\"id\":"}]}, "finishReason": "MAX_TOKENS"}]})], "слишком большой"),
            (vec![json!({"promptFeedback": {"blockReason": "SAFETY"}})], "отказался"),
            (vec![json!({"candidates": [{"finishReason": "SAFETY"}]})], "отказался"),
        ] {
            let mut server = mockito::Server::new_async().await;
            server
                .mock("GET", "/v1beta/models?pageSize=1000")
                .with_body(r#"{"models":[]}"#)
                .create_async()
                .await;
            server
                .mock("POST", "/v1beta/models/gemini-flash-latest:streamGenerateContent?alt=sse")
                .with_body(sse(&events))
                .create_async()
                .await;
            let err = generate(&reqwest::Client::new(), &server.url(), "k", "x", Size::Small, |_| {}).await.unwrap_err();
            assert!(err.contains(expect), "{err}");
        }
    }
}
