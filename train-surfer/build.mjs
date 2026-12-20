import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import * as acorn from 'acorn';
import MagicString from 'magic-string';

// Все строки с кириллицей в src/*.js оборачиваются в __t('...') / __tt([...], ...) — так работает английский язык.
const CY = /[А-Яа-яЁё]/;
function i18nTransform(code, file) {
  const ast = acorn.parse(code, { ecmaVersion: 'latest', sourceType: 'module' });
  const ms = new MagicString(code);
  let n = 0;
  const visit = (node, parent) => {
    if (!node || typeof node.type !== 'string') return;
    if (node.type === 'Literal' && typeof node.value === 'string' && CY.test(node.value)) {
      const isKey = (parent.type === 'Property' || parent.type === 'MethodDefinition' || parent.type === 'PropertyDefinition') && parent.key === node && !parent.computed;
      const isImport = /Import|Export/.test(parent.type);
      if (!isKey && !isImport) { ms.prependLeft(node.start, '__t(').appendRight(node.end, ')'); n++; }
      return;
    }
    if (node.type === 'TemplateLiteral' && parent.type !== 'TaggedTemplateExpression' && node.quasis.some((q) => CY.test(q.value.cooked))) {
      const qs = JSON.stringify(node.quasis.map((q) => q.value.cooked));
      if (!node.expressions.length) { ms.overwrite(node.start, node.end, `__t(${JSON.stringify(node.quasis[0].value.cooked)})`); n++; return; }
      ms.overwrite(node.start, node.expressions[0].start, `__tt(${qs},`);
      for (let i = 1; i < node.expressions.length; i++) ms.overwrite(node.expressions[i - 1].end, node.expressions[i].start, ',');
      ms.overwrite(node.expressions[node.expressions.length - 1].end, node.end, ')');
      n++;
    }
    for (const k in node) {
      if (k === 'type' || k === 'start' || k === 'end') continue;
      const v = node[k];
      if (Array.isArray(v)) v.forEach((c) => c && typeof c.type === 'string' && visit(c, node));
      else if (v && typeof v.type === 'string') visit(v, node);
    }
  };
  visit(ast, {});
  if (!n) return code;
  return `import { __t, __tt } from './i18n.js';\n` + ms.toString();
}
const i18nPlugin = {
  name: 'i18n',
  setup(b) {
    b.onLoad({ filter: /[\\/]src[\\/][^\\/]+\.js$/ }, (args) => (/[\\/]i18n\.js$/.test(args.path) ? undefined : { contents: i18nTransform(readFileSync(args.path, 'utf8'), args.path), loader: 'js' }));
  },
};

const r = await build({
  entryPoints: ['src/main.js'],
  bundle: true,
  minify: true,
  format: 'iife',
  target: 'es2020',
  write: false,
  legalComments: 'none',
  plugins: [i18nPlugin],
});
const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const html = readFileSync('index.template.html', 'utf8').replace('/*__GAME__*/', () => js);
mkdirSync('dist', { recursive: true });
writeFileSync('dist/index.html', html);
console.log('dist/index.html', (html.length / 1024).toFixed(0) + ' KB');
