const { chromium } = require('playwright'); const path = require('path');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2560, height: 1440 } });
  for (const n of ['banner', 'banner_safe']) { await p.goto('file://' + path.join(__dirname, n + '.svg')); await p.screenshot({ path: path.join(__dirname, n + '.png') }); }
  await b.close(); })();
