// Рендер thumb_*.svg -> thumb_*.png (1920x1080)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const f of fs.readdirSync(__dirname).filter(f => /^thumb_.*\.svg$/.test(f))) {
    await p.goto('file://' + path.join(__dirname, f));
    await p.screenshot({ path: path.join(__dirname, f.replace('.svg', '_full.png')) });
  }
  await b.close();
})();
