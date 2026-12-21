//! Вход через аккаунт Microsoft.
//!
//! Цепочка: Microsoft (окно входа или код устройства) → Xbox Live → XSTS → Minecraft → профиль.
//! Пароль никогда не проходит через лаунчер: игрок вводит его на сайте Microsoft,
//! а лаунчер получает только токены.

use serde::{Deserialize, Serialize};
use serde_json::json;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

/// Права, которые лаунчер просит у Microsoft: вход в Xbox Live и
/// refresh-токен, чтобы не входить заново при каждом запуске.
pub const SCOPE: &str = "XboxLive.signin offline_access";

/// Адреса сервисов. В тестах подменяются на локальный сервер.
#[derive(Clone, Debug)]
pub struct Endpoints {
    pub authorize: String,
    pub device_code: String,
    pub token: String,
    pub xbox_user: String,
    pub xsts: String,
    pub mc_login: String,
    pub mc_profile: String,
}

impl Default for Endpoints {
    fn default() -> Self {
        Self {
            authorize: "https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize".into(),
            device_code: "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode".into(),
            token: "https://login.microsoftonline.com/consumers/oauth2/v2.0/token".into(),
            xbox_user: "https://user.auth.xboxlive.com/user/authenticate".into(),
            xsts: "https://xsts.auth.xboxlive.com/xsts/authorize".into(),
            mc_login: "https://api.minecraftservices.com/authentication/login_with_xbox".into(),
            mc_profile: "https://api.minecraftservices.com/minecraft/profile".into(),
        }
    }
}

#[derive(Debug)]
pub enum AuthError {
    NoClientId,
    Network(#[allow(dead_code)] reqwest::Error),
    Expired,
    Cancelled,
    Declined,
    RefreshFailed,
    NoXboxAccount,
    ChildAccount,
    XboxBanned,
    AppNotApproved,
    NoProfile,
    Http(u16),
}

impl std::fmt::Display for AuthError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let text = match self {
            AuthError::NoClientId => crate::lang::tr("Не указан Client ID приложения Microsoft. Как его получить, написано в README.", "Microsoft app Client ID is not set. The README explains how to get one.").to_owned(),
            AuthError::Network(_) => crate::lang::tr("Нет связи с серверами входа. Проверьте интернет.", "Cannot reach the sign-in servers. Check your internet connection.").to_owned(),
            AuthError::Expired => crate::lang::tr("Время на ввод кода вышло. Попробуйте ещё раз.", "The code has expired. Please try again.").to_owned(),
            AuthError::Cancelled => crate::lang::tr("Вход отменён.", "Sign-in cancelled.").to_owned(),
            AuthError::Declined => crate::lang::tr("Вход отклонён на странице Microsoft.", "Sign-in was declined on the Microsoft page.").to_owned(),
            AuthError::RefreshFailed => crate::lang::tr("Сохранённый вход устарел. Войдите заново.", "Your saved sign-in has expired. Please sign in again.").to_owned(),
            AuthError::NoXboxAccount => crate::lang::tr("У этого аккаунта Microsoft нет профиля Xbox. Зайдите один раз на xbox.com, чтобы его создать.", "This Microsoft account has no Xbox profile. Visit xbox.com once to create it.").to_owned(),
            AuthError::ChildAccount => crate::lang::tr("Аккаунт детский: взрослый должен добавить его в семейную группу Microsoft.", "This is a child account: an adult must add it to a Microsoft family group.").to_owned(),
            AuthError::XboxBanned => crate::lang::tr("Xbox Live недоступен в вашей стране.", "Xbox Live is not available in your country.").to_owned(),
            AuthError::AppNotApproved => crate::lang::tr("Mojang ещё не одобрил это приложение для входа. Нужно подать заявку (см. README).", "Mojang has not approved this app for sign-in yet. An application is needed (see README).").to_owned(),
            AuthError::NoProfile => crate::lang::tr("На этом аккаунте нет Minecraft: Java Edition или ещё не выбран ник.", "This account does not own Minecraft: Java Edition or has no name chosen yet.").to_owned(),
            AuthError::Http(code) => crate::trf!("Сервер ответил ошибкой {code}.", "The server replied with error {code}."),
        };
        f.write_str(&text)
    }
}

impl std::error::Error for AuthError {}

impl From<reqwest::Error> for AuthError {
    fn from(e: reqwest::Error) -> Self {
        AuthError::Network(e)
    }
}

impl Serialize for AuthError {
    fn serialize<S: serde::Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&self.to_string())
    }
}

// ---------- Шаг 1, обычный: окно входа Microsoft ----------
//
// Лаунчер открывает страницу входа Microsoft в отдельном окне. Игрок вводит
// почту и пароль прямо на сайте Microsoft. Когда вход закончен, Microsoft
// переходит на адрес REDIRECT с одноразовым кодом; лаунчер перехватывает этот
// переход и меняет код на токены. Код защищён PKCE: без секрета `verifier`,
// который знает только лаунчер, его не обменять.

/// Стандартный адрес возврата для настольных приложений Microsoft.
/// В Azure его нужно добавить: Authentication → Mobile and desktop applications.
pub const REDIRECT: &str = "https://login.microsoftonline.com/common/oauth2/nativeclient";

#[derive(Debug, Clone)]
pub struct Pkce {
    pub verifier: String,
    pub challenge: String,
    pub state: String,
}

fn b64url(bytes: &[u8]) -> String {
    const T: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    let mut out = String::new();
    for chunk in bytes.chunks(3) {
        let n = chunk.iter().enumerate().fold(0u32, |n, (i, b)| n | (*b as u32) << (16 - 8 * i));
        for i in 0..=chunk.len() {
            out.push(T[(n >> (18 - 6 * i) & 63) as usize] as char);
        }
    }
    out
}

fn random_b64(len: usize) -> String {
    let mut buf = vec![0u8; len];
    getrandom::fill(&mut buf).expect("системный генератор случайных чисел");
    b64url(&buf)
}

impl Pkce {
    pub fn new() -> Self {
        Self::from_verifier(random_b64(32), random_b64(16))
    }

    fn from_verifier(verifier: String, state: String) -> Self {
        use sha2::Digest;
        let challenge = b64url(&sha2::Sha256::digest(verifier.as_bytes()));
        Pkce { verifier, challenge, state }
    }
}

/// Адрес страницы входа Microsoft.
pub fn authorize_url(ep: &Endpoints, client_id: &str, pkce: &Pkce) -> String {
    reqwest::Url::parse_with_params(
        &ep.authorize,
        &[
            ("client_id", client_id),
            ("response_type", "code"),
            ("redirect_uri", REDIRECT),
            ("response_mode", "query"),
            ("scope", SCOPE),
            ("code_challenge", &pkce.challenge),
            ("code_challenge_method", "S256"),
            ("state", &pkce.state),
            // Всегда показывать выбор аккаунта, чтобы можно было войти в другой.
            ("prompt", "select_account"),
        ],
    )
    .map(String::from)
    .unwrap_or_default()
}

/// Это переход на адрес возврата? Тогда в нём код или ошибка.
pub fn is_redirect(url: &str) -> bool {
    url.starts_with(REDIRECT)
}

/// Достаёт одноразовый код из адреса возврата.
pub fn code_from_redirect(url: &str, pkce: &Pkce) -> Result<String, AuthError> {
    let u = reqwest::Url::parse(url).map_err(|_| AuthError::Http(0))?;
    let get = |k: &str| u.query_pairs().find(|(n, _)| n == k).map(|(_, v)| v.into_owned());
    if get("state").as_deref() != Some(pkce.state.as_str()) {
        return Err(AuthError::Http(0));
    }
    match get("error").as_deref() {
        None => {}
        Some("access_denied") => return Err(AuthError::Declined),
        Some(_) => return Err(AuthError::Http(400)),
    }
    get("code").filter(|c| !c.is_empty()).ok_or(AuthError::Http(0))
}

/// Меняет одноразовый код на токены Microsoft.
pub async fn exchange_code(
    http: &reqwest::Client,
    ep: &Endpoints,
    client_id: &str,
    code: &str,
    pkce: &Pkce,
) -> Result<MsTokens, AuthError> {
    let res = http
        .post(&ep.token)
        .form(&[
            ("grant_type", "authorization_code"),
            ("client_id", client_id),
            ("code", code),
            ("redirect_uri", REDIRECT),
            ("code_verifier", pkce.verifier.as_str()),
            ("scope", SCOPE),
        ])
        .send()
        .await?;
    if !res.status().is_success() {
        return Err(AuthError::Http(res.status().as_u16()));
    }
    Ok(res.json().await?)
}

// ---------- Шаг 1, запасной: код устройства ----------

#[derive(Debug, Deserialize)]
pub struct DeviceCode {
    pub device_code: String,
    pub user_code: String,
    pub verification_uri: String,
    pub expires_in: u64,
    pub interval: u64,
}

pub async fn request_device_code(
    http: &reqwest::Client,
    ep: &Endpoints,
    client_id: &str,
) -> Result<DeviceCode, AuthError> {
    let res = http
        .post(&ep.device_code)
        .form(&[("client_id", client_id), ("scope", SCOPE)])
        .send()
        .await?;
    if !res.status().is_success() {
        return Err(AuthError::Http(res.status().as_u16()));
    }
    Ok(res.json().await?)
}

#[derive(Debug, Deserialize)]
pub struct MsTokens {
    pub access_token: String,
    pub refresh_token: Option<String>,
}

#[derive(Deserialize)]
struct OAuthError {
    error: String,
}

/// Ждём, пока игрок введёт код на странице Microsoft.
pub async fn poll_for_token(
    http: &reqwest::Client,
    ep: &Endpoints,
    client_id: &str,
    code: &DeviceCode,
    cancel: &AtomicBool,
) -> Result<MsTokens, AuthError> {
    let deadline = Instant::now() + Duration::from_secs(code.expires_in);
    let mut interval = code.interval.max(1);

    loop {
        // Спим короткими шагами, чтобы отмена срабатывала сразу.
        let wake = Instant::now() + Duration::from_secs(interval);
        while Instant::now() < wake {
            if cancel.load(Ordering::Relaxed) {
                return Err(AuthError::Cancelled);
            }
            tokio::time::sleep(Duration::from_millis(200)).await;
        }
        if Instant::now() > deadline {
            return Err(AuthError::Expired);
        }

        let res = http
            .post(&ep.token)
            .form(&[
                ("grant_type", "urn:ietf:params:oauth:grant-type:device_code"),
                ("client_id", client_id),
                ("device_code", code.device_code.as_str()),
            ])
            .send()
            .await?;

        if res.status().is_success() {
            return Ok(res.json().await?);
        }
        let status = res.status().as_u16();
        let err: OAuthError = res.json().await.map_err(|_| AuthError::Http(status))?;
        match err.error.as_str() {
            "authorization_pending" => {}
            "slow_down" => interval += 5,
            "authorization_declined" => return Err(AuthError::Declined),
            "expired_token" => return Err(AuthError::Expired),
            _ => return Err(AuthError::Http(status)),
        }
    }
}

/// Новый access-токен по сохранённому refresh-токену (без повторного входа).
pub async fn refresh(
    http: &reqwest::Client,
    ep: &Endpoints,
    client_id: &str,
    refresh_token: &str,
) -> Result<MsTokens, AuthError> {
    let res = http
        .post(&ep.token)
        .form(&[
            ("grant_type", "refresh_token"),
            ("client_id", client_id),
            ("refresh_token", refresh_token),
            ("scope", SCOPE),
        ])
        .send()
        .await?;
    if !res.status().is_success() {
        return Err(AuthError::RefreshFailed);
    }
    Ok(res.json().await?)
}

// ---------- Шаги 2–5: Xbox Live → XSTS → Minecraft → профиль ----------

/// Всё, что нужно для запуска игры. Токен остаётся в Rust-части
/// и не отдаётся в интерфейс.
#[derive(Clone, Debug)]
pub struct Session {
    /// Передаётся в Minecraft как --accessToken.
    pub access_token: String,
    pub uuid: String,
    pub name: String,
    pub skin_url: Option<String>,
}

/// То, что видит интерфейс: без токенов.
#[derive(Clone, Debug, Serialize)]
pub struct AccountInfo {
    pub name: String,
    pub uuid: String,
    #[serde(rename = "skinUrl")]
    pub skin_url: Option<String>,
}

impl From<&Session> for AccountInfo {
    fn from(s: &Session) -> Self {
        Self { name: s.name.clone(), uuid: s.uuid.clone(), skin_url: s.skin_url.clone() }
    }
}

#[derive(Deserialize)]
#[serde(rename_all = "PascalCase")]
struct XboxResponse {
    token: String,
    display_claims: DisplayClaims,
}

#[derive(Deserialize)]
struct DisplayClaims {
    xui: Vec<Xui>,
}

#[derive(Deserialize)]
struct Xui {
    uhs: String,
}

#[derive(Deserialize)]
struct XboxError {
    #[serde(rename = "XErr")]
    xerr: u64,
}

#[derive(Deserialize)]
struct McLogin {
    access_token: String,
}

#[derive(Deserialize)]
struct McProfile {
    id: String,
    name: String,
    #[serde(default)]
    skins: Vec<McSkin>,
}

#[derive(Deserialize)]
struct McSkin {
    state: String,
    url: String,
}

pub async fn minecraft_login(
    http: &reqwest::Client,
    ep: &Endpoints,
    ms_access_token: &str,
) -> Result<Session, AuthError> {
    // Xbox Live
    let res = http
        .post(&ep.xbox_user)
        .json(&json!({
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": "user.auth.xboxlive.com",
                "RpsTicket": format!("d={ms_access_token}")
            },
            "RelyingParty": "http://auth.xboxlive.com",
            "TokenType": "JWT"
        }))
        .send()
        .await?;
    if !res.status().is_success() {
        return Err(AuthError::Http(res.status().as_u16()));
    }
    let xbl: XboxResponse = res.json().await?;

    // XSTS
    let res = http
        .post(&ep.xsts)
        .json(&json!({
            "Properties": { "SandboxId": "RETAIL", "UserTokens": [xbl.token] },
            "RelyingParty": "rp://api.minecraftservices.com/",
            "TokenType": "JWT"
        }))
        .send()
        .await?;
    if res.status().as_u16() == 401 {
        let err: XboxError = res.json().await.map_err(|_| AuthError::Http(401))?;
        return Err(match err.xerr {
            2148916233 => AuthError::NoXboxAccount,
            2148916235 => AuthError::XboxBanned,
            2148916236 | 2148916237 | 2148916238 => AuthError::ChildAccount,
            _ => AuthError::Http(401),
        });
    }
    if !res.status().is_success() {
        return Err(AuthError::Http(res.status().as_u16()));
    }
    let xsts: XboxResponse = res.json().await?;
    let uhs = xsts.display_claims.xui.first().map(|x| x.uhs.clone()).ok_or(AuthError::Http(500))?;

    // Minecraft
    let res = http
        .post(&ep.mc_login)
        .json(&json!({ "identityToken": format!("XBL3.0 x={uhs};{}", xsts.token) }))
        .send()
        .await?;
    if res.status().as_u16() == 403 {
        return Err(AuthError::AppNotApproved);
    }
    if !res.status().is_success() {
        return Err(AuthError::Http(res.status().as_u16()));
    }
    let mc: McLogin = res.json().await?;

    // Профиль: ник, UUID и скин
    let res = http.get(&ep.mc_profile).bearer_auth(&mc.access_token).send().await?;
    if res.status().as_u16() == 404 {
        return Err(AuthError::NoProfile);
    }
    if !res.status().is_success() {
        return Err(AuthError::Http(res.status().as_u16()));
    }
    let profile: McProfile = res.json().await?;
    let skin_url = profile
        .skins
        .iter()
        .find(|s| s.state == "ACTIVE")
        // Mojang отдаёт адреса скинов с http://, а лаунчер грузит только https://
        .map(|s| s.url.replacen("http://", "https://", 1));

    Ok(Session { access_token: mc.access_token, uuid: profile.id, name: profile.name, skin_url })
}

#[cfg(test)]
mod tests {
    use super::*;
    use mockito::{Matcher, Server};

    fn endpoints(base: &str) -> Endpoints {
        Endpoints {
            authorize: format!("{base}/authorize"),
            device_code: format!("{base}/devicecode"),
            token: format!("{base}/token"),
            xbox_user: format!("{base}/xbl"),
            xsts: format!("{base}/xsts"),
            mc_login: format!("{base}/mc_login"),
            mc_profile: format!("{base}/profile"),
        }
    }

    #[test]
    fn pkce_matches_rfc_example() {
        // Пример из RFC 7636, приложение B.
        let p = Pkce::from_verifier("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk".into(), "s".into());
        assert_eq!(p.challenge, "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM");
        assert_eq!(b64url(b"f"), "Zg");
        assert_eq!(b64url(b"fo"), "Zm8");
        assert_eq!(b64url(b"foo"), "Zm9v");
        let a = Pkce::new();
        let b = Pkce::new();
        assert_eq!(a.verifier.len(), 43);
        assert_ne!(a.verifier, b.verifier);
    }

    #[test]
    fn authorize_and_redirect() {
        let p = Pkce::from_verifier("v".repeat(43), "STATE1".into());
        let url = authorize_url(&Endpoints::default(), "CLIENT", &p);
        assert!(url.starts_with("https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize?client_id=CLIENT&response_type=code"));
        assert!(url.contains("code_challenge_method=S256") && url.contains("state=STATE1"));
        assert!(url.contains("redirect_uri=https%3A%2F%2Flogin.microsoftonline.com%2Fcommon%2Foauth2%2Fnativeclient"));

        assert!(is_redirect(&format!("{REDIRECT}?code=C&state=STATE1")));
        assert!(!is_redirect("https://login.live.com/ppsecure/post.srf"));
        assert_eq!(code_from_redirect(&format!("{REDIRECT}?code=M.C1_abc&state=STATE1"), &p).unwrap(), "M.C1_abc");
        // Чужой state: код не принимаем.
        assert!(code_from_redirect(&format!("{REDIRECT}?code=C&state=OTHER"), &p).is_err());
        assert!(matches!(
            code_from_redirect(&format!("{REDIRECT}?error=access_denied&state=STATE1"), &p),
            Err(AuthError::Declined)
        ));
    }

    #[tokio::test]
    async fn exchanges_code_with_verifier() {
        let mut s = Server::new_async().await;
        let p = Pkce::from_verifier("x".repeat(43), "S".into());
        let m = s
            .mock("POST", "/token")
            .match_body(Matcher::AllOf(vec![
                Matcher::UrlEncoded("grant_type".into(), "authorization_code".into()),
                Matcher::UrlEncoded("code".into(), "CODE".into()),
                Matcher::UrlEncoded("code_verifier".into(), "x".repeat(43)),
                Matcher::UrlEncoded("redirect_uri".into(), REDIRECT.into()),
            ]))
            .with_body(r#"{"access_token":"MS_ACCESS","refresh_token":"R"}"#)
            .create_async()
            .await;
        let t = exchange_code(&reqwest::Client::new(), &endpoints(&s.url()), "id", "CODE", &p).await.unwrap();
        assert_eq!(t.access_token, "MS_ACCESS");
        m.assert_async().await;
    }

    fn code() -> DeviceCode {
        DeviceCode {
            device_code: "DEV".into(),
            user_code: "ABCD-1234".into(),
            verification_uri: "https://microsoft.com/link".into(),
            expires_in: 30,
            interval: 1,
        }
    }

    async fn mock_xbox(s: &mut mockito::ServerGuard) {
        s.mock("POST", "/xbl")
            .match_body(Matcher::PartialJson(json!({"Properties": {"RpsTicket": "d=MS_ACCESS"}})))
            .with_body(r#"{"Token":"XBL_TOKEN","DisplayClaims":{"xui":[{"uhs":"UHS"}]}}"#)
            .create_async().await;
        s.mock("POST", "/xsts")
            .match_body(Matcher::PartialJson(json!({"Properties": {"UserTokens": ["XBL_TOKEN"]}})))
            .with_body(r#"{"Token":"XSTS_TOKEN","DisplayClaims":{"xui":[{"uhs":"UHS"}]}}"#)
            .create_async().await;
    }

    #[tokio::test]
    async fn device_code_request() {
        let mut s = Server::new_async().await;
        let m = s.mock("POST", "/devicecode")
            .match_body(Matcher::AllOf(vec![
                Matcher::UrlEncoded("client_id".into(), "CID".into()),
                Matcher::UrlEncoded("scope".into(), SCOPE.into()),
            ]))
            .with_body(r#"{"device_code":"DEV","user_code":"ABCD-1234","verification_uri":"https://microsoft.com/link","expires_in":900,"interval":5,"message":"..."}"#)
            .create_async().await;
        let c = request_device_code(&reqwest::Client::new(), &endpoints(&s.url()), "CID").await.unwrap();
        assert_eq!(c.user_code, "ABCD-1234");
        assert_eq!(c.interval, 5);
        m.assert_async().await;
    }

    #[tokio::test]
    async fn polling_waits_then_gets_token() {
        let mut s = Server::new_async().await;
        let pending = s.mock("POST", "/token")
            .with_status(400)
            .with_body(r#"{"error":"authorization_pending"}"#)
            .expect(1)
            .create_async().await;
        let http = reqwest::Client::new();
        let ep = endpoints(&s.url());
        let cancel = AtomicBool::new(false);
        let dc = code();
        let task = poll_for_token(&http, &ep, "CID", &dc, &cancel);
        let swap = async {
            tokio::time::sleep(Duration::from_millis(1500)).await;
            pending.remove_async().await;
            s.mock("POST", "/token")
                .match_body(Matcher::UrlEncoded("device_code".into(), "DEV".into()))
                .with_body(r#"{"access_token":"MS_ACCESS","refresh_token":"MS_REFRESH"}"#)
                .create_async().await
        };
        let (tokens, _m) = tokio::join!(task, swap);
        let tokens = tokens.unwrap();
        assert_eq!(tokens.access_token, "MS_ACCESS");
        assert_eq!(tokens.refresh_token.as_deref(), Some("MS_REFRESH"));
    }

    #[tokio::test]
    async fn polling_can_be_cancelled() {
        let s = Server::new_async().await;
        let cancel = AtomicBool::new(true);
        let r = poll_for_token(&reqwest::Client::new(), &endpoints(&s.url()), "CID", &code(), &cancel).await;
        assert!(matches!(r, Err(AuthError::Cancelled)));
    }

    #[tokio::test]
    async fn declined_on_microsoft_page() {
        let mut s = Server::new_async().await;
        s.mock("POST", "/token").with_status(400)
            .with_body(r#"{"error":"authorization_declined"}"#).create_async().await;
        let r = poll_for_token(&reqwest::Client::new(), &endpoints(&s.url()), "CID", &code(), &AtomicBool::new(false)).await;
        assert!(matches!(r, Err(AuthError::Declined)));
    }

    #[tokio::test]
    async fn full_chain_returns_profile_and_https_skin() {
        let mut s = Server::new_async().await;
        mock_xbox(&mut s).await;
        s.mock("POST", "/mc_login")
            .match_body(Matcher::Json(json!({"identityToken": "XBL3.0 x=UHS;XSTS_TOKEN"})))
            .with_body(r#"{"username":"x","access_token":"MC_TOKEN","expires_in":86400}"#)
            .create_async().await;
        s.mock("GET", "/profile")
            .match_header("authorization", "Bearer MC_TOKEN")
            .with_body(r#"{"id":"0123abcd","name":"Angel","skins":[
                {"id":"1","state":"INACTIVE","url":"http://textures.minecraft.net/texture/old","variant":"CLASSIC"},
                {"id":"2","state":"ACTIVE","url":"http://textures.minecraft.net/texture/new","variant":"CLASSIC"}],"capes":[]}"#)
            .create_async().await;
        let sess = minecraft_login(&reqwest::Client::new(), &endpoints(&s.url()), "MS_ACCESS").await.unwrap();
        assert_eq!(sess.name, "Angel");
        assert_eq!(sess.uuid, "0123abcd");
        assert_eq!(sess.access_token, "MC_TOKEN");
        assert_eq!(sess.skin_url.as_deref(), Some("https://textures.minecraft.net/texture/new"));
    }

    #[tokio::test]
    async fn xsts_child_account_error() {
        let mut s = Server::new_async().await;
        s.mock("POST", "/xbl")
            .with_body(r#"{"Token":"XBL_TOKEN","DisplayClaims":{"xui":[{"uhs":"UHS"}]}}"#).create_async().await;
        s.mock("POST", "/xsts").with_status(401)
            .with_body(r#"{"Identity":"0","XErr":2148916238,"Message":"","Redirect":""}"#).create_async().await;
        let r = minecraft_login(&reqwest::Client::new(), &endpoints(&s.url()), "MS_ACCESS").await;
        assert!(matches!(r, Err(AuthError::ChildAccount)));
    }

    #[tokio::test]
    async fn app_not_approved_by_mojang() {
        let mut s = Server::new_async().await;
        mock_xbox(&mut s).await;
        s.mock("POST", "/mc_login").with_status(403)
            .with_body(r#"{"path":"/authentication/login_with_xbox","errorMessage":"Invalid app registration"}"#)
            .create_async().await;
        let r = minecraft_login(&reqwest::Client::new(), &endpoints(&s.url()), "MS_ACCESS").await;
        assert!(matches!(r, Err(AuthError::AppNotApproved)));
    }

    #[tokio::test]
    async fn no_minecraft_profile() {
        let mut s = Server::new_async().await;
        mock_xbox(&mut s).await;
        s.mock("POST", "/mc_login").with_body(r#"{"access_token":"MC_TOKEN"}"#).create_async().await;
        s.mock("GET", "/profile").with_status(404)
            .with_body(r#"{"path":"/minecraft/profile","errorType":"NOT_FOUND"}"#).create_async().await;
        let r = minecraft_login(&reqwest::Client::new(), &endpoints(&s.url()), "MS_ACCESS").await;
        assert!(matches!(r, Err(AuthError::NoProfile)));
    }

    #[tokio::test]
    async fn refresh_uses_refresh_grant() {
        let mut s = Server::new_async().await;
        s.mock("POST", "/token")
            .match_body(Matcher::AllOf(vec![
                Matcher::UrlEncoded("grant_type".into(), "refresh_token".into()),
                Matcher::UrlEncoded("refresh_token".into(), "OLD".into()),
            ]))
            .with_body(r#"{"access_token":"MS_ACCESS","refresh_token":"NEW"}"#)
            .create_async().await;
        let t = refresh(&reqwest::Client::new(), &endpoints(&s.url()), "CID", "OLD").await.unwrap();
        assert_eq!(t.refresh_token.as_deref(), Some("NEW"));
    }

    #[tokio::test]
    async fn refresh_rejected() {
        let mut s = Server::new_async().await;
        s.mock("POST", "/token").with_status(400).with_body(r#"{"error":"invalid_grant"}"#).create_async().await;
        let r = refresh(&reqwest::Client::new(), &endpoints(&s.url()), "CID", "OLD").await;
        assert!(matches!(r, Err(AuthError::RefreshFailed)));
    }
}
