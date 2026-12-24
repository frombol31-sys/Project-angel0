// node tools/shot.mjs <url path> <out.png> [w] [h]   (dev server must be running)
import { createRequire } from 'node:module'; const { chromium } = createRequire('/opt/')('playwright');
const [u, out, w = 1280, h = 720] = process.argv.slice(2);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text()) && console.log(m.text().slice(0, 900))); p.on('pageerror', e => console.log('ERR', e.message, e.stack?.slice(0, 300)));
await p.goto('http://localhost:5173/' + u); await p.waitForFunction(() => document.title === 'ready', null, { timeout: 50000 }).catch(e => console.log('timeout')); await p.screenshot({ path: out }); await b.close();
