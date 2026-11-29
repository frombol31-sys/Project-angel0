// Рендер video/svg/*.svg -> video/png4k/*.png (3840x2160)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const src = path.join(__dirname, 'svg'), out = path.join(__dirname, 'png4k');
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
  const ovp = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.svg')).sort()) {
    const ov = f.startsWith('ov_');  // слои подписей: 1920x1080, прозрачный фон
    const pg = ov ? ovp : p;
    await pg.goto('file://' + path.join(src, f));
    await pg.screenshot({ path: path.join(out, f.replace('.svg', '.png')), omitBackground: ov });
  }
  await b.close();
})();
