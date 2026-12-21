// Катсцены трилогии: один бандл на движке «Конечной» (её мир, поезда и модели), три.js из konechnaya/node_modules
import { createRequire } from 'node:module';
const { build } = createRequire(new URL('../konechnaya/package.json', import.meta.url))('esbuild');
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const r = await build({
  entryPoints: [resolve(here, 'src/main.js')],
  bundle: true, minify: true, format: 'iife', target: 'es2020', write: false, legalComments: 'none',
  nodePaths: [resolve(here, '../konechnaya/node_modules')],
});
const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const html = readFileSync(resolve(here, 'index.template.html'), 'utf8').replace('/*__CS__*/', () => js);
mkdirSync(resolve(here, 'dist'), { recursive: true });
writeFileSync(resolve(here, 'dist/index.html'), html);
console.log('cutscenes/dist/index.html', (html.length / 1024).toFixed(0) + ' KB');
