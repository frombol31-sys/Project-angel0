// node render_frames.js dir1 dir2 ... — каждый *.svg в папке -> *.png 1920x1080
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const args = process.argv.slice(2);
  const jpg = args[0] === '--jpg';
  for (const d0 of (jpg ? args.slice(1) : args)) {
    const d = path.resolve(d0);
    for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg')).sort()) {
      await p.goto('file://' + path.join(d, f));
      if (jpg) await p.screenshot({ path: path.join(d, f.replace('.svg', '.jpg')), type: 'jpeg', quality: 92 });
      else await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) });
    }
  }
  await b.close();
})();
