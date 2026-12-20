//! Офлайн-режим: игра по нику без входа на серверах Mojang.
//!
//! Доступен, только пока в лаунчер добавлен аккаунт Microsoft с купленной игрой.
//! Это нужно для игры без интернета, по локальной сети и на своём сервере,
//! а не вместо покупки игры.

use md5::{Digest, Md5};

/// Ник Minecraft: 3–16 символов, латиница, цифры и подчёркивание.
pub fn validate_name(name: &str) -> Result<(), &'static str> {
    let len = name.chars().count();
    if !(3..=16).contains(&len) {
        return Err(crate::lang::tr("Ник должен быть от 3 до 16 символов.", "The name must be 3 to 16 characters long."));
    }
    if !name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_') {
        return Err(crate::lang::tr("В нике можно использовать только латинские буквы, цифры и _.", "Only Latin letters, digits and _ are allowed in the name."));
    }
    Ok(())
}

/// UUID офлайн-игрока, такой же, как считает сама игра и серверы
/// в офлайн-режиме: UUID версии 3 от строки "OfflinePlayer:<ник>".
pub fn offline_uuid(name: &str) -> String {
    let mut b: [u8; 16] = Md5::digest(format!("OfflinePlayer:{name}").as_bytes()).into();
    b[6] = (b[6] & 0x0f) | 0x30;
    b[8] = (b[8] & 0x3f) | 0x80;
    b.iter().map(|x| format!("{x:02x}")).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn uuid_matches_minecraft() {
        // Значения совпадают с тем, что выдаёт игра для этих ников.
        assert_eq!(offline_uuid("Notch"), "b50ad385829d3141a2167e7d7539ba7f");
        assert_eq!(offline_uuid("Angel_123"), "8d8be2e315ba32d19c6c318bfbb19ff5");
    }

    #[test]
    fn names() {
        assert!(validate_name("Steve").is_ok());
        assert!(validate_name("a_1").is_ok());
        assert!(validate_name("ab").is_err());
        assert!(validate_name("abcdefghijklmnopq").is_err());
        assert!(validate_name("Игрок").is_err());
        assert!(validate_name("with space").is_err());
    }
}
