// node art/blind/render.js  — рендер svg/*.svg -> png/*.png
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const dir = __dirname, src = path.join(dir, 'svg'), out = path.join(dir, 'png');
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.svg')).sort()) {
    await p.goto('file://' + path.join(src, f));
    await p.screenshot({ path: path.join(out, f.replace('.svg', '.png')) });
  }
  await b.close();
})();
