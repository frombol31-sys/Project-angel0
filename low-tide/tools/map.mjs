// dumps an SVG overview of the city for eyeballing the layout: node tools/map.mjs out.svg
import fs from 'node:fs'; import { buildCity } from '../src/sim/city.js';
const c = buildCity(), o = []; const col = { glass: '#79a', glass2: '#8ab', stone: '#ba9', concrete: '#999', brick: '#a65', brick2: '#844', stucco: '#db9', deco: '#fbc', deco2: '#bde', metal: '#777' };
for (const b of c.blocks) o.push(`<rect x="${b.x0}" y="${b.z0}" width="${b.x1 - b.x0}" height="${b.z1 - b.z0}" fill="${b.zone === 'park' ? '#696' : '#ccc'}"/>`);
for (const b of c.buildings) o.push(`<rect x="${b.x - b.w / 2}" y="${b.z - b.d / 2}" width="${b.w}" height="${b.d}" fill="${col[b.style]}" stroke="#333" stroke-width=".5"/>`);
for (const p of c.props) o.push(`<circle cx="${p.x}" cy="${p.z}" r="${p.type === 'container' ? 3 : .9}" fill="${/tree|palm/.test(p.type) ? '#163' : '#c0c'}"/>`);
for (const p of c.parking) if (p.taken) o.push(`<circle cx="${p.x}" cy="${p.z}" r="1" fill="#00f"/>`);
for (const l of c.lanes) o.push(`<line x1="${l.x0}" y1="${l.z0}" x2="${l.x1}" y2="${l.z1}" stroke="#fff" stroke-width=".5"/>`);
for (const p of Object.values(c.pois)) o.push(`<circle cx="${p.x}" cy="${p.z}" r="4" fill="red"/><text x="${p.x + 5}" y="${p.z}" font-size="11" font-weight="bold">${p.key}</text>`);
fs.writeFileSync(process.argv[2], `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-440 -335 900 770" width="1500"><rect x="-440" y="-335" width="900" height="770" fill="#444"/>${o.join('')}</svg>`);
console.log(c.buildings.length, 'buildings', c.props.length, 'props', c.lanes.length, 'lanes', c.colliders.length, 'colliders', c.lights.length, 'lights');
