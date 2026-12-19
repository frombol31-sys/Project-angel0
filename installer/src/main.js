// Установщик Angel Launcher: экраны и кнопки.
const tauri = window.__TAURI__;
const invoke = tauri?.core?.invoke;
const appWindow = tauri?.window?.getCurrentWindow?.();
const $ = (id) => document.getElementById(id);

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
  if (!invoke) return fail('Откройте установщик как программу, а не в браузере.');
  if (!(await invoke('glass'))) document.documentElement.classList.add('no-glass');

  const info = await invoke('info');
  mode = info.mode;
  $('version').textContent = `Версия ${info.version}`;
  $('path').textContent = info.installDir;
  $('path').title = info.installDir;

  if (mode === 'uninstall') {
    $('title').textContent = 'Удаление';
    return show('uninstall');
  }

  if (info.installed) {
    $('btn-install').textContent = 'Обновить';
    $('install-note').textContent = 'Angel Launcher уже установлен. Файлы программы обновятся, сборки и миры останутся.';
  }
  if (!info.supported) $('install-note').textContent = 'Установщик работает только на Windows.';
  else if (!info.hasPayload) $('install-note').textContent = 'Тестовая сборка: внутри нет лаунчера.';
  $('btn-install').disabled = !info.supported || !info.hasPayload;
  show('install');
}

$('btn-install').addEventListener('click', async () => {
  show('progress');
  try {
    await invoke('install', { options: { desktopShortcut: $('opt-desktop').checked } });
    if ($('opt-run').checked) return invoke('launch');
    $('done-text').textContent = 'Angel Launcher установлен. Ярлык есть в меню «Пуск».';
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
    $('done-text').textContent = 'Angel Launcher удалён.';
    $('btn-launch').hidden = true;
    show('done');
  } catch (err) {
    fail(err);
  }
});

init().catch(fail);
