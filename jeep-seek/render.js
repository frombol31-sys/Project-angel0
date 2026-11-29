// Usage: node render.js out.mp4            -> full video (30fps)
//        node render.js --stills 1,5,9 dir -> PNG stills at given seconds
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

(async () => {
  const args = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 720, height: 1280 } });
  page.on('console', m => console.log('page:', m.text()));
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.goto('file://' + path.join(__dirname, 'anim.html') + '?capture');
  await page.evaluate(() => document.fonts.ready);
  const grab = async g => {
    const url = await page.evaluate(g => { window.render(g); return document.getElementById('c').toDataURL('image/png'); }, g);
    return Buffer.from(url.split(',')[1], 'base64');
  };
  if (args[0] === '--stills') {
    const dir = args[2]; fs.mkdirSync(dir, { recursive: true });
    for (const s of args[1].split(',').map(Number)) fs.writeFileSync(path.join(dir, `s${String(s).padStart(5, '0')}.png`), await grab(s));
  } else {
    const out = args[0] || 'jeep_seek.mp4';
    const { DURATION, FPS } = await page.evaluate(() => ({ DURATION: window.DURATION, FPS: window.FPS }));
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(DURATION * FPS);
    for (let i = 0; i < n; i++) {
      const buf = await grab(i / FPS);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log(`frame ${i}/${n}`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
