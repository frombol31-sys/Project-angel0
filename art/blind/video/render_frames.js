// node render_frames.js dir1 dir2 ... — каждый *.svg в папке -> *.png 1920x1080
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const d of process.argv.slice(2)) {
    for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) {
      await p.goto('file://' + path.join(d, f));
      await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) });
    }
  }
  await b.close();
})();
