// Angel Launcher: логика окна.
// Внутри Tauri доступен window.__TAURI__ (включено withGlobalTauri в tauri.conf.json).
// В обычном браузере кнопки окна ничего не делают.

const tauri = window.__TAURI__;
const appWindow = tauri?.window?.getCurrentWindow?.();

document.getElementById('btn-min').addEventListener('click', () => appWindow?.minimize());
document.getElementById('btn-close').addEventListener('click', () => appWindow?.close());

// Узнаём у программы, включилось ли системное размытие.
// Если нет (Linux или браузер), делаем фон плотнее.
async function setupGlass() {
  let mode = 'none';
  try {
    if (tauri?.core) mode = await tauri.core.invoke('glass_mode');
  } catch (err) {
    console.warn('glass_mode:', err);
  }
  document.documentElement.classList.add(`glass-${mode}`);
}
setupGlass();

const statusEl = document.getElementById('status');
const setStatus = (text) => { statusEl.textContent = text; };

// ---------- Аккаунт и голова у кнопки входа ----------
// Пока игрок не вошёл, показываем стандартный скин Стива с сервера Mojang.
// После входа через Microsoft сюда придут ник и адрес скина игрока.
const STEVE_SKIN = 'https://textures.minecraft.net/texture/1a4af718455d4aab528e7a61f86fa25e6a369d1768dcb13f7df319a713eb810b';

const headEl = document.getElementById('account-head');
const accountNameEl = document.getElementById('account-name');

function showHead(skinUrl) {
  headEl.classList.remove('fallback');
  // Сначала проверяем, что картинка загружается; если нет, рисуем заглушку.
  const probe = new Image();
  probe.onload = () => headEl.style.setProperty('--skin', `url("${skinUrl}")`);
  probe.onerror = () => headEl.classList.add('fallback');
  probe.src = skinUrl;
}

// account: { name, skinUrl } или null, если не вошли.
function setAccount(account) {
  if (account) {
    localStorage.setItem('account', JSON.stringify(account));
    accountNameEl.textContent = account.name;
    showHead(account.skinUrl || STEVE_SKIN);
  } else {
    localStorage.removeItem('account');
    accountNameEl.textContent = 'Войти';
    showHead(STEVE_SKIN);
  }
}

setAccount(JSON.parse(localStorage.getItem('account') || 'null'));

// ---------- Сборки ----------
// Пока одна сборка по умолчанию. Список сохраняется на компьютере.
const instances = JSON.parse(localStorage.getItem('instances') || 'null') || [
  { id: 'default', name: 'Обычная игра', version: null, loader: null },
];
let selected = instances[0];

function saveInstances() {
  localStorage.setItem('instances', JSON.stringify(instances));
}

function describe(inst) {
  const loader = inst.loader ?? 'без модов';
  return inst.version ? `${inst.version} · ${loader}` : loader;
}

function renderInstances() {
  const list = document.getElementById('instance-list');
  list.innerHTML = '';
  for (const inst of instances) {
    const li = document.createElement('li');
    const btn = document.createElement('button');
    btn.className = 'instance' + (inst === selected ? ' selected' : '');
    btn.innerHTML = '<span class="instance-icon"></span><span><div class="instance-name"></div><div class="instance-sub"></div></span>';
    btn.querySelector('.instance-name').textContent = inst.name;
    btn.querySelector('.instance-sub').textContent = describe(inst);
    btn.addEventListener('click', () => { selected = inst; render(); });
    li.appendChild(btn);
    list.appendChild(li);
  }
  document.getElementById('instance-count').textContent = instances.length;
}

function renderHead() {
  document.getElementById('inst-name').textContent = selected.name;
  const loader = selected.loader ?? 'без модлоадера';
  document.getElementById('inst-meta').textContent =
    selected.version ? `Minecraft ${selected.version} · ${loader}` : loader;
}

function render() {
  renderInstances();
  renderHead();
  if (selected.version) versionSelect.value = selected.version;
}

// ---------- Список версий ----------
// Официальный список Mojang. Без интернета показываем запасной.
const MANIFEST_URL = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json';
const FALLBACK_VERSIONS = ['1.21.4', '1.21.1', '1.20.4', '1.20.1', '1.19.4', '1.18.2', '1.16.5', '1.12.2'];

const versionSelect = document.getElementById('version-select');

function fillVersions(ids) {
  versionSelect.innerHTML = '';
  for (const id of ids) {
    const opt = document.createElement('option');
    opt.value = opt.textContent = id;
    versionSelect.appendChild(opt);
  }
  if (!selected.version || !ids.includes(selected.version)) selected.version = ids[0];
  saveInstances();
  render();
}

versionSelect.addEventListener('change', () => {
  selected.version = versionSelect.value;
  saveInstances();
  render();
});

async function loadVersions() {
  try {
    const res = await fetch(MANIFEST_URL);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const manifest = await res.json();
    fillVersions(manifest.versions.filter((v) => v.type === 'release').map((v) => v.id));
  } catch (err) {
    console.warn('Список версий:', err);
    fillVersions(FALLBACK_VERSIONS);
    setStatus('Нет связи с Mojang, список версий может быть неполным');
  }
}

render();
loadVersions();

// ---------- Кнопки, которые заработают позже ----------
document.getElementById('btn-play').addEventListener('click', () => {
  setStatus(`${selected.name}, ${selected.version}: запуск появится в следующем обновлении`);
});
document.getElementById('btn-login').addEventListener('click', () => {
  setStatus('Вход через Microsoft появится в следующем обновлении');
});
for (const el of document.querySelectorAll('[data-soon]')) {
  el.addEventListener('click', () => setStatus(`«${el.textContent.trim()}» пока в разработке`));
}
