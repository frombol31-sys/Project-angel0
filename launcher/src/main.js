// Angel Launcher: логика окна.
// Внутри Tauri доступен window.__TAURI__ (включено withGlobalTauri в tauri.conf.json).
// В обычном браузере кнопки окна и вход не работают.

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

// Два вида аккаунта:
//   msAccount   — аккаунт Microsoft с купленной игрой { name, uuid, skinUrl };
//   offlineName — ник для офлайн-режима. Доступен, только пока есть msAccount.
// Если выбран офлайн-ник, играем под ним, иначе под аккаунтом Microsoft.
const invoke = tauri?.core?.invoke;
const offlineTag = document.getElementById('offline-tag');

let msAccount = JSON.parse(localStorage.getItem('msAccount') || 'null');
let offlineName = localStorage.getItem('offlineName');

function saveAccounts() {
  if (msAccount) localStorage.setItem('msAccount', JSON.stringify(msAccount));
  else localStorage.removeItem('msAccount');
  if (offlineName) localStorage.setItem('offlineName', offlineName);
  else localStorage.removeItem('offlineName');
}

function renderAccount() {
  if (offlineName) {
    accountNameEl.textContent = offlineName;
    showHead(STEVE_SKIN); // в офлайн-режиме у игры стандартный скин
  } else if (msAccount) {
    accountNameEl.textContent = msAccount.name;
    showHead(msAccount.skinUrl || STEVE_SKIN);
  } else {
    accountNameEl.textContent = 'Войти';
    showHead(STEVE_SKIN);
  }
  offlineTag.hidden = !offlineName;
}

function setMsAccount(account) {
  msAccount = account;
  if (!account) offlineName = null; // без аккаунта с игрой офлайн тоже выключается
  saveAccounts();
  renderAccount();
}

function setOffline(name) {
  offlineName = name;
  saveAccounts();
  renderAccount();
}

// Сразу показываем сохранённый ник, а программа в фоне проверяет вход.
renderAccount();

async function restoreLogin() {
  if (!invoke) return;
  try {
    const account = await invoke('auth_restore');
    setMsAccount(account);
  } catch (err) {
    // Нет интернета: оставляем ник как есть. Вход устарел: просим войти заново.
    if (String(err).includes('устарел')) setMsAccount(null);
    setStatus(String(err));
  }
  // Офлайн-ник восстанавливаем после проверки: программа сама решит, можно ли.
  if (offlineName) {
    try {
      await invoke('offline_login', { name: offlineName });
    } catch (err) {
      setOffline(null);
      setStatus(String(err));
    }
  }
}
restoreLogin();

// ---------- Окно входа ----------
const loginModal = document.getElementById('login-modal');
const loginCodeEl = document.getElementById('login-code');
let loginCode = null;

function showStep(step) {
  for (const el of loginModal.querySelectorAll('.login-step')) {
    el.hidden = el.dataset.step !== step;
  }
}

function loginError(err) {
  document.getElementById('login-error').textContent = String(err);
  showStep('error');
}

async function startLogin() {
  loginModal.hidden = false;
  showStep('loading');
  if (!invoke) return loginError('Вход работает только в программе, а не в браузере.');
  try {
    const code = await invoke('auth_start');
    if (loginModal.hidden) return invoke('auth_cancel'); // окно закрыли, пока шёл запрос
    loginCode = code.userCode;
    loginCodeEl.textContent = code.userCode;
    showStep('code');
    const account = await invoke('auth_wait');
    setMsAccount(account);
    loginModal.hidden = true;
    setStatus(`Вы вошли как ${account.name}`);
  } catch (err) {
    if (loginModal.hidden || String(err).includes('отменён')) return;
    loginError(err);
  }
}

function closeLogin() {
  loginModal.hidden = true;
  invoke?.('auth_cancel');
}

document.getElementById('login-open').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(loginCode); } catch { /* код виден на экране */ }
  try {
    await invoke('auth_open_page');
  } catch (err) {
    setStatus(String(err));
  }
});
document.getElementById('login-retry').addEventListener('click', startLogin);
document.getElementById('login-close').addEventListener('click', closeLogin);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !loginModal.hidden) closeLogin();
});

// ---------- Кнопка и меню аккаунта ----------
const accountMenu = document.getElementById('account-menu');

function renderMenu() {
  document.getElementById('menu-who').textContent = msAccount ? `Аккаунт Microsoft: ${msAccount.name}` : '';
  document.getElementById('btn-offline').textContent = offlineName ? 'Сменить офлайн-ник…' : 'Играть офлайн…';
  const online = document.getElementById('btn-online');
  online.hidden = !offlineName;
  if (msAccount) online.textContent = `Играть как ${msAccount.name}`;
}

document.getElementById('btn-login').addEventListener('click', (e) => {
  e.stopPropagation();
  if (msAccount) {
    renderMenu();
    accountMenu.hidden = !accountMenu.hidden;
  } else {
    startLogin();
  }
});
accountMenu.addEventListener('click', (e) => e.stopPropagation());
document.addEventListener('click', () => { accountMenu.hidden = true; });

document.getElementById('btn-online').addEventListener('click', async () => {
  accountMenu.hidden = true;
  await invoke?.('offline_logout');
  setOffline(null);
  setStatus(`Играете как ${msAccount.name}`);
});

document.getElementById('btn-logout').addEventListener('click', async () => {
  accountMenu.hidden = true;
  await invoke?.('auth_logout');
  setMsAccount(null);
  setStatus('Вы вышли из аккаунта');
});

// ---------- Окно офлайн-режима ----------
const offlineModal = document.getElementById('offline-modal');
const offlineInput = document.getElementById('offline-name');
const offlineError = document.getElementById('offline-error');
const NAME_RE = /^[A-Za-z0-9_]{3,16}$/;

function checkName() {
  const v = offlineInput.value.trim();
  const ok = NAME_RE.test(v);
  document.getElementById('offline-ok').disabled = !ok;
  offlineError.textContent = !v || ok ? '' : 'От 3 до 16 символов: латинские буквы, цифры и _.';
  return ok;
}

document.getElementById('btn-offline').addEventListener('click', () => {
  accountMenu.hidden = true;
  offlineInput.value = offlineName || '';
  checkName();
  offlineError.textContent = '';
  offlineModal.hidden = false;
  offlineInput.focus();
});

const closeOffline = () => { offlineModal.hidden = true; };
document.getElementById('offline-cancel').addEventListener('click', closeOffline);
document.getElementById('offline-close').addEventListener('click', closeOffline);
offlineInput.addEventListener('input', checkName);

document.getElementById('offline-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!checkName()) return;
  try {
    const name = offlineInput.value.trim();
    const profile = await invoke('offline_login', { name });
    setOffline(profile.name);
    closeOffline();
    setStatus(`Офлайн-режим: играете как ${profile.name}`);
  } catch (err) {
    offlineError.textContent = String(err);
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !offlineModal.hidden) closeOffline();
});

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
for (const el of document.querySelectorAll('[data-soon]')) {
  el.addEventListener('click', () => setStatus(`«${el.textContent.trim()}» пока в разработке`));
}
