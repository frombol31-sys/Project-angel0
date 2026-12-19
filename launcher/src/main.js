// Angel Launcher: логика окна.
// Внутри Tauri доступен window.__TAURI__ (включено withGlobalTauri в tauri.conf.json).
// В обычном браузере (для предпросмотра) кнопки окна просто ничего не делают.

const tauriWindow = window.__TAURI__?.window?.getCurrentWindow?.();

document.getElementById('btn-min').addEventListener('click', () => tauriWindow?.minimize());
document.getElementById('btn-close').addEventListener('click', () => tauriWindow?.close());

const statusEl = document.getElementById('status');
function setStatus(text) {
  statusEl.textContent = text;
}

// ---------- Падающие перья ----------
const FEATHER_SVG =
  '<svg viewBox="0 0 16 34"><path d="M8 0C3 6 1 14 2 22c1 4 3 7 6 12 3-5 5-8 6-12 1-8-1-16-6-22z"/>' +
  '<path d="M8 4v30" stroke="#e4def2" stroke-width="0.8" fill="none"/></svg>';

const feathers = document.getElementById('feathers');
for (let i = 0; i < 9; i++) {
  const f = document.createElement('div');
  f.className = 'feather';
  f.innerHTML = FEATHER_SVG;
  f.style.left = `${5 + Math.random() * 90}%`;
  f.style.animationDuration = `${14 + Math.random() * 12}s`;
  f.style.animationDelay = `${-Math.random() * 26}s`;
  f.style.scale = `${0.6 + Math.random() * 0.7}`;
  feathers.appendChild(f);
}

// ---------- Список версий ----------
// Официальный список версий Mojang. Если интернета нет, показываем запасной список.
const MANIFEST_URL = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json';
const FALLBACK_VERSIONS = ['1.21.4', '1.21.1', '1.20.4', '1.20.1', '1.19.4', '1.18.2', '1.16.5', '1.12.2'];

const versionSelect = document.getElementById('version-select');

function fillVersions(ids) {
  versionSelect.innerHTML = '';
  for (const id of ids) {
    const opt = document.createElement('option');
    opt.value = id;
    opt.textContent = id;
    versionSelect.appendChild(opt);
  }
}

async function loadVersions() {
  try {
    const res = await fetch(MANIFEST_URL);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const manifest = await res.json();
    const releases = manifest.versions.filter((v) => v.type === 'release').map((v) => v.id);
    fillVersions(releases);
  } catch (err) {
    console.warn('Не удалось загрузить список версий:', err);
    fillVersions(FALLBACK_VERSIONS);
    setStatus('Нет связи с Mojang, показан запасной список версий');
  }
}

loadVersions();

// ---------- Кнопки ----------
// Скачивание, запуск и вход появятся на следующих этапах.
document.getElementById('btn-play').addEventListener('click', () => {
  setStatus(`Версия ${versionSelect.value}: скачивание и запуск появятся на следующем этапе`);
});

document.getElementById('btn-login').addEventListener('click', () => {
  setStatus('Вход через Microsoft появится на следующем этапе');
});
