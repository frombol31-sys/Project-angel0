// Game balance tables.
export const VEHICLES = {
  hatch:  { name: 'Pip 1.2', maker: 'Tamsin', price: 3200, mass: 1050, accel: 6.2, vmax: 38, grip: 9.5, brake: 13, hp: 90, hl: 2.02, hw: .89, wb: 2.56, h: 1.5, freq: 5 },
  sedan:  { name: 'Calder S', maker: 'Brandt', price: 7800, mass: 1450, accel: 7.2, vmax: 44, grip: 10, brake: 14, hp: 110, hl: 2.36, hw: .93, wb: 2.8, h: 1.45, freq: 6 },
  suv:    { name: 'Bastion', maker: 'Holt', price: 14500, mass: 2200, accel: 7, vmax: 43, grip: 9, brake: 13, hp: 160, hl: 2.42, hw: .99, wb: 2.9, h: 1.8, freq: 4 },
  pickup: { name: 'Drover', maker: 'Holt', price: 12200, mass: 2100, accel: 7, vmax: 41, grip: 8.6, brake: 12, hp: 160, hl: 2.72, hw: 1, wb: 3.45, h: 1.84, freq: 3 },
  van:    { name: 'Parcel', maker: 'Brandt', price: 9000, mass: 2400, accel: 5.4, vmax: 36, grip: 8.2, brake: 11, hp: 170, hl: 2.65, hw: 1.01, wb: 3.3, h: 2.22, freq: 2 },
  taxi:   { name: 'Calder Cab', maker: 'Brandt', price: 8200, mass: 1480, accel: 7.4, vmax: 45, grip: 10, brake: 14, hp: 115, hl: 2.36, hw: .93, wb: 2.8, h: 1.6, freq: 3, paint: 0xe0a010 },
  muscle: { name: 'Brawler 454', maker: 'Ridgeback', price: 28000, mass: 1650, accel: 10.4, vmax: 56, grip: 9.4, brake: 13, hp: 125, hl: 2.42, hw: .98, wb: 2.76, h: 1.37, freq: 1 },
  sport:  { name: 'Kestrel R', maker: 'Avia', price: 52000, mass: 1280, accel: 12.2, vmax: 64, grip: 12.5, brake: 17, hp: 100, hl: 2.23, hw: .97, wb: 2.62, h: 1.24, freq: .7 },
  apex:   { name: 'Apex Concept', maker: 'Avia', price: 165000, mass: 1350, accel: 15.5, vmax: 76, grip: 14.5, brake: 20, hp: 115, hl: 2.38, hw: 1.1, wb: 2.8, h: 1.18, freq: .12 },
  police: { name: 'Interceptor', maker: 'Brandt', price: 0, mass: 1550, accel: 10.2, vmax: 58, grip: 11.8, brake: 16, hp: 150, hl: 2.36, hw: .93, wb: 2.8, h: 1.6, freq: 0, paint: 0x0b0d12 },
};
export const PAINTS = [0x8f1414, 0x16335c, 0xc9c9c4, 0x1b1d20, 0x5e6468, 0xe8e6df, 0x2d4736, 0x7a5a2c, 0x3b4c63, 0x9a9da0, 0xb8691a, 0x43203a];
export const WEAPONS = {
  fists:   { name: 'Fists', melee: true, dmg: 14, rate: .42, range: 1.5, slot: 0 },
  bat:     { name: 'Bat', melee: true, dmg: 34, rate: .62, range: 1.9, price: 120, slot: 0 },
  pistol:  { name: 'Marlin 9', dmg: 24, rate: .22, range: 70, spread: .014, mag: 15, reload: 1.3, price: 450, ammoPrice: 40, slot: 1, noise: 45 },
  smg:     { name: 'Wasp SMG', dmg: 15, rate: .075, range: 60, spread: .034, mag: 32, reload: 1.7, price: 1900, ammoPrice: 90, slot: 2, auto: true, noise: 45 },
  shotgun: { name: 'Breaker 12', dmg: 13, pellets: 8, rate: .8, range: 28, spread: .065, mag: 6, reload: 2.2, price: 2400, ammoPrice: 80, slot: 3, noise: 55 },
  rifle:   { name: 'Halberd AR', dmg: 29, rate: .105, range: 120, spread: .013, mag: 30, reload: 1.9, price: 5200, ammoPrice: 160, slot: 4, auto: true, noise: 60 },
  grenade: { name: 'Pineapple', thrown: true, dmg: 0, rate: .9, range: 40, spread: 0, mag: 1, reload: .7, price: 900, ammoPrice: 350, slot: 5, noise: 20 },
};
export const TUNE = {
  engine: { name: 'Engine', max: 3, base: 900, k: .06, text: 'Quicker off the line, higher top speed' }, tyres: { name: 'Tyres and suspension', max: 2, base: 700, k: .04, text: 'More grip, shorter braking' },
  armour: { name: 'Body plating', max: 2, base: 1100, k: .05, text: 'Takes a lot more punishment' }, nitro: { name: 'Nitrous', max: 1, base: 3200, k: .05, text: 'Hold Shift for a burst. Refills by itself' },
};
export const FOOD = [{ id: 'coffee', name: 'Black coffee', price: 6, hp: 15 }, { id: 'noodles', name: 'Heron noodles', price: 18, hp: 45 }, { id: 'plate', name: 'The Blue Plate', price: 32, hp: 100 }];
export const OUTFITS = [{ id: 'player', name: 'Red leather', price: 0 }, { id: 'm2', name: 'Grey zip-up', price: 180 }, { id: 'm3', name: 'Dock crew tee', price: 220 }, { id: 'm4', name: 'Track jacket', price: 350 }, { id: 'm5', name: 'Charcoal suit', price: 1400 }];
export const CIV_MODELS = ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'm1', 'm2', 'm3', 'm4', 'm5', 'm6', 'worker', 'thug', 'fixer'];
export const STAR_HEAT = [0, 20, 60, 140, 280, 480];
