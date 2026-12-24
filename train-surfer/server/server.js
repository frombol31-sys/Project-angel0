import { readFileSync } from 'node:fs';
// Сервер мультиплеера «Зацепер».
// Комнаты по коду из 4 цифр, до 4 игроков. Первый в комнате — хост: у него «настоящие» поезда,
// остальные получают их снимки. Сервер ничего не считает сам — только пересылает и следит за порядком.
import http from 'http';
import { WebSocketServer } from 'ws';

const PORT = Number(process.env.PORT) || 8080;
const MAX_PLAYERS = 4;
const MAX_MSG = 16 * 1024;       // снимок поездов — самое большое сообщение
const COLORS = ['#e0a400', '#2f80ed', '#27ae60', '#c0392b', '#8e44ad', '#16a085'];

const rooms = new Map();         // код → { code, players: Map<id, client>, host }
let nextId = 1;

const clean = (s, n) => String(s ?? '').replace(/[\u0000-\u001f\u007f<>]/g, '').trim().slice(0, n);
function newCode() {
  for (;;) {
    const c = String(1000 + Math.floor(Math.random() * 9000)); // 4 цифры — легко набрать на любой клавиатуре
    if (!rooms.has(c)) return c;
  }
}
const send = (ws, o) => { if (ws.readyState === 1) ws.send(JSON.stringify(o)); };
function broadcast(room, o, except) { const s = JSON.stringify(o); for (const p of room.players.values()) if (p !== except && p.ws.readyState === 1) p.ws.send(s); }
const roster = (room) => [...room.players.values()].map((p) => ({ id: p.id, name: p.name, color: p.color, host: room.host === p.id }));

// политика конфиденциальности для Google Play: /privacy (адрес почты — из переменной CONTACT_EMAIL)
const CONTACT = 'nazarkrasuk0@gmail.com'; // почта в privacy.html; можно заменить переменной CONTACT_EMAIL
const PRIVACY = readFileSync(new URL('./privacy.html', import.meta.url), 'utf8');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const server = http.createServer((req, res) => {
  const path = (req.url || '/').split('?')[0].replace(/\/+$/, '');
  if (path === '/privacy' || path === '/privacy.html') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    res.end(process.env.CONTACT_EMAIL ? PRIVACY.replaceAll(CONTACT, esc(process.env.CONTACT_EMAIL)) : PRIVACY);
    return;
  }
  res.writeHead(200, { 'content-type': 'text/plain; charset=utf-8', 'access-control-allow-origin': '*' });
  res.end(`Зацепер: сервер мультиплеера работает. Комнат: ${rooms.size}\n`);
});
const wss = new WebSocketServer({ server, maxPayload: MAX_MSG });

wss.on('connection', (ws) => {
  const me = { id: nextId++, ws, name: 'Игрок', color: COLORS[0], room: null, chatT: 0, alive: true };
  ws.on('pong', () => { me.alive = true; });

  ws.on('message', (data) => {
    let m; try { m = JSON.parse(data); } catch (e) { return; }
    if (!m || typeof m.t !== 'string') return;
    const room = me.room;

    if (m.t === 'join' && !room) {
      me.name = clean(m.name, 16) || 'Игрок ' + me.id;
      let r;
      if (m.create) { r = { code: newCode(), players: new Map(), host: me.id }; rooms.set(r.code, r); }
      else {
        r = rooms.get(clean(m.room, 4));
        if (!r) return send(ws, { t: 'error', text: 'Комната не найдена. Проверь код.' });
        if (r.players.size >= MAX_PLAYERS) return send(ws, { t: 'error', text: `Комната заполнена (${MAX_PLAYERS} из ${MAX_PLAYERS}).` });
      }
      const used = new Set([...r.players.values()].map((p) => p.color));
      me.color = COLORS.find((c) => !used.has(c)) || COLORS[0];
      r.players.set(me.id, me); me.room = r;
      send(ws, { t: 'welcome', id: me.id, room: r.code, host: r.host, players: roster(r) });
      broadcast(r, { t: 'joined', id: me.id, name: me.name, color: me.color }, me);
      return;
    }
    if (!room) return;

    switch (m.t) {
      case 'p':      // своё положение: пересылаем остальным как есть, с отметкой «от кого»
        m.id = me.id; broadcast(room, m, me); break;
      case 'tr':     // снимок поездов — только от хоста
        if (room.host === me.id) broadcast(room, m, me); break;
      case 'chat': {
        const now = Date.now();
        if (now - me.chatT < 600) return;   // не чаще ~2 сообщений в секунду
        me.chatT = now;
        const text = clean(m.text, 200);
        if (text) broadcast(room, { t: 'chat', id: me.id, name: me.name, color: me.color, text });
        break;
      }
      case 'ev':     // события: трюк, смерть — для ленты в чате
        broadcast(room, { t: 'ev', id: me.id, name: me.name, color: me.color, text: clean(m.text, 80) }, me); break;
    }
  });

  ws.on('close', () => {
    const r = me.room; if (!r) return;
    r.players.delete(me.id);
    if (!r.players.size) { rooms.delete(r.code); return; }
    broadcast(r, { t: 'left', id: me.id, name: me.name });
    if (r.host === me.id) { r.host = r.players.keys().next().value; broadcast(r, { t: 'host', id: r.host }); }
  });
});

// отваливаемся от «мёртвых» соединений (телефон ушёл в сон и т. п.)
setInterval(() => {
  for (const ws of wss.clients) {
    const c = [...rooms.values()].flatMap((r) => [...r.players.values()]).find((p) => p.ws === ws);
    if (c && !c.alive) { ws.terminate(); continue; }
    if (c) c.alive = false;
    ws.ping();
  }
}, 15000);

server.listen(PORT, () => console.log(`Зацепер: сервер мультиплеера на порту ${PORT}`));
