// Angel Launcher: логика окна.
// Внутри Tauri доступен window.__TAURI__ (включено withGlobalTauri в tauri.conf.json).
// В обычном браузере кнопки окна и вход не работают.

const tauri = window.__TAURI__;
const appWindow = tauri?.window?.getCurrentWindow?.();

document.getElementById('btn-min').addEventListener('click', () => appWindow?.minimize());
document.getElementById('btn-close').addEventListener('click', () => appWindow?.close());

// ---------- Тема ----------
// Светлая или тёмная. Выбор запоминается; в первый раз берём тему системы.
const THEME_KEY = 'theme';
let theme = localStorage.getItem(THEME_KEY)
  ?? (window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');

function applyTheme() {
  document.documentElement.dataset.theme = theme;
  const btn = document.getElementById('btn-theme');
  const label = theme === 'dark'
    ? window.i18n.t('Светлая тема', 'Light theme')
    : window.i18n.t('Тёмная тема', 'Dark theme');
  btn.title = label;
  btn.setAttribute('aria-label', label);
  // Стекло окна на Windows тоже подкрашиваем под тему.
  tauri?.core?.invoke('glass_theme', { dark: theme === 'dark' }).catch(() => {});
}
applyTheme();

document.getElementById('btn-theme').addEventListener('click', () => {
  theme = theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem(THEME_KEY, theme);
  applyTheme();
});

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

const { t } = window.i18n;

// ---------- Заставка студии ----------
// Исчезает сама через пару секунд, клик убирает её сразу.
const splash = document.getElementById('splash');
splash.addEventListener('click', () => splash.classList.add('gone'));
splash.addEventListener('animationend', (e) => {
  if (e.animationName === 'splash-out') splash.remove();
});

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
    accountNameEl.textContent = t('Войти', 'Sign in');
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
    if (/устарел|expired/.test(String(err))) setMsAccount(null);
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

// Обычный вход: лаунчер открывает окно со страницей Microsoft.
let loginMode = 'window';

function loggedIn(account) {
  setMsAccount(account);
  loginModal.hidden = true;
  setStatus(t(`Вы вошли как ${account.name}`, `Signed in as ${account.name}`));
}

async function startLogin() {
  loginMode = 'window';
  loginModal.hidden = false;
  showStep('window');
  if (!invoke) return loginError(t('Вход работает только в программе, а не в браузере.', 'Sign-in works only in the app, not in a browser.'));
  try {
    loggedIn(await invoke('auth_window_login'));
  } catch (err) {
    if (loginModal.hidden || loginMode !== 'window') return;
    // Окно Microsoft закрыли, не войдя: просто закрываем и наше окно.
    if (/отменён|cancelled/.test(String(err))) { loginModal.hidden = true; return; }
    loginError(err);
  }
}

// Запасной вход по коду: если окно Microsoft не открывается.
async function startCodeLogin() {
  loginMode = 'code';
  invoke?.('auth_cancel');
  loginModal.hidden = false;
  showStep('loading');
  if (!invoke) return loginError(t('Вход работает только в программе, а не в браузере.', 'Sign-in works only in the app, not in a browser.'));
  try {
    const code = await invoke('auth_start');
    if (loginModal.hidden) return invoke('auth_cancel'); // окно закрыли, пока шёл запрос
    loginCode = code.userCode;
    loginCodeEl.textContent = code.userCode;
    showStep('code');
    loggedIn(await invoke('auth_wait'));
  } catch (err) {
    if (loginModal.hidden || loginMode !== 'code' || /отменён|cancelled/.test(String(err))) return;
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
document.getElementById('login-retry').addEventListener('click', () => (loginMode === 'code' ? startCodeLogin() : startLogin()));
for (const b of document.querySelectorAll('[data-login-code]')) b.addEventListener('click', startCodeLogin);
document.getElementById('login-close').addEventListener('click', closeLogin);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !loginModal.hidden) closeLogin();
});

// ---------- Кнопка и меню аккаунта ----------
const accountMenu = document.getElementById('account-menu');

function renderMenu() {
  document.getElementById('menu-who').textContent = msAccount ? t(`Аккаунт Microsoft: ${msAccount.name}`, `Microsoft account: ${msAccount.name}`) : '';
  document.getElementById('btn-offline').textContent = offlineName ? t('Сменить офлайн-ник…', 'Change offline name…') : t('Играть офлайн…', 'Play offline…');
  const online = document.getElementById('btn-online');
  online.hidden = !offlineName;
  if (msAccount) online.textContent = t(`Играть как ${msAccount.name}`, `Play as ${msAccount.name}`);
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
  setStatus(t(`Играете как ${msAccount.name}`, `Playing as ${msAccount.name}`));
});

document.getElementById('btn-logout').addEventListener('click', async () => {
  accountMenu.hidden = true;
  await invoke?.('auth_logout');
  setMsAccount(null);
  setStatus(t('Вы вышли из аккаунта', 'Signed out'));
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
  offlineError.textContent = !v || ok ? '' : t('От 3 до 16 символов: латинские буквы, цифры и _.', '3 to 16 characters: Latin letters, digits and _.');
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
    setStatus(t(`Офлайн-режим: играете как ${profile.name}`, `Offline mode: playing as ${profile.name}`));
  } catch (err) {
    offlineError.textContent = String(err);
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !offlineModal.hidden) closeOffline();
});

// ---------- Сборки ----------
// Сборок может быть сколько угодно. Список сохраняется на компьютере.
const instances = JSON.parse(localStorage.getItem('instances') || 'null') || [
  { id: 'default', name: 'Обычная игра', version: null, loader: 'vanilla' },
];
const LOADERS = ['vanilla', 'fabric', 'forge', 'neoforge'];
for (const inst of instances) {
  if (!LOADERS.includes(inst.loader)) inst.loader = 'vanilla';
}
let selected = instances.find((i) => i.id === localStorage.getItem('selectedInstance')) ?? instances[0];

function saveInstances() {
  localStorage.setItem('instances', JSON.stringify(instances));
}

// Название сборки по умолчанию переводится, свои названия остаются как есть.
function instName(inst) {
  return inst.id === 'default' && inst.name === 'Обычная игра' ? t('Обычная игра', 'Vanilla') : inst.name;
}

function loaderName(loader) {
  return { fabric: 'Fabric', forge: 'Forge', neoforge: 'NeoForge' }[loader] ?? t('без модов', 'no mods');
}

function describe(inst) {
  const loader = loaderName(inst.loader);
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
    btn.querySelector('.instance-name').textContent = instName(inst);
    btn.querySelector('.instance-sub').textContent = describe(inst);
    btn.addEventListener('click', () => selectInstance(inst));
    li.appendChild(btn);
    list.appendChild(li);
  }
  document.getElementById('instance-count').textContent = instances.length;
}

function renderHead() {
  document.getElementById('inst-name').textContent = instName(selected);
  const loader = selected.loader === 'vanilla' ? t('без модлоадера', 'no mod loader') : loaderName(selected.loader);
  document.getElementById('inst-meta').textContent =
    selected.version ? `Minecraft ${selected.version} · ${loader}` : loader;
}

const loaderSelect = document.getElementById('loader-select');

function render() {
  renderInstances();
  renderHead();
  if (selected.version) versionSelect.value = selected.version;
  loaderSelect.options[0].textContent = t('Без модов', 'No mods');
  loaderSelect.value = selected.loader;
  renderMods();
}

loaderSelect.addEventListener('change', () => {
  selected.loader = loaderSelect.value;
  saveInstances();
  render();
  if (modsOpen()) searchMods();
});

// ---------- Моды сборки ----------
// Пока моды кладутся в папку mods вручную. Список обновляется,
// когда окно лаунчера снова в фокусе.
let mods = [];

async function loadMods() {
  if (!invoke) return;
  try {
    mods = (await invoke('instance_mods', { instance: selected.id })) ?? [];
  } catch {
    mods = [];
  }
  renderMods();
}

function renderMods() {
  document.getElementById('mod-count').textContent = mods.length;
  const list = document.getElementById('mod-list');
  list.innerHTML = '';
  for (const mod of mods) {
    const li = document.createElement('li');
    const name = document.createElement('span');
    name.textContent = mod.title ?? mod.file.replace(/\.jar$/i, '');
    name.title = mod.file;
    const del = document.createElement('button');
    del.className = 'mod-remove';
    del.textContent = '×';
    del.title = t('Удалить мод', 'Remove the mod');
    del.setAttribute('aria-label', `${del.title}: ${name.textContent}`);
    del.addEventListener('click', () => removeMod(mod));
    li.append(name, del);
    list.appendChild(li);
  }
  list.hidden = mods.length === 0;
  document.getElementById('mods-empty').hidden = mods.length > 0;
  const hint = document.getElementById('mods-hint');
  hint.hidden = !(mods.length > 0 && selected.loader === 'vanilla');
  hint.textContent = t(
    'Моды не заработают без загрузчика: выберите внизу Fabric, Forge или NeoForge, тот, для которого скачаны моды.',
    'Mods will not work without a loader: pick Fabric, Forge or NeoForge below, the one your mods are made for.',
  );
}

async function removeMod(mod) {
  try {
    await invoke('instance_remove_mod', { instance: selected.id, file: mod.file });
    setStatus(t(`Мод удалён: ${mod.title ?? mod.file}`, `Mod removed: ${mod.title ?? mod.file}`));
  } catch (err) {
    setStatus(String(err));
  }
  await loadMods();
  markInstalled();
}

async function openFolder(modsOnly) {
  if (!invoke) return;
  try {
    await invoke('instance_open_folder', { instance: selected.id, mods: modsOnly });
  } catch (err) {
    setStatus(String(err));
  }
}

// ---------- Новая сборка, переименование, удаление ----------
// У каждой сборки своя папка (миры, моды, настройки), игра и Java общие.
const instModal = document.getElementById('inst-modal');
const instInput = document.getElementById('inst-input');
const instError = document.getElementById('inst-error');
const instDelete = document.getElementById('inst-delete');
const instVersion = document.getElementById('inst-version');
const instLoader = document.getElementById('inst-loader');
let instEditing = null; // null — новая сборка, иначе изменяемая

function selectInstance(inst) {
  selected = inst;
  localStorage.setItem('selectedInstance', inst.id);
  render();
  loadMods();
  if (modsOpen()) searchMods();
  if (lastResult && cmdMode === 'one') { oneDone = ''; loadWorlds(); }
}

function newId() {
  return 'i' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
}

function openInstModal(inst) {
  instEditing = inst;
  instError.textContent = '';
  instDelete.classList.remove('armed');
  instDelete.textContent = t('Удалить сборку', 'Delete instance');
  document.querySelector('.inst-new-only').hidden = !!inst;
  document.querySelector('.inst-edit-only').hidden = !inst;
  document.getElementById('inst-title').textContent = inst ? t('Сборка', 'Instance') : t('Новая сборка', 'New instance');
  document.getElementById('inst-ok').textContent = inst ? t('Сохранить', 'Save') : t('Создать', 'Create');
  instInput.value = inst ? instName(inst) : '';
  if (!inst) {
    instVersion.replaceChildren(...[...versionSelect.options].map((o) => new Option(o.textContent, o.value)));
    instVersion.value = selected.version ?? versionSelect.value;
    instLoader.options[0].textContent = t('Без модов', 'No mods');
    instLoader.value = 'vanilla';
  }
  instModal.hidden = false;
  instInput.focus();
}

const closeInst = () => { instModal.hidden = true; };

document.getElementById('btn-new-instance').addEventListener('click', () => openInstModal(null));
document.getElementById('btn-edit-instance').addEventListener('click', () => openInstModal(selected));
document.getElementById('inst-cancel').addEventListener('click', closeInst);
document.getElementById('inst-close').addEventListener('click', closeInst);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !instModal.hidden) closeInst();
});

document.getElementById('inst-form').addEventListener('submit', (e) => {
  e.preventDefault();
  const name = instInput.value.trim().replace(/\s+/g, ' ');
  if (!name) {
    instError.textContent = t('Введите название сборки.', 'Enter an instance name.');
    return;
  }
  if (instEditing) {
    instEditing.name = name;
    saveInstances();
    render();
  } else {
    const inst = { id: newId(), name, version: instVersion.value, loader: instLoader.value };
    instances.push(inst);
    saveInstances();
    selectInstance(inst);
    setStatus(t(`Сборка «${name}» создана`, `Instance “${name}” created`));
  }
  closeInst();
});

// Удаление в два нажатия: первое спрашивает, второе удаляет.
instDelete.addEventListener('click', async () => {
  const inst = instEditing;
  if (!inst) return;
  if (instances.length === 1) {
    instError.textContent = t('Это единственная сборка, её нельзя удалить.', 'This is the only instance, it cannot be deleted.');
    return;
  }
  if (!instDelete.classList.contains('armed')) {
    instDelete.classList.add('armed');
    instDelete.textContent = t(`Точно удалить «${instName(inst)}» вместе с мирами?`, `Really delete “${instName(inst)}” with its worlds?`);
    return;
  }
  try {
    await invoke?.('instance_delete', { instance: inst.id });
  } catch (err) {
    instError.textContent = String(err);
    return;
  }
  instances.splice(instances.indexOf(inst), 1);
  saveInstances();
  closeInst();
  selectInstance(instances[0]);
  setStatus(t(`Сборка «${instName(inst)}» удалена`, `Instance “${instName(inst)}” deleted`));
});

document.getElementById('btn-folder').addEventListener('click', () => openFolder(false));
document.getElementById('btn-mods').addEventListener('click', () => openFolder(true));
window.addEventListener('focus', loadMods);

// ---------- Список версий ----------
// Официальный список Mojang. Без интернета показываем запасной.
const MANIFEST_URL = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json';
const FALLBACK_VERSIONS = [
  '26.4.1', '26.3', '26.2', '26.1.2', '1.21.11', '1.21.4', '1.21.1',
  '1.20.4', '1.20.1', '1.19.4', '1.18.2', '1.16.5', '1.12.2',
];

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
  if (modsOpen()) searchMods();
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
    setStatus(t('Нет связи с Mojang, список версий может быть неполным', 'Cannot reach Mojang, the version list may be incomplete'));
  }
}

render();
loadVersions();
loadMods();

// ---------- Моды с Modrinth ----------
// Поиск идёт через программу (Rust), окно только показывает результаты.
// Ищутся только моды под версию и загрузчик выбранной сборки.
const modsView = document.querySelector('.view[data-view=mods]');
const modQuery = document.getElementById('mod-query');
const modResults = document.getElementById('mod-results');
const modsStatus = document.getElementById('mods-status');
const modsMore = document.getElementById('mods-more');
let hits = [];
let hitsTotal = 0;
let searchSeq = 0;
const installing = new Set();

const modsOpen = () => !modsView.hidden;
const compact = (n) => n.toLocaleString(t('ru-RU', 'en-US'), { notation: 'compact', maximumFractionDigits: 1 });

function renderModsFor() {
  document.getElementById('mods-for').textContent = selected.loader === 'vanilla'
    ? t(`Сборка «${instName(selected)}»: Minecraft ${selected.version}, без модов`, `Instance “${instName(selected)}”: Minecraft ${selected.version}, no mods`)
    : t(`Для сборки «${instName(selected)}»: Minecraft ${selected.version} · ${loaderName(selected.loader)}`,
      `For “${instName(selected)}”: Minecraft ${selected.version} · ${loaderName(selected.loader)}`);
}

function hitButton(hit, btn) {
  const busy = installing.has(hit.id);
  btn.disabled = busy || hit.installed;
  btn.classList.toggle('done', hit.installed);
  btn.textContent = busy ? t('Ставим…', 'Installing…') : hit.installed ? t('Установлен', 'Installed') : t('Установить', 'Install');
}

function renderHits() {
  modResults.innerHTML = '';
  for (const hit of hits) {
    const li = document.createElement('li');
    li.className = 'mod-hit';
    const icon = document.createElement('img');
    icon.className = 'mod-icon';
    icon.alt = '';
    icon.loading = 'lazy';
    if (hit.icon) icon.src = hit.icon;
    else icon.src = 'img/logo.png';
    const text = document.createElement('div');
    const title = document.createElement('div');
    title.className = 'mod-title';
    title.textContent = hit.title;
    const by = document.createElement('small');
    by.textContent = `${hit.author ? hit.author + ' · ' : ''}${compact(hit.downloads)} ${t('скачиваний', 'downloads')}`;
    title.appendChild(by);
    const desc = document.createElement('div');
    desc.className = 'mod-desc';
    desc.textContent = hit.description;
    text.append(title, desc);
    const btn = document.createElement('button');
    btn.className = 'ghost';
    hitButton(hit, btn);
    btn.addEventListener('click', () => installMod(hit, btn));
    li.append(icon, text, btn);
    modResults.appendChild(li);
  }
  modsMore.hidden = hits.length === 0 || hits.length >= hitsTotal;
  modsMore.textContent = t('Показать ещё', 'Show more');
}

// Отметить «Установлен» по списку модов сборки (после удаления или установки).
function markInstalled() {
  const have = new Set(mods.map((m) => m.project).filter(Boolean));
  for (const hit of hits) hit.installed = have.has(hit.id);
  if (modsOpen()) renderHits();
}

async function searchMods(more = false) {
  renderModsFor();
  if (!invoke) {
    modsStatus.textContent = t('Поиск работает только в программе.', 'Search works only in the app.');
    return;
  }
  if (selected.loader === 'vanilla') {
    hits = []; hitsTotal = 0;
    renderHits();
    modsStatus.textContent = t(
      'Сначала выберите внизу загрузчик модов: Fabric, Forge или NeoForge. Моды без загрузчика не работают.',
      'First pick a mod loader below: Fabric, Forge or NeoForge. Mods do not work without one.',
    );
    return;
  }
  const seq = ++searchSeq;
  const query = modQuery.value.trim();
  modsStatus.textContent = t('Ищем…', 'Searching…');
  try {
    const found = await invoke('mods_search', {
      instance: selected.id, query, version: selected.version, loader: selected.loader, offset: more ? hits.length : 0,
    });
    if (seq !== searchSeq) return; // уже ищем другое
    hits = more ? hits.concat(found.hits) : found.hits;
    hitsTotal = found.total;
    renderHits();
    modsStatus.textContent = hits.length === 0
      ? t(`Ничего не нашлось для Minecraft ${selected.version} на ${loaderName(selected.loader)}.`,
        `Nothing found for Minecraft ${selected.version} on ${loaderName(selected.loader)}.`)
      : query
        ? t(`Найдено: ${hitsTotal.toLocaleString('ru-RU')}`, `Found: ${hitsTotal.toLocaleString('en-US')}`)
        : t('Популярные моды', 'Popular mods');
  } catch (err) {
    if (seq === searchSeq) modsStatus.textContent = String(err);
  }
}

async function installMod(hit, btn) {
  if (installing.has(hit.id)) return;
  installing.add(hit.id);
  hitButton(hit, btn);
  modsStatus.textContent = t(`Ставим «${hit.title}»…`, `Installing “${hit.title}”…`);
  try {
    const titles = await invoke('mods_install', {
      instance: selected.id, project: hit.id, version: selected.version, loader: selected.loader,
    });
    hit.installed = true;
    modsStatus.textContent = titles.length > 1
      ? t(`Поставлено: ${titles.join(', ')}`, `Installed: ${titles.join(', ')}`)
      : t(`Поставлено: ${hit.title}`, `Installed: ${hit.title}`);
  } catch (err) {
    modsStatus.textContent = String(err);
  } finally {
    installing.delete(hit.id);
    await loadMods();
    markInstalled();
  }
}

let searchTimer = null;
modQuery.addEventListener('input', () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => searchMods(), 450);
});
document.getElementById('mod-search-form').addEventListener('submit', (e) => {
  e.preventDefault();
  clearTimeout(searchTimer);
  searchMods();
});
modsMore.addEventListener('click', () => searchMods(true));

// ---------- Кнопка «Играть» ----------
// Лаунчер сам скачивает нужную Java, игру, загрузчик модов, библиотеки
// и ресурсы, потом запускает игру. Повторный запуск почти мгновенный.
const playBtn = document.getElementById('btn-play');
const barFill = document.getElementById('bar-fill');
// idle → preparing → running → idle
let playState = 'idle';

const mb = (n) => (n / 1048576).toLocaleString(t('ru-RU', 'en-US'), { maximumFractionDigits: 0 });
const pctOf = (done, total) => (total ? Math.round((done / total) * 100) : 0);

function setBar(pct) {
  barFill.style.width = `${Math.max(0, Math.min(100, pct))}%`;
}

function setPlayButton() {
  playBtn.disabled = playState !== 'idle';
  const label = playState === 'running' ? t('В игре', 'Playing') : t('Играть', 'Play');
  document.getElementById('play-label').textContent = label;
}

tauri?.event?.listen('java-progress', (e) => {
  const p = e.payload;
  const pct = pctOf(p.doneBytes, p.totalBytes);
  setBar(pct);
  setStatus(t(
    `Скачиваем Java: ${mb(p.doneBytes)} из ${mb(p.totalBytes)} МБ (${pct}%)`,
    `Downloading Java: ${mb(p.doneBytes)} of ${mb(p.totalBytes)} MB (${pct}%)`,
  ));
});

tauri?.event?.listen('game-progress', (e) => {
  const p = e.payload;
  const loader = loaderName(selected.loader);
  const pct = pctOf(p.doneBytes, p.totalBytes);
  const sizes = p.totalBytes ? ` ${mb(p.doneBytes)} / ${mb(p.totalBytes)} ${t('МБ', 'MB')}` : '';
  const texts = {
    java: [`Проверяем Java для ${selected.version}…`, `Checking Java for ${selected.version}…`],
    version: [`Проверяем Minecraft ${selected.version}…`, `Checking Minecraft ${selected.version}…`],
    loader: [`Ставим ${loader}… Первый раз это может занять минуту.`, `Installing ${loader}… The first time can take a minute.`],
    files: [`Скачиваем игру и библиотеки:${sizes} (${pct}%)`, `Downloading the game and libraries:${sizes} (${pct}%)`],
    assets: [`Скачиваем звуки и текстуры:${sizes} (${pct}%)`, `Downloading sounds and textures:${sizes} (${pct}%)`],
    natives: ['Готовим файлы для вашей системы…', 'Preparing files for your system…'],
    start: ['Запускаем игру…', 'Starting the game…'],
  };
  const [ru, en] = texts[p.stage] ?? ['Готовим игру…', 'Preparing the game…'];
  if (p.stage === 'files' || p.stage === 'assets') setBar(pct);
  else if (p.stage === 'start') setBar(100);
  else setBar(0);
  setStatus(t(ru, en));
});

tauri?.event?.listen('game-exit', (e) => {
  playState = 'idle';
  setPlayButton();
  setBar(0);
  const code = e.payload;
  setStatus(code === 0 || code === null
    ? t('Игра закрыта', 'The game was closed')
    : t(
      `Игра закрылась с ошибкой (код ${code}). Подробности в logs/angel-launch.log в папке сборки.`,
      `The game closed with an error (code ${code}). Details are in logs/angel-launch.log in the instance folder.`,
    ));
  loadMods();
});

playBtn.addEventListener('click', async () => {
  if (playState !== 'idle') return;
  if (!invoke) {
    setStatus(t('Игра запускается только из программы, а не из браузера.', 'The game starts only from the app, not from a browser.'));
    return;
  }
  if (!msAccount && !offlineName) {
    setStatus(t('Сначала войдите: кнопка «Войти» слева вверху.', 'Sign in first: the “Sign in” button at the top left.'));
    return;
  }
  playState = 'preparing';
  setPlayButton();
  setBar(0);
  try {
    await invoke('game_launch', { instance: selected.id, version: selected.version, loader: selected.loader });
    playState = 'running';
    setStatus(t(
      `Игра запущена: Minecraft ${selected.version}${selected.loader === 'vanilla' ? '' : ' · ' + loaderName(selected.loader)}`,
      `The game is running: Minecraft ${selected.version}${selected.loader === 'vanilla' ? '' : ' · ' + loaderName(selected.loader)}`,
    ));
  } catch (err) {
    playState = 'idle';
    setBar(0);
    setStatus(String(err));
  } finally {
    setPlayButton();
  }
});

for (const el of document.querySelectorAll('[data-soon]')) {
  el.addEventListener('click', () => setStatus(t(`«${el.textContent.trim()}» пока в разработке`, `“${el.textContent.trim()}” is not ready yet`)));
}

// ---------- Вкладки ----------
const views = document.querySelectorAll('.view');
for (const tab of document.querySelectorAll('.tab[data-view]')) {
  tab.addEventListener('click', () => {
    for (const t of document.querySelectorAll('.tab[data-view]')) t.classList.toggle('active', t === tab);
    for (const v of views) v.hidden = v.dataset.view !== tab.dataset.view;
    if (tab.dataset.view === 'build') openBuilder();
    if (tab.dataset.view === 'mods') searchMods();
  });
}

// ---------- Ангел-строитель ----------
// ИИ присылает только список блоков. Команды из него собирает и проверяет сам лаунчер,
// поэтому в игру не попадает ничего, кроме /fill и /setblock. В мир лаунчер ничего не пишет.
const keyPanel = document.getElementById('key-panel');
const buildMain = document.getElementById('build-main');
const keyInput = document.getElementById('key-input');
const keyError = document.getElementById('key-error');
const buildError = document.getElementById('build-error');
const buildGo = document.getElementById('build-go');
const buildBoxes = {
  help: document.getElementById('build-help'),
  wait: document.getElementById('build-wait'),
  done: document.getElementById('build-done'),
};
let building = false;
let lastResult = null;

function renderStats() {
  if (!lastResult) return;
  const res = lastResult;
  const fmt = (n) => n.toLocaleString(t('ru-RU', 'en-US'));
  document.getElementById('done-stats').textContent = t(
    `${fmt(res.blocks)} блоков, ${fmt(res.commands.length)} команд` + (res.skipped ? `, пропущено частей: ${res.skipped}` : ''),
    `${fmt(res.blocks)} blocks, ${fmt(res.commands.length)} commands` + (res.skipped ? `, parts skipped: ${res.skipped}` : ''),
  );
}

// Какой ИИ строит: Claude или Gemini. Выбор запоминается.
const AI_NAMES = { claude: 'Claude', gemini: 'Gemini' };
let ai = AI_NAMES[localStorage.getItem('builderAI')] ? localStorage.getItem('builderAI') : 'claude';
document.querySelector(`#ai-choice input[value="${ai}"]`).checked = true;

function renderAi() {
  for (const el of document.querySelectorAll('.ai-name')) el.textContent = AI_NAMES[ai];
  for (const el of document.querySelectorAll('[data-ai]')) el.hidden = el.dataset.ai !== ai;
}
renderAi();

document.getElementById('ai-choice').addEventListener('change', (e) => {
  if (building) {
    document.querySelector(`#ai-choice input[value="${ai}"]`).checked = true;
    return;
  }
  ai = e.target.value;
  localStorage.setItem('builderAI', ai);
  keyError.textContent = '';
  renderAi();
  openBuilder();
});

function showBox(name) {
  for (const [k, el] of Object.entries(buildBoxes)) el.hidden = k !== name;
}

async function openBuilder() {
  const keys = invoke ? await invoke('builder_keys').catch(() => ({})) : {};
  const hasKey = Boolean(keys[ai]);
  keyPanel.hidden = hasKey;
  buildMain.hidden = !hasKey;
}

// Координаты места постройки запоминаются между запусками.
const posInputs = ['x', 'y', 'z'].map((k) => document.getElementById(`pos-${k}`));
const savedPos = JSON.parse(localStorage.getItem('buildPos') || 'null');
if (savedPos) posInputs.forEach((el, i) => { el.value = savedPos[i]; });

function readPos() {
  const nums = posInputs.map((el) => el.value.trim().replace(',', '.'));
  if (nums.some((n) => !/^-?\d+(\.\d+)?$/.test(n))) return null;
  // В F3 бывают дробные координаты (строка XYZ): округляем вниз, как блок под ногами.
  return nums.map((n) => Math.floor(Number(n)));
}

document.getElementById('key-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  keyError.textContent = '';
  try {
    await invoke('builder_set_key', { provider: ai, key: keyInput.value });
    keyInput.value = '';
    openBuilder();
  } catch (err) {
    keyError.textContent = String(err);
  }
});

document.getElementById('key-change').addEventListener('click', async () => {
  if (building) return;
  await invoke?.('builder_clear_key', { provider: ai });
  openBuilder();
});


tauri?.event?.listen('builder-progress', (e) => {
  document.getElementById('build-progress').textContent = t(`Пишет план: ${e.payload.toLocaleString('ru-RU')} символов`, `Writing the plan: ${e.payload.toLocaleString('en-US')} characters`);
});

document.getElementById('build-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const request = document.getElementById('build-request').value.trim();
  buildError.textContent = '';
  if (!request) {
    buildError.textContent = t('Опишите, что построить.', 'Describe what to build.');
    return;
  }
  const pos = readPos();
  if (!pos) {
    buildError.textContent = t('Впишите координаты X, Y и Z из F3: три числа.', 'Enter the X, Y and Z coordinates from F3: three numbers.');
    return;
  }
  if (pos[1] < -64 || pos[1] > 319) {
    buildError.textContent = t('Y должен быть от -64 до 319.', 'Y must be between -64 and 319.');
    return;
  }
  localStorage.setItem('buildPos', JSON.stringify(pos));
  building = true;
  buildGo.disabled = true;
  buildGo.textContent = t('Строим…', 'Building…');
  document.getElementById('build-progress').textContent = t('Думает над планом', 'Thinking about the plan');
  showBox('wait');
  try {
    const size = document.querySelector('#build-size input:checked').value;
    const res = await invoke('builder_generate', { provider: ai, request, size, x: pos[0], y: pos[1], z: pos[2] });
    document.getElementById('done-title').textContent = res.title;
    document.getElementById('done-summary').textContent = res.summary;
    lastResult = res;
    oneDone = '';
    renderStats();
    showResult();
    showBox('done');
    setStatus(t(`Постройка «${res.title}» готова`, `“${res.title}” is ready`));
  } catch (err) {
    buildError.textContent = String(err);
    showBox('help');
  } finally {
    building = false;
    buildGo.textContent = t('Построить', 'Build');
    buildGo.disabled = false;
  }
});

// Список команд: кнопка копирует их по одной, по порядку.
// Порядок важен: сначала большие объёмы, потом проёмы и детали.
const cmdList = document.getElementById('cmd-list');
const copyNext = document.getElementById('copy-next');
let commands = [];
let nextCmd = 0;

// Как вставлять: «one» — одной командой в чат (постройка кладётся в мир датапаком),
// «chat» — по одной команде в чат. Выбор запоминается.
let cmdMode = localStorage.getItem('cmdMode') === 'chat' ? 'chat' : 'one';
document.querySelector(`#cmd-mode input[value="${cmdMode}"]`).checked = true;

const worldSelect = document.getElementById('world-select');
const worldNote = document.getElementById('world-note');
const oneGo = document.getElementById('one-go');
const oneCmd = document.getElementById('one-cmd');
let worlds = [];
let oneDone = ''; // команда для последней постройки, если её уже положили в мир

function showResult() {
  for (const el of document.querySelectorAll('#build-done [data-mode]')) el.hidden = el.dataset.mode !== cmdMode;
  if (!lastResult) return;
  if (cmdMode === 'chat') showCommands(lastResult.commands);
  else loadWorlds();
}

document.getElementById('cmd-mode').addEventListener('change', (e) => {
  cmdMode = e.target.value;
  localStorage.setItem('cmdMode', cmdMode);
  showResult();
});

// Миры выбранной сборки: папки instances/<сборка>/saves.
async function loadWorlds() {
  const keep = worldSelect.value || localStorage.getItem('buildWorld');
  try {
    worlds = (await invoke?.('builder_worlds', { instance: selected.id })) ?? [];
  } catch {
    worlds = [];
  }
  worldSelect.replaceChildren(...worlds.map((w) => new Option(w.folder, w.folder)));
  if (worlds.some((w) => w.folder === keep)) worldSelect.value = keep;
  renderOne();
}

function renderOne() {
  const none = worlds.length === 0;
  worldSelect.disabled = none;
  oneGo.disabled = none;
  worldNote.textContent = none
    ? t(`В сборке «${instName(selected)}» пока нет миров. Запустите игру, создайте мир с читами, выйдите в меню и нажмите «Обновить».`,
      `The “${instName(selected)}” instance has no worlds yet. Start the game, create a world with cheats, go back to the menu and press “Refresh”.`)
    : t(`Миры сборки «${instName(selected)}».`, `Worlds of the “${instName(selected)}” instance.`);
  oneGo.textContent = oneDone ? t('Скопировать команду ещё раз', 'Copy the command again') : t('Положить в мир и скопировать команду', 'Put into the world and copy the command');
  oneCmd.hidden = !oneDone;
  oneCmd.textContent = oneDone;
}

document.getElementById('world-refresh').addEventListener('click', loadWorlds);
worldSelect.addEventListener('change', () => {
  localStorage.setItem('buildWorld', worldSelect.value);
  oneDone = '';
  renderOne();
});

oneGo.addEventListener('click', async () => {
  if (!lastResult) return;
  try {
    if (!oneDone) {
      oneDone = await invoke('builder_to_world', {
        instance: selected.id, world: worldSelect.value, title: lastResult.title, commands: lastResult.commands,
      });
      localStorage.setItem('buildWorld', worldSelect.value);
    }
    renderOne();
    await navigator.clipboard.writeText(oneDone);
    setStatus(t(`Скопировано: ${oneDone}. Вставьте в чат игры.`, `Copied: ${oneDone}. Paste it into the game chat.`));
  } catch (err) {
    setStatus(oneDone
      ? t('Не удалось скопировать, выделите команду вручную', 'Could not copy, select the command by hand')
      : String(err));
  }
});

function showCommands(list) {
  commands = list;
  nextCmd = 0;
  cmdList.replaceChildren(...list.map((text, i) => {
    const li = document.createElement('li');
    li.textContent = text;
    li.title = t('Нажмите, чтобы скопировать', 'Click to copy');
    li.addEventListener('click', () => copyCommand(i));
    return li;
  }));
  renderNext();
}

function renderNext() {
  [...cmdList.children].forEach((li, i) => {
    li.classList.toggle('done', i < nextCmd);
    li.classList.toggle('current', i === nextCmd);
  });
  if (nextCmd >= commands.length) {
    copyNext.textContent = t('Все команды скопированы', 'All commands copied');
    copyNext.disabled = true;
  } else {
    copyNext.textContent = t(`Копировать команду ${nextCmd + 1} из ${commands.length}`, `Copy command ${nextCmd + 1} of ${commands.length}`);
    copyNext.disabled = false;
    cmdList.children[nextCmd].scrollIntoView({ block: 'nearest' });
  }
}

async function copyCommand(i) {
  try {
    await navigator.clipboard.writeText(commands[i]);
  } catch {
    setStatus(t('Не удалось скопировать, выделите команду вручную', 'Could not copy, select the command by hand'));
    return;
  }
  nextCmd = i + 1;
  setStatus(t(`Скопирована команда ${i + 1}`, `Copied command ${i + 1}`));
  renderNext();
}

copyNext.addEventListener('click', () => copyCommand(nextCmd));

// ---------- Язык ----------
// Кнопка RU/EN в заголовке. Программе тоже сообщаем язык, чтобы ошибки
// и ответы ИИ приходили на нём же.
const langBtn = document.getElementById('btn-lang');

function onLang(lang) {
  langBtn.textContent = lang.toUpperCase();
  applyTheme();
  invoke?.('set_language', { lang }).catch(() => {});
  if (playState === 'idle') setStatus(t('Готово к запуску', 'Ready to play'));
  setPlayButton();
  renderAccount();
  renderMenu();
  render();
  renderAi();
  renderStats();
  renderModsFor();
  renderHits();
  if (commands.length) renderNext();
  if (lastResult) renderOne();
  if (!building) buildGo.textContent = t('Построить', 'Build');
  for (const li of cmdList.children) li.title = t('Нажмите, чтобы скопировать', 'Click to copy');
}

window.i18n.onChange(onLang);
langBtn.addEventListener('click', () => window.i18n.set(window.i18n.lang === 'ru' ? 'en' : 'ru'));
window.i18n.apply();
