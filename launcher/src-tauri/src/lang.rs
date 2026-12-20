//! Язык сообщений программы: русский или английский.
//! Окно лаунчера сообщает выбранный язык командой `set_language`.

use std::sync::atomic::{AtomicBool, Ordering};

static ENGLISH: AtomicBool = AtomicBool::new(false);

pub fn set_english(on: bool) {
    ENGLISH.store(on, Ordering::Relaxed);
}

pub fn en() -> bool {
    ENGLISH.load(Ordering::Relaxed)
}

/// Готовая строка на нужном языке.
pub fn tr(ru: &'static str, en_text: &'static str) -> &'static str {
    if en() { en_text } else { ru }
}

/// То же для строк с подстановками: `trf!("Ошибка {e}", "Error {e}")`.
#[macro_export]
macro_rules! trf {
    ($ru:literal, $en:literal $(, $arg:expr)* $(,)?) => {
        if $crate::lang::en() { format!($en $(, $arg)*) } else { format!($ru $(, $arg)*) }
    };
}
