// Телефон в руке персонажа: корпус с фаской, стекло, экран-текстура с часами, кнопка «Домой», камера сзади.
import { TR } from '../../shared/i18n.js';
import * as THREE from 'three';

const W = 0.0586 * 1.25, H = 0.1238 * 1.25, D = 0.0076 * 1.25; // чуть крупнее реального, чтобы читался в кадре

function rounded(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

export class PhoneModel {
  constructor() {
    this.group = new THREE.Group();
    const r = W * 0.15;
    const body = new THREE.ExtrudeGeometry(rounded(W, H, r), { depth: D * 0.7, bevelEnabled: true, bevelThickness: D * 0.15, bevelSize: D * 0.12, bevelSegments: 3, curveSegments: 8 });
    body.translate(0, 0, -D * 0.35);
    const alu = new THREE.MeshStandardMaterial({ color: 0x8b8e93, metalness: 0.9, roughness: 0.32 });
    this.group.add(new THREE.Mesh(body, alu));
    // фронт: чёрное стекло
    const glass = new THREE.Mesh(new THREE.ShapeGeometry(rounded(W * 0.985, H * 0.99, r * 0.95), 8), new THREE.MeshStandardMaterial({ color: 0x0b0c0e, metalness: 0.2, roughness: 0.08 }));
    glass.position.z = D / 2 + 0.0004; this.group.add(glass);
    // экран
    this.cv = document.createElement('canvas'); this.cv.width = 160; this.cv.height = 284;
    this.tex = new THREE.CanvasTexture(this.cv); this.tex.colorSpace = THREE.SRGBColorSpace;
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(W * 0.864, H * 0.707), new THREE.MeshBasicMaterial({ map: this.tex, toneMapped: false }));
    scr.position.set(0, H * 0.003, D / 2 + 0.0008); this.group.add(scr);
    // кнопка «Домой» и динамик
    const ring = new THREE.Mesh(new THREE.RingGeometry(W * 0.075, W * 0.095, 24), alu);
    ring.position.set(0, -H * 0.43, D / 2 + 0.0009); this.group.add(ring);
    const spk = new THREE.Mesh(new THREE.PlaneGeometry(W * 0.16, H * 0.009), new THREE.MeshBasicMaterial({ color: 0x222326 }));
    spk.position.set(0, H * 0.43, D / 2 + 0.0009); this.group.add(spk);
    // камера сзади
    const lens = new THREE.Mesh(new THREE.CircleGeometry(W * 0.05, 16), new THREE.MeshStandardMaterial({ color: 0x0a0b0e, metalness: 0.5, roughness: 0.1 }));
    lens.position.set(-W * 0.33, H * 0.44, -D / 2 - 0.0006); lens.rotation.y = Math.PI; this.group.add(lens);
    // свет экрана на лицо в темноте
    this.glow = new THREE.PointLight(0x9fc4ff, 0, 0.9, 2);
    // свет держим в сцене всегда (меняем только яркость): иначе при каждом открытии телефона
    // пересобираются все шейдеры — на телефонах это зависание на несколько секунд
    this.glowPos = new THREE.Vector3(0, 0, 0.12);
    this.group.visible = false;
    this.lastMin = -1;
    this.k = 0;
  }

  draw(clock, unread) {
    const g = this.cv.getContext('2d'), w = this.cv.width, h = this.cv.height;
    const bg = g.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, '#1d3b6e'); bg.addColorStop(0.55, '#2a6f7a'); bg.addColorStop(1, '#7a2c5c');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(255,255,255,.9)'; g.textAlign = 'center';
    g.font = '200 46px "Helvetica Neue",Arial,sans-serif'; g.fillText(clock.time, w / 2, 78);
    g.font = '13px "Helvetica Neue",Arial,sans-serif'; g.fillText(clock.date || '', w / 2, 100);
    if (unread) {
      g.fillStyle = 'rgba(255,255,255,.22)'; g.fillRect(12, 130, w - 24, 40);
      g.fillStyle = '#fff'; g.textAlign = 'left'; g.font = '600 12px Arial,sans-serif'; g.fillText(TR('Сообщения'), 22, 147);
      g.font = '12px Arial,sans-serif'; g.fillText(TR`Новых: ${unread}`, 22, 163);
    }
    this.tex.needsUpdate = true;
  }

  // model — PlayerModel, open — телефон в руке, handTargets — занятые руки, dark — ночь
  update(dt, model, open, handTargets, clock, unread, dark) {
    // правая рука модели — arms[0] (игровая правая — handTargets[1]); если занята — левая
    const free = !handTargets[1] ? 0 : !handTargets[0] ? 1 : -1;
    const show = open && free >= 0;
    this.k = show ? Math.min(1, this.k + dt * 4) : Math.max(0, this.k - dt * 6);
    this.group.visible = this.k > 0.02;
    model.phoneArm = show ? free : -1;
    if (!this.group.visible) { this.glow.intensity = 0; return; }
    const m = clock.day * 1440 + Math.floor(clock.min);
    if (m !== this.lastMin || unread !== this.lastUnread) { this.lastMin = m; this.lastUnread = unread; this.draw(clock, unread); }
    const arm = model.arms[free < 0 ? 0 : free];
    arm.hand.updateMatrixWorld(true);
    const p = new THREE.Vector3(0, -0.07, 0.01).applyMatrix4(arm.hand.matrixWorld);
    this.group.position.copy(p);
    const eye = new THREE.Vector3(); model.head.getWorldPosition(eye);
    this.group.lookAt(eye);
    this.group.rotateX(-0.15);
    this.group.scale.setScalar(0.4 + 0.6 * this.k);
    this.group.updateMatrixWorld(true);
    this.glow.position.copy(this.glowPos).applyMatrix4(this.group.matrixWorld);
    this.glow.intensity = (0.25 + dark * 0.9) * this.k;
  }
}
