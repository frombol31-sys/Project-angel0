// node render.js out_dir fps total [step]
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const [out, fps, total, step] = [process.argv[2], +process.argv[3], +process.argv[4], +(process.argv[5] || 1)];
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.error('PAGEERR', e.message));
  await p.goto('file://' + path.join(__dirname, 'index.html'));
  await p.waitForFunction(() => window.renderAt && document.fonts.status === 'loaded');
  const n = Math.round(total * fps);
  for (let f = 0; f < n; f += step) {
    await p.evaluate(t => window.renderAt(t), f / fps);
    await p.screenshot({ path: path.join(out, String(f).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 90 });
  }
  await b.close();
})();
