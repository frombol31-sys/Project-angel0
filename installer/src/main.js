// Установщик Angel Launcher: экраны и кнопки.
const tauri = window.__TAURI__;
const invoke = tauri?.core?.invoke;
const appWindow = tauri?.window?.getCurrentWindow?.();
const $ = (id) => document.getElementById(id);
const { t } = window.i18n;
window.i18n.apply();

let mode = 'install';

function show(screen) {
  for (const el of document.querySelectorAll('.screen')) el.hidden = el.dataset.screen !== screen;
}

function fail(err) {
  $('error-text').textContent = String(err);
  show('error');
}

const close = () => (invoke ? invoke('finish') : appWindow?.close());
$('btn-x').addEventListener('click', close);
for (const b of document.querySelectorAll('[data-close]')) b.addEventListener('click', close);
$('btn-finish').addEventListener('click', close);
$('btn-back').addEventListener('click', () => show(mode));

tauri?.event?.listen('progress', (e) => {
  $('bar').style.width = `${e.payload.percent}%`;
  $('progress-text').textContent = e.payload.text;
});

async function init() {
  if (!invoke) return fail(t('Откройте установщик как программу, а не в браузере.', 'Open the installer as a program, not in a browser.'));
  await invoke('set_language', { lang: window.i18n.lang });
  $('title').textContent = t('Установка', 'Setup');
  $('btn-install').textContent = t('Установить', 'Install');
  $('progress-text').textContent = t('Подготовка…', 'Preparing…');
  if (!(await invoke('glass'))) document.documentElement.classList.add('no-glass');

  const info = await invoke('info');
  mode = info.mode;
  $('version').textContent = t(`Версия ${info.version}`, `Version ${info.version}`);
  $('path').textContent = info.installDir;
  $('path').title = info.installDir;

  if (mode === 'uninstall') {
    $('title').textContent = t('Удаление', 'Uninstall');
    return show('uninstall');
  }

  if (info.installed) {
    $('btn-install').textContent = t('Обновить', 'Update');
    $('install-note').textContent = t('Angel Launcher уже установлен. Файлы программы обновятся, сборки и миры останутся.', 'Angel Launcher is already installed. The program files will be updated; instances and worlds stay.');
  }
  if (!info.supported) $('install-note').textContent = t('Установщик работает только на Windows.', 'The installer works only on Windows.');
  else if (!info.hasPayload) $('install-note').textContent = t('Тестовая сборка: внутри нет лаунчера.', 'Test build: there is no launcher inside.');
  $('btn-install').disabled = !info.supported || !info.hasPayload;
  show('install');
}

$('btn-install').addEventListener('click', async () => {
  show('progress');
  try {
    await invoke('install', { options: { desktopShortcut: $('opt-desktop').checked } });
    if ($('opt-run').checked) return invoke('launch');
    $('done-text').textContent = t('Angel Launcher установлен. Ярлык есть в меню «Пуск».', 'Angel Launcher is installed. You will find it in the Start menu.');
    show('done');
  } catch (err) {
    fail(err);
  }
});

$('btn-launch').addEventListener('click', () => invoke('launch').catch(fail));

$('btn-uninstall').addEventListener('click', async () => {
  show('progress');
  try {
    await invoke('uninstall', { removeData: $('opt-data').checked });
    $('done-text').textContent = t('Angel Launcher удалён.', 'Angel Launcher has been removed.');
    $('btn-launch').hidden = true;
    show('done');
  } catch (err) {
    fail(err);
  }
});

init().catch(fail);
