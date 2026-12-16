// node render_v.js dir — вертикальные кадры 1080x1920 (svg -> jpg)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const d = path.resolve(process.argv[2]);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) {
    await p.goto('file://' + path.join(d, f));
    await p.screenshot({ path: path.join(d, f.replace('.svg', '.jpg')), type: 'jpeg', quality: 92 });
  }
  await b.close();
})();
